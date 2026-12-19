import { FastifyPluginAsync } from 'fastify'
import { z } from 'zod'
import { prisma } from '../utils/prisma'
import { authenticate } from '../middleware/auth'
import { authorizeStationActor } from '../middleware/station-auth'
import { buildProofOfPlayCertificate, renderCertificateHtml } from '../services/certificate'

const ingestAsRunSchema = z.object({
  stationId: z.string(),
  trackId: z.string().optional(),
  title: z.string().min(1),
  artist: z.string().default('Unknown'),
  category: z.string().default('MUSIC'),
  startedAt: z.string(),
  endedAt: z.string(),
  durationSec: z.number().int().min(0),
  playedSec: z.number().int().min(0),
  source: z.string().default('AUTO_DJ'),
  isReconciled: z.boolean().default(true),
  advertiserId: z.string().optional(),
  programId: z.string().optional(),
  agentId: z.string().optional(),
  rawMetadata: z.string().optional(),
})

export const asRunRoutes: FastifyPluginAsync = async (fastify) => {
  // ── POST /as-run (Ingest from Playout Agent or API) ──────────────────────
  fastify.post('/', async (request, reply) => {
    const result = ingestAsRunSchema.safeParse(request.body)
    if (!result.success) {
      return reply.status(400).send({
        error: 'Validation Error',
        details: result.error.errors,
      })
    }

    const data = result.data

    // The as-run ledger is proof-of-play for advertisers: only the station's own
    // playout agent (X-Agent-Token) or a station PRODUCER+ may write to it.
    const actor = await authorizeStationActor(fastify, request, data.stationId, 'PRODUCER')
    if (!actor) {
      return reply.status(401).send({ error: 'Unauthorized' })
    }
    if (actor.kind === 'agent') {
      data.agentId = actor.agentId
      data.source = data.source || 'AUTO_DJ'
    } else {
      data.agentId = undefined
      data.isReconciled = false // manual entries are never auto-reconciled
    }
    // Every foreign key must belong to the same station: otherwise an actor of
    // station A could attribute plays to station B's advertiser/program/track.
    const radioId = data.stationId
    const [track, adSpot, advertiser, program] = await Promise.all([
      data.trackId ? prisma.track.findFirst({ where: { id: data.trackId, radioId }, select: { id: true } }) : null,
      data.trackId ? prisma.adSpot.findFirst({ where: { id: data.trackId, radioId }, select: { id: true } }) : null,
      data.advertiserId
        ? prisma.advertiser.findFirst({ where: { id: data.advertiserId, radioId }, select: { id: true } })
        : null,
      data.programId ? prisma.program.findFirst({ where: { id: data.programId, radioId }, select: { id: true } }) : null,
    ])
    if (
      (data.trackId && !track && !adSpot) ||
      (data.advertiserId && !advertiser) ||
      (data.programId && !program)
    ) {
      return reply.status(400).send({ error: 'Referência inválida para esta estação.' })
    }

    const startedAt = new Date(data.startedAt)
    const endedAt = new Date(data.endedAt)

    const logEntry = await prisma.asRunLog.create({
      data: {
        radioId: data.stationId,
        trackId: data.trackId,
        title: data.title,
        artist: data.artist,
        category: data.category,
        startedAt,
        endedAt,
        durationSec: data.durationSec,
        playedSec: data.playedSec,
        source: data.source,
        isReconciled: data.isReconciled,
        advertiserId: data.advertiserId,
        programId: data.programId,
        agentId: data.agentId,
        rawMetadata: data.rawMetadata,
      },
    })

    // If it was an ad spot, update ad metrics
    if (data.category === 'AD_SPOT' && data.trackId) {
      try {
        await prisma.adSpot.updateMany({
          where: { id: data.trackId, radioId: data.stationId },
          data: {
            totalPlays: { increment: 1 },
            completedPlays: data.isReconciled ? { increment: 1 } : undefined,
          },
        })
      } catch {
        // Ignored if trackId was not an ad spot id
      }
    }

    return reply.status(201).send({ status: 'recorded', id: logEntry.id })
  })

  // ── Protected Query Routes ───────────────────────────────────────────────
  fastify.register(async (protectedRoutes) => {
    protectedRoutes.addHook('preHandler', authenticate)

    // GET /as-run/radio/:radioId — Query as-run ledger
    protectedRoutes.get('/radio/:radioId', async (request, reply) => {
      const { radioId } = request.params as { radioId: string }
      const { user } = request

      if (user.role !== 'SUPER_ADMIN' && user.radioId !== radioId) {
        return reply.status(403).send({ error: 'Acesso negado.' })
      }

      const query = request.query as {
        category?: string
        advertiserId?: string
        isReconciled?: string
        from?: string
        to?: string
        page?: string
        limit?: string
      }

      const page = Math.max(1, parseInt(query.page || '1', 10))
      const limit = Math.min(100, Math.max(1, parseInt(query.limit || '50', 10)))
      const skip = (page - 1) * limit

      const where: any = { radioId }
      if (query.category) where.category = query.category
      if (query.advertiserId) where.advertiserId = query.advertiserId
      if (query.isReconciled !== undefined) {
        where.isReconciled = query.isReconciled === 'true'
      }
      if (query.from || query.to) {
        where.startedAt = {}
        if (query.from) where.startedAt.gte = new Date(query.from)
        if (query.to) where.startedAt.lte = new Date(query.to)
      }

      const [total, logs] = await Promise.all([
        prisma.asRunLog.count({ where }),
        prisma.asRunLog.findMany({
          where,
          orderBy: { startedAt: 'desc' },
          skip,
          take: limit,
          include: {
            advertiser: { select: { id: true, name: true } },
            program: { select: { id: true, title: true } },
          },
        }),
      ])

      return reply.send({
        total,
        page,
        limit,
        totalPages: Math.ceil(total / limit),
        data: logs,
      })
    })

    // GET /as-run/radio/:radioId/report/advertiser/:advertiserId — Advertiser audit certificate
    protectedRoutes.get('/radio/:radioId/report/advertiser/:advertiserId', async (request, reply) => {
      const { radioId, advertiserId } = request.params as { radioId: string; advertiserId: string }
      const { user } = request

      if (user.role !== 'SUPER_ADMIN' && user.radioId !== radioId) {
        return reply.status(403).send({ error: 'Acesso negado.' })
      }

      const advertiser = await prisma.advertiser.findFirst({
        where: { id: advertiserId, radioId },
        select: { id: true, name: true, cnpj: true },
      })

      if (!advertiser) {
        return reply.status(404).send({ error: 'Anunciante não encontrado.' })
      }

      const logs = await prisma.asRunLog.findMany({
        where: { radioId, advertiserId },
        orderBy: { startedAt: 'desc' },
      })

      const totalAired = logs.length
      const reconciledAired = logs.filter((l) => l.isReconciled).length
      const totalSecondsAired = logs.reduce((acc, cur) => acc + cur.playedSec, 0)
      const complianceRate = totalAired > 0 ? (reconciledAired / totalAired) * 100 : 100

      return reply.send({
        advertiser,
        totalAired,
        reconciledAired,
        unreconciledCount: totalAired - reconciledAired,
        totalSecondsAired,
        complianceRatePercent: parseFloat(complianceRate.toFixed(2)),
        logs,
      })
    })

    // GET /as-run/radio/:radioId/certificate/:advertiserId (P4-3: Certificado de Veiculação JSON/HTML)
    protectedRoutes.get('/radio/:radioId/certificate/:advertiserId', async (request, reply) => {
      const { radioId, advertiserId } = request.params as { radioId: string; advertiserId: string }
      const { from, to, format = 'json' } = request.query as { from?: string; to?: string; format?: string }
      const { user } = request

      if (user.role !== 'SUPER_ADMIN' && user.radioId !== radioId) {
        return reply.status(403).send({ error: 'Acesso negado.' })
      }

      const [radio, advertiser] = await Promise.all([
        prisma.radio.findUnique({ where: { id: radioId }, select: { name: true } }),
        prisma.advertiser.findFirst({
          where: { id: advertiserId, radioId },
          select: { id: true, name: true, cnpj: true },
        }),
      ])

      if (!advertiser) {
        return reply.status(404).send({ error: 'Anunciante não encontrado.' })
      }

      const where: any = { radioId, advertiserId }
      if (from || to) {
        where.startedAt = {}
        if (from) where.startedAt.gte = new Date(from)
        if (to) where.startedAt.lte = new Date(to)
      }

      const logs = await prisma.asRunLog.findMany({
        where,
        orderBy: { startedAt: 'asc' },
      })

      const cert = buildProofOfPlayCertificate({
        radioName: radio?.name || 'Emissora',
        advertiser,
        from: from || (logs[0]?.startedAt.toISOString() ?? ''),
        to: to || (logs[logs.length - 1]?.endedAt.toISOString() ?? ''),
        entries: logs.map((l) => ({
          id: l.id,
          title: l.title,
          startedAt: l.startedAt.toISOString(),
          endedAt: l.endedAt.toISOString(),
          durationSec: l.durationSec,
          playedSec: l.playedSec,
          isReconciled: l.isReconciled,
          source: l.source,
        })),
      })

      if (format === 'html') {
        return reply.type('text/html; charset=utf-8').send(renderCertificateHtml(cert))
      }
      return reply.send(cert)
    })
  })
}
