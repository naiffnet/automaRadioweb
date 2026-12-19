import { FastifyPluginAsync, FastifyReply, FastifyRequest } from 'fastify'
import { LiquidsoapService } from '../services/liquidsoap'
import { authenticate } from '../middleware/auth'
import { getMembershipRole, ROLE_RANK } from '../middleware/station-auth'

/**
 * Resolves the station from the JWT and checks the caller's membership role
 * in that station (not the global user role). Sends 400/403 and returns null
 * when the caller may not act.
 */
async function requireStationRole(
  request: FastifyRequest,
  reply: FastifyReply,
  minRole: keyof typeof ROLE_RANK
): Promise<string | null> {
  const { radioId, userId } = request.user
  if (!radioId) {
    reply.status(400).send({ error: 'Rádio não identificada.' })
    return null
  }
  const role = await getMembershipRole(userId, radioId)
  if (!role || (ROLE_RANK[role] ?? -1) < ROLE_RANK[minRole]) {
    reply.status(403).send({ error: 'Permissão insuficiente para esta ação.' })
    return null
  }
  return radioId
}

export const automationRoutes: FastifyPluginAsync = async (fastify) => {
  fastify.addHook('preHandler', authenticate)

  // ── GET /status ── any station member ────────────────────────────────────
  fastify.get('/status', async (request, reply) => {
    const radioId = await requireStationRole(request, reply, 'VIEWER')
    if (!radioId) return reply
    const status = LiquidsoapService.getStatus(radioId)
    return reply.send(status)
  })

  // Starting/stopping the automation takes the station on or off the air:
  // PRODUCER or above only.

  // ── POST /start ───────────────────────────────────────────────────────────
  fastify.post('/start', async (request, reply) => {
    const radioId = await requireStationRole(request, reply, 'PRODUCER')
    if (!radioId) return reply
    const status = await LiquidsoapService.start(radioId)
    return reply.send({
      success: true,
      status: status.status,
      isSimulated: status.isSimulated,
      pid: status.pid,
    })
  })

  // ── POST /stop ────────────────────────────────────────────────────────────
  fastify.post('/stop', async (request, reply) => {
    const radioId = await requireStationRole(request, reply, 'PRODUCER')
    if (!radioId) return reply
    const status = LiquidsoapService.stop(radioId)
    return reply.send({
      success: true,
      status: status.status,
    })
  })

  // ── POST /reload ──────────────────────────────────────────────────────────
  fastify.post('/reload', async (request, reply) => {
    const radioId = await requireStationRole(request, reply, 'PRODUCER')
    if (!radioId) return reply
    const status = await LiquidsoapService.reload(radioId)
    return reply.send({
      success: true,
      status: status.status,
      isSimulated: status.isSimulated,
      pid: status.pid,
    })
  })
}
