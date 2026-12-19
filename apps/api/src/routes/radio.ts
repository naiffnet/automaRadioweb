import { FastifyPluginAsync } from 'fastify'
import { z } from 'zod'
import path from 'path'
import fs from 'fs'
import { prisma } from '../utils/prisma'
import { authenticate } from '../middleware/auth'
import { encryptSecret } from '../utils/crypto'
import { authorizeStationActor, generateAgentToken, getMembershipRole, ROLE_RANK } from '../middleware/station-auth'
import { generateDailyLog } from '../services/log-generator'
import { saveValidatedUpload, UploadRejected } from '../utils/upload'

const createAgentSchema = z.object({
  name: z.string().min(1).max(80),
  type: z.enum(['CLOUD_HEADLESS', 'STUDIO_EDGE']).default('STUDIO_EDGE'),
})

const updateRadioSchema = z.object({
  // No line breaks or Liquidsoap interpolation markers in names that end up in generated configs.
  name: z.string().min(2).max(120).regex(/^[^\r\n#{}]*$/, 'Nome contém caracteres inválidos.').optional(),
  description: z.string().optional(),
  website: z.string().url().optional().or(z.literal('')),
  streamHost: z.string().optional(),
  streamPort: z.number().optional(),
  streamMount: z.string().optional(),
  streamPassword: z.string().optional(),
  streamBitrate: z.number().optional(),
  logo: z.string().optional(),
  // `plan` is intentionally NOT accepted here: plans change only through billing.
  primaryColor: z.string().optional(),
  domain: z.string().optional(),
})

export const radioRoutes: FastifyPluginAsync = async (fastify) => {
  // Attach authenticate to all routes in this plugin
  fastify.addHook('preHandler', authenticate)

  // ── GET /radios/public ───────────────────────────────────────────────────
  // Public directory of active stations for listeners and mobile apps
  fastify.get('/public', { config: { skipAuth: true } }, async (request, reply) => {
    const radios = await prisma.radio.findMany({
      select: {
        id: true,
        name: true,
        description: true,
        logo: true,
        primaryColor: true,
        domain: true,
        website: true,
        streamHost: true,
        streamPort: true,
        streamMount: true,
      },
      take: 50,
    })

    const safeList = radios.map((r) => {
      const streamUrl =
        r.streamHost && r.streamMount
          ? `http://${r.streamHost}:${r.streamPort || 8000}${r.streamMount.startsWith('/') ? r.streamMount : '/' + r.streamMount}`
          : 'http://localhost:8000/live'

      return {
        id: r.id,
        name: r.name,
        description: r.description,
        logo: r.logo || '/placeholder-logo.png',
        primaryColor: r.primaryColor || '#3b82f6',
        domain: r.domain,
        website: r.website,
        streamUrl,
      }
    })

    return reply.send({ data: safeList })
  })

  // ── GET /radios/public/:idOrSlug ─────────────────────────────────────────
  // Public station details, live stream URL and recently played tracks
  fastify.get('/public/:idOrSlug', { config: { skipAuth: true } }, async (request, reply) => {
    const { idOrSlug } = request.params as { idOrSlug: string }

    const radio = await prisma.radio.findFirst({
      where: {
        OR: [{ id: idOrSlug }, { domain: idOrSlug }],
      },
      select: {
        id: true,
        name: true,
        description: true,
        logo: true,
        primaryColor: true,
        domain: true,
        website: true,
        streamHost: true,
        streamPort: true,
        streamMount: true,
        streamBitrate: true,
      },
    })

    if (!radio) {
      return reply.status(404).send({ error: 'Rádio não encontrada.' })
    }

    const streamUrl =
      radio.streamHost && radio.streamMount
        ? `http://${radio.streamHost}:${radio.streamPort || 8000}${radio.streamMount.startsWith('/') ? radio.streamMount : '/' + radio.streamMount}`
        : 'http://localhost:8000/live'

    // Fetch recent played tracks from AsRunLog
    const recentLogs = await prisma.asRunLog.findMany({
      where: { radioId: radio.id },
      orderBy: { startedAt: 'desc' },
      take: 10,
    })

    return reply.send({
      id: radio.id,
      name: radio.name,
      description: radio.description,
      logo: radio.logo || '/placeholder-logo.png',
      primaryColor: radio.primaryColor || '#3b82f6',
      domain: radio.domain,
      website: radio.website,
      streamUrl,
      bitrate: radio.streamBitrate || 128,
      recentTracks: recentLogs.map((l) => ({
        id: l.id,
        title: l.title,
        artist: l.artist,
        category: l.category,
        startedAt: l.startedAt,
        durationSec: l.durationSec,
      })),
    })
  })

  // ── GET /radios/:id ──────────────────────────────────────────────────────
  fastify.get('/:id', async (request, reply) => {
    const { id } = request.params as { id: string }
    const { radioId } = request.user

    // Users can only access their own radio (or super admins)
    if (id !== radioId && request.user.role !== 'SUPER_ADMIN') {
      return reply.status(403).send({ error: 'Acesso negado.' })
    }

    const radio = await prisma.radio.findUnique({
      where: { id },
      include: {
        members: {
          include: { user: { select: { id: true, name: true, email: true, avatar: true } } },
        },
      },
    })

    if (!radio) {
      return reply.status(404).send({ error: 'Rádio não encontrada.' })
    }

    const { streamPassword, ...safeRadio } = radio
    return reply.send({
      ...safeRadio,
      hasStreamPassword: !!streamPassword,
    })
  })

  // ── PATCH /radios/:id ────────────────────────────────────────────────────
  fastify.patch('/:id', async (request, reply) => {
    const { id } = request.params as { id: string }
    const { radioId } = request.user

    if (id !== radioId && request.user.role !== 'SUPER_ADMIN') {
      return reply.status(403).send({ error: 'Acesso negado.' })
    }

    // RBAC: Verify if user is OWNER or ADMIN
    if (request.user.role !== 'SUPER_ADMIN') {
      const membership = await prisma.radioMember.findUnique({
        where: {
          userId_radioId: {
            userId: request.user.userId,
            radioId: id,
          },
        },
      })

      if (!membership || !['OWNER', 'ADMIN'].includes(membership.role)) {
        return reply.status(403).send({
          error: 'Apenas administradores ou proprietários podem alterar as configurações da rádio.',
        })
      }
    }

    const result = updateRadioSchema.safeParse(request.body)
    if (!result.success) {
      return reply.status(400).send({
        error: 'Validation Error',
        message: result.error.errors[0].message,
      })
    }

    const updateData = { ...result.data }
    if (updateData.streamPassword) {
      updateData.streamPassword = encryptSecret(updateData.streamPassword) ?? undefined
    }

    const radio = await prisma.radio.update({
      where: { id },
      data: updateData,
    })

    const { streamPassword, ...safeRadio } = radio
    return reply.send({
      ...safeRadio,
      hasStreamPassword: !!streamPassword,
    })
  })

  // ── GET /radios/:id/stats ────────────────────────────────────────────────
  fastify.get('/:id/stats', async (request, reply) => {
    const { id } = request.params as { id: string }
    const { radioId } = request.user

    if (id !== radioId && request.user.role !== 'SUPER_ADMIN') {
      return reply.status(403).send({ error: 'Acesso negado.' })
    }

    const today = new Date()
    today.setHours(0, 0, 0, 0)

    const [
      totalTracks,
      tracksAddedThisWeek,
      totalPrograms,
      activeAdSpots,
      listenersToday,
      tracksPlayedToday,
    ] = await Promise.all([
      prisma.track.count({ where: { radioId: id, isActive: true } }),
      prisma.track.count({
        where: {
          radioId: id,
          createdAt: { gte: new Date(Date.now() - 7 * 24 * 60 * 60 * 1000) },
        },
      }),
      prisma.program.count({ where: { radioId: id, isActive: true } }),
      prisma.adSpot.count({ where: { radioId: id, isActive: true } }),
      prisma.listenerSession.count({
        where: { radioId: id, connectedAt: { gte: today } },
      }),
      prisma.playHistory.count({
        where: { radioId: id, playedAt: { gte: today } },
      }),
    ])

    return reply.send({
      totalTracks,
      tracksAddedThisWeek,
      totalPrograms,
      activeAdSpots,
      listenersToday,
      tracksPlayedToday,
    })
  })

  // ── POST /radios/:id/agents ──────────────────────────────────────────────
  // Registers a playout agent and returns its token ONCE (only the hash is stored).
  fastify.post('/:id/agents', async (request, reply) => {
    const { id } = request.params as { id: string }
    const role = await getMembershipRole(request.user.userId, id)
    if (!role || (ROLE_RANK[role] ?? -1) < ROLE_RANK.ADMIN) {
      return reply.status(403).send({ error: 'Apenas administradores podem registrar agentes.' })
    }
    const parsed = createAgentSchema.safeParse(request.body ?? {})
    if (!parsed.success) {
      return reply.status(400).send({ error: parsed.error.errors[0].message })
    }
    const { raw, hash } = generateAgentToken()
    const agent = await prisma.agent.create({
      data: { radioId: id, name: parsed.data.name, type: parsed.data.type, tokenHash: hash },
      select: { id: true, name: true, type: true, createdAt: true },
    })
    return reply.status(201).send({
      ...agent,
      token: raw,
      warning: 'Guarde este token agora: ele não será exibido novamente.',
    })
  })

  // ── GET /radios/:id/agents ───────────────────────────────────────────────
  fastify.get('/:id/agents', async (request, reply) => {
    const { id } = request.params as { id: string }
    const role = await getMembershipRole(request.user.userId, id)
    if (!role) return reply.status(403).send({ error: 'Acesso negado.' })
    const agents = await prisma.agent.findMany({
      where: { radioId: id },
      select: { id: true, name: true, type: true, status: true, version: true, lastHeartbeat: true, createdAt: true },
      orderBy: { createdAt: 'desc' },
    })
    return reply.send({ data: agents })
  })

  // ── DELETE /radios/:id/agents/:agentId (revoke) ──────────────────────────
  fastify.delete('/:id/agents/:agentId', async (request, reply) => {
    const { id, agentId } = request.params as { id: string; agentId: string }
    const role = await getMembershipRole(request.user.userId, id)
    if (!role || (ROLE_RANK[role] ?? -1) < ROLE_RANK.ADMIN) {
      return reply.status(403).send({ error: 'Apenas administradores podem revogar agentes.' })
    }
    const res = await prisma.agent.deleteMany({ where: { id: agentId, radioId: id } })
    if (res.count === 0) return reply.status(404).send({ error: 'Agente não encontrado.' })
    return reply.send({ success: true })
  })

  // ── POST /radios/upload-logo ──────────────────────────────────────────────
  fastify.post('/upload-logo', async (request, reply) => {
    const { radioId } = request.user
    if (!radioId) {
      return reply.status(400).send({ error: 'Rádio não identificada.' })
    }

    const data = await request.file()
    if (!data) {
      return reply.status(400).send({ error: 'Nenhum arquivo de logo enviado.' })
    }

    const role = await getMembershipRole(request.user.userId, radioId)
    if (!role || (ROLE_RANK[role] ?? -1) < ROLE_RANK.ADMIN) {
      data.file.resume()
      return reply.status(403).send({ error: 'Apenas administradores podem alterar o logotipo.' })
    }

    const UPLOAD_DIR = path.join(process.cwd(), 'uploads/logos')
    let uniqueName: string
    try {
      uniqueName = (await saveValidatedUpload(data, 'image', UPLOAD_DIR, `logo-${radioId}`)).fileName
    } catch (err) {
      if (err instanceof UploadRejected) return reply.status(400).send({ error: err.userMessage })
      throw err
    }

    const logoUrl = `/uploads/logos/${uniqueName}`
    
    // Auto update radio table
    await prisma.radio.update({
      where: { id: radioId },
      data: { logo: logoUrl }
    })

    return reply.status(201).send({
      message: 'Logotipo atualizado!',
      logoUrl,
    })
  })

  // ── GET /radios/:id/logs/:date (P3-5: Gerador de Log Diário) ───────────────
  fastify.get('/:id/logs/:date', { config: { skipAuth: true } }, async (request, reply) => {
    const { id, date } = request.params as { id: string; date: string }
    const query = request.query as { artistSepMin?: string; titleSepMin?: string }

    if (!/^\d{4}-\d{2}-\d{2}$/.test(date)) {
      return reply.status(400).send({ error: 'Formato de data inválido. Use YYYY-MM-DD.' })
    }

    const actor = await authorizeStationActor(fastify, request, id, 'VIEWER')
    if (!actor) {
      return reply.status(401).send({ error: 'Unauthorized' })
    }

    const [clocks, tracks] = await Promise.all([
      prisma.clock.findMany({
        where: { radioId: id },
        include: { slots: { orderBy: { minuteOffset: 'asc' } } },
        orderBy: { createdAt: 'asc' },
      }),
      prisma.track.findMany({
        where: { radioId: id, isActive: true },
      }),
    ])

    const artistSepMin = query.artistSepMin ? Number(query.artistSepMin) : 60
    const titleSepMin = query.titleSepMin ? Number(query.titleSepMin) : 180

    const dailyLog = generateDailyLog({
      radioId: id,
      date,
      clocks,
      tracks,
      separation: {
        artistSeparationMin: Number.isFinite(artistSepMin) ? artistSepMin : 60,
        titleSeparationMin: Number.isFinite(titleSepMin) ? titleSepMin : 180,
      },
    })

    return reply.send(dailyLog)
  })
}
