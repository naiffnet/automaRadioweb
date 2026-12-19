import { FastifyPluginAsync } from 'fastify'
import { z } from 'zod'
import fs from 'fs'
import path from 'path'
import { prisma } from '../utils/prisma'
import { authenticate } from '../middleware/auth'
import { getMembershipRole, ROLE_RANK } from '../middleware/station-auth'
import { saveValidatedUpload, UploadRejected } from '../utils/upload'

async function canModerate(userId: string, radioId: string | undefined): Promise<boolean> {
  if (!radioId) return false
  const role = await getMembershipRole(userId, radioId)
  return !!role && (ROLE_RANK[role] ?? -1) >= ROLE_RANK.PRODUCER
}

const advertiserSchema = z.object({
  name: z.string().min(2),
  cnpj: z.string().optional(),
  email: z.string().email().optional().or(z.literal('')),
  phone: z.string().optional(),
})

const adSpotSchema = z.object({
  advertiserId: z.string(),
  name: z.string().min(2),
  audioUrl: z.string().min(1),
  durationSec: z.number().min(1),
  timesPerHour: z.number().min(1).max(12).default(1),
  activeHours: z.array(z.object({ from: z.string(), to: z.string() })).optional(),
  startsAt: z.string().optional(),
  endsAt: z.string().optional(),
})

