import { FastifyPluginAsync } from 'fastify'
import { z } from 'zod'
import { RealtimeGateway, type ClientRole } from '../services/gateway'
import { prisma } from '../utils/prisma'
import {
  authorizeStationActor,
  getMembershipRole,
  resolveAgent,
  verifyAccessJwt,
} from '../middleware/station-auth'

const alertSchema = z.object({
  radioId: z.string().min(1),
  code: z.string().min(1).max(64),
  message: z.string().max(500).optional(),
  fatal: z.boolean().optional(),
  metadata: z.record(z.unknown()).optional(),
})

const recoverSchema = z.object({
  radioId: z.string().min(1),
  code: z.string().max(64).optional(),
  message: z.string().max(500).optional(),
})

export const realtimeRoutes: FastifyPluginAsync = async (fastify) => {
  const gateway = RealtimeGateway.getInstance()

  // ── WebSocket Endpoint: /api/v1/realtime/ws ──────────────────────────────
  // Roles are decided by the SERVER from the credentials, never from the query:
  //   - X-Agent-Token header / agentToken query → AGENT (bound to its own radio)
  //   - token (access JWT) + membership        → STUDIO
  //   - no credentials                          → LISTENER (read-only)
  fastify.get('/ws', { websocket: true }, async (socket: any, request) => {
    const ws = socket.socket || socket
    const query = request.query as {
      radioId?: string
      token?: string
      agentToken?: string
      role?: string
    }

    const close = (code: number, reason: string) => {
      try {
        ws.close(code, reason)
      } catch {}
    }

    // Buffer messages that arrive while we are still authenticating.
    const pending: string[] = []
    const earlyListener = (m: any) => pending.push(m.toString())
    ws.on('message', earlyListener)

    let role: ClientRole
    let radioId: string | undefined = query.radioId
    let userId: string | undefined

    const headerAgentToken = request.headers['x-agent-token']
    const agentToken = typeof headerAgentToken === 'string' ? headerAgentToken : query.agentToken

    if (agentToken) {
      const agent = await resolveAgent(agentToken)
      if (!agent) return close(4001, 'Unauthorized: invalid agent token')
      if (radioId && radioId !== agent.radioId) return close(4003, 'Forbidden: agent bound to another station')
      radioId = agent.radioId
      role = 'AGENT'
      await prisma.agent
        .update({ where: { id: agent.agentId }, data: { status: 'ONLINE', lastHeartbeat: new Date() } })
        .catch(() => {})
    } else if (query.token) {
      userId = verifyAccessJwt(fastify, query.token) ?? undefined
      if (!userId) return close(4001, 'Unauthorized: invalid token')
      if (!radioId) {
        const decoded = fastify.jwt.decode(query.token) as { radioId?: string } | null
        radioId = decoded?.radioId
      }
      if (!radioId) return close(4002, 'Bad Request: missing radioId')
      const membership = await getMembershipRole(userId, radioId)
      if (!membership) return close(4003, 'Forbidden: not a member of this station')
      role = membership === 'VIEWER' || query.role?.toUpperCase() === 'LISTENER' ? 'LISTENER' : 'STUDIO'
    } else {
      if (!radioId) return close(4002, 'Bad Request: missing radioId')
      const exists = await prisma.radio.findUnique({ where: { id: radioId }, select: { id: true } })
      if (!exists) return close(4004, 'Not Found: station')
      role = 'LISTENER'
    }

    const clientId = `ws_${Date.now()}_${Math.random().toString(36).substring(2, 7)}`
    const client = gateway.registerClient(clientId, radioId, role, ws, userId)

    ws.off('message', earlyListener)
    ws.on('message', (message: any) => gateway.handleMessage(client, message.toString()))
    for (const m of pending) gateway.handleMessage(client, m)
  })

  // ── HTTP Status Endpoint ─────────────────────────────────────────────────
  fastify.get('/status', async (_request, reply) => {
    return reply.send({
      status: 'online',
      timestamp: new Date().toISOString(),
      service: 'RadioHub Realtime Playout Gateway',
    })
  })

  // ── Broadcast Alert Ingestion (agent or station operator only) ───────────
  fastify.post('/alert', async (request, reply) => {
    const parsed = alertSchema.safeParse(request.body)
    if (!parsed.success) {
      return reply.status(400).send({ error: 'Missing radioId or alert code' })
    }
    const body = parsed.data

    const actor = await authorizeStationActor(fastify, request, body.radioId)
    if (!actor) return reply.status(401).send({ error: 'Unauthorized' })

    gateway.broadcastToStation(body.radioId, {
      type: 'evt.agent.error',
      code: body.code,
      message: body.message || 'Broadcast alert triggered',
      fatal: Boolean(body.fatal),
      metadata: body.metadata,
      timestamp: new Date().toISOString(),
    })

    return reply.send({ success: true, timestamp: new Date().toISOString() })
  })

  // ── Broadcast Recovery Ingestion (agent or station operator only) ────────
  fastify.post('/recover', async (request, reply) => {
    const parsed = recoverSchema.safeParse(request.body)
    if (!parsed.success) {
      return reply.status(400).send({ error: 'Missing radioId' })
    }
    const body = parsed.data

    const actor = await authorizeStationActor(fastify, request, body.radioId)
    if (!actor) return reply.status(401).send({ error: 'Unauthorized' })

    gateway.broadcastToStation(body.radioId, {
      type: 'evt.agent.recovered',
      code: body.code || 'SIGNAL_RESTORED',
      message: body.message || 'Signal restored and playback normalized',
      timestamp: new Date().toISOString(),
    })

    return reply.send({ success: true, timestamp: new Date().toISOString() })
  })
}