export const adsRoutes: FastifyPluginAsync = async (fastify) => {
  fastify.addHook('preHandler', authenticate)

  // ── Advertisers CRUD ─────────────────────────────────────────────────────
  fastify.get('/advertisers', async (request, reply) => {
    const { radioId } = request.user
    const advertisers = await prisma.advertiser.findMany({
      where: { radioId: radioId!, isActive: true },
      include: { _count: { select: { adSpots: true } } },
      orderBy: { name: 'asc' },
    })
    return reply.send({ data: advertisers })
  })

  fastify.post('/advertisers', async (request, reply) => {
    const { radioId } = request.user
    const result = advertiserSchema.safeParse(request.body)
    if (!result.success) {
      return reply.status(400).send({ error: result.error.errors[0].message })
    }
    const advertiser = await prisma.advertiser.create({
      data: { ...result.data, radioId: radioId! },
    })
    return reply.status(201).send(advertiser)
  })

  // ── Ad Spots ─────────────────────────────────────────────────────────────
  fastify.get('/spots', async (request, reply) => {
    const { radioId } = request.user
    const spots = await prisma.adSpot.findMany({
      where: { radioId: radioId!, isActive: true },
      include: { advertiser: true },
      orderBy: { createdAt: 'desc' },
    })
    const formatted = spots.map(spot => ({
      ...spot,
      activeHours: spot.activeHours ? JSON.parse(spot.activeHours) : null
    }))
    return reply.send({ data: formatted })
  })

  fastify.post('/spots', async (request, reply) => {
    const { radioId } = request.user
    const result = adSpotSchema.safeParse(request.body)
    if (!result.success) {
      return reply.status(400).send({ error: result.error.errors[0].message })
    }

    const advertiser = await prisma.advertiser.findFirst({
      where: { id: result.data.advertiserId, radioId: radioId! },
      select: { id: true },
    })
    if (!advertiser) {
      return reply.status(404).send({ error: 'Anunciante não encontrado.' })
    }

    const { startsAt, endsAt, activeHours, ...rest } = result.data
    const spot = await prisma.adSpot.create({
      data: {
        ...rest,
        isActive: false, // Inicia inativo aguardando aprovação na moderação
        activeHours: activeHours ? JSON.stringify(activeHours) : null,
        radioId: radioId!,
        startsAt: startsAt ? new Date(startsAt) : undefined,
        endsAt: endsAt ? new Date(endsAt) : undefined,
      },
      include: { advertiser: true },
    })
    return reply.status(201).send({
      ...spot,
      activeHours: spot.activeHours ? JSON.parse(spot.activeHours) : null
    })
  })

  // ── Record ad play ────────────────────────────────────────────────────────
  fastify.post('/spots/:id/played', async (request, reply) => {
    const { id } = request.params as { id: string }
    const { completed = false } = (request.body ?? {}) as { completed?: boolean }
    const { radioId } = request.user

    const res = await prisma.adSpot.updateMany({
      where: { id, radioId: radioId! },
      data: {
        totalPlays: { increment: 1 },
        ...(completed && { completedPlays: { increment: 1 } }),
      },
    })
    if (res.count === 0) return reply.status(404).send({ error: 'Spot não encontrado.' })

    return reply.send({ success: true })
  })

  // ── Get campaign report ───────────────────────────────────────────────────
  fastify.get('/spots/:id/report', async (request, reply) => {
    const { id } = request.params as { id: string }
    const { radioId } = request.user

    const spot = await prisma.adSpot.findFirst({
      where: { id, radioId: radioId! },
      include: { advertiser: true },
    })

    if (!spot) return reply.status(404).send({ error: 'Spot não encontrado.' })

    const formattedSpot = {
      ...spot,
      activeHours: spot.activeHours ? JSON.parse(spot.activeHours) : null
    }

    const completionRate =
      spot.totalPlays > 0
        ? ((spot.completedPlays / spot.totalPlays) * 100).toFixed(1)
        : '0'

    return reply.send({
      spot: formattedSpot,
      report: {
        totalPlays: spot.totalPlays,
        completedPlays: spot.completedPlays,
        completionRate: `${completionRate}%`,
        estimatedReach: spot.totalPlays * 10, // rough estimate
      },
    })
  })

  // ── POST /upload ──────────────────────────────────────────────────────────
  fastify.post('/upload', async (request, reply) => {
    const { radioId } = request.user
    if (!radioId) {
      return reply.status(400).send({ error: 'Rádio não identificada.' })
    }

    const data = await request.file()
    if (!data) {
      return reply.status(400).send({ error: 'Nenhum arquivo enviado.' })
    }

    const UPLOAD_DIR = path.join(process.cwd(), 'uploads/ads')
    let uniqueName: string
    try {
      uniqueName = (await saveValidatedUpload(data, 'audio', UPLOAD_DIR, `ad-${radioId}`)).fileName
    } catch (err) {
      if (err instanceof UploadRejected) return reply.status(400).send({ error: err.userMessage })
      throw err
    }

    return reply.status(201).send({
      message: 'Spot enviado!',
      audioUrl: `/uploads/ads/${uniqueName}`,
    })
  })

  // ── Moderation Routes ─────────────────────────────────────────────────────
  fastify.get('/spots/moderation', async (request, reply) => {
    const { radioId } = request.user
    const spots = await prisma.adSpot.findMany({
      where: { radioId: radioId! },
      include: { advertiser: true },
      orderBy: { createdAt: 'desc' },
    })
    const formatted = spots.map(spot => ({
      ...spot,
      activeHours: spot.activeHours ? JSON.parse(spot.activeHours) : null
    }))
    return reply.send({ data: formatted })
  })

  fastify.post('/spots/:id/approve', async (request, reply) => {
    const { id } = request.params as { id: string }
    const { radioId } = request.user
    if (!(await canModerate(request.user.userId, radioId))) {
      return reply.status(403).send({ error: 'Apenas produtores ou administradores podem aprovar spots.' })
    }
    const res = await prisma.adSpot.updateMany({
      where: { id, radioId: radioId! },
      data: { isActive: true },
    })
    if (res.count === 0) return reply.status(404).send({ error: 'Spot não encontrado.' })
    const spot = await prisma.adSpot.findFirst({ where: { id, radioId: radioId! } })
    return reply.send({ success: true, data: spot })
  })

  fastify.post('/spots/:id/reject', async (request, reply) => {
    const { id } = request.params as { id: string }
    const { radioId } = request.user
    if (!(await canModerate(request.user.userId, radioId))) {
      return reply.status(403).send({ error: 'Apenas produtores ou administradores podem rejeitar spots.' })
    }
    const res = await prisma.adSpot.deleteMany({
      where: { id, radioId: radioId! },
    })
    if (res.count === 0) return reply.status(404).send({ error: 'Spot não encontrado.' })
    return reply.send({ success: true })
  })
}
