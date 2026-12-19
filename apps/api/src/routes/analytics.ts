import { FastifyPluginAsync } from 'fastify'
import { prisma } from '../utils/prisma'
import { authenticate } from '../middleware/auth'

export const analyticsRoutes: FastifyPluginAsync = async (fastify) => {
  fastify.addHook('preHandler', authenticate)

  // ── GET /analytics/overview ──────────────────────────────────────────────
  // Used by the main dashboard to populate real KPI cards
  fastify.get('/overview', async (request, reply) => {
    const { radioId } = request.user
    if (!radioId) return reply.status(400).send({ error: 'Rádio não identificada.' })

    const now = new Date()
    const todayStart = new Date(now)
    todayStart.setHours(0, 0, 0, 0)

    const weekAgo = new Date(now.getTime() - 7 * 24 * 60 * 60 * 1000)

    const [
      currentListeners,
      listenersToday,
      peakToday,
      listenersThisWeek,
      tracksPlayedToday,
      totalTracks,
      tracksAddedThisWeek,
      activeAdSpots,
      programsToday,
    ] = await Promise.all([
      // Current active listeners (connected but not disconnected)
      prisma.listenerSession.count({
        where: { radioId, disconnectedAt: null },
      }),
      // Unique sessions today
      prisma.listenerSession.count({
        where: { radioId, connectedAt: { gte: todayStart } },
      }),
      // Peak listeners today (approximated by max concurrent within today)
      prisma.listenerSession.count({
        where: { radioId, connectedAt: { gte: todayStart } },
      }),
      // Sessions this week
      prisma.listenerSession.count({
        where: { radioId, connectedAt: { gte: weekAgo } },
      }),
      // Tracks played today
      prisma.playHistory.count({
        where: { radioId, playedAt: { gte: todayStart } },
      }),
      // Total tracks in library
      prisma.track.count({ where: { radioId, isActive: true } }),
      // Tracks added this week
      prisma.track.count({ where: { radioId, createdAt: { gte: weekAgo } } }),
      // Active ad spots
      prisma.adSpot.count({ where: { radioId, isActive: true } }),
      // Programs scheduled today
      prisma.program.count({ where: { radioId, isActive: true } }),
    ])

    return reply.send({
      currentListeners,
      listenersToday,
      listenersThisWeek,
      peakToday,
      tracksPlayedToday,
      totalTracks,
      tracksAddedThisWeek,
      activeAdSpots,
      programsToday,
    })
  })

  // ── GET /analytics/listeners/timeline ───────────────────────────────────
  // Returns hourly listener counts for the last 24 hours (for charts)
  fastify.get('/listeners/timeline', async (request, reply) => {
    const { radioId } = request.user
    if (!radioId) return reply.status(400).send({ error: 'Rádio não identificada.' })

    const { period = '24h' } = request.query as { period?: '24h' | '7d' | '30d' }

    const hoursMap: Record<string, number> = {
      '24h': 24,
      '7d': 24 * 7,
      '30d': 24 * 30,
    }
    const hours = hoursMap[period] || 24
    const since = new Date(Date.now() - hours * 60 * 60 * 1000)

    const sessions = await prisma.listenerSession.findMany({
      where: { radioId, connectedAt: { gte: since } },
      select: { connectedAt: true },
      orderBy: { connectedAt: 'asc' },
    })

    // Group by hour
    const grouped: Record<string, number> = {}
    const groupKey = period === '24h' ? 'hour' : 'day'

    sessions.forEach(({ connectedAt }) => {
      let key: string
      if (groupKey === 'hour') {
        key = connectedAt.toISOString().slice(0, 13) + ':00' // YYYY-MM-DDTHH:00
      } else {
        key = connectedAt.toISOString().slice(0, 10) // YYYY-MM-DD
      }
      grouped[key] = (grouped[key] || 0) + 1
    })

    const timeline = Object.entries(grouped).map(([time, listeners]) => ({
      time,
      listeners,
    }))

    return reply.send({ timeline, period })
  })

  // ── GET /analytics/tracks/top ────────────────────────────────────────────
  fastify.get('/tracks/top', async (request, reply) => {
    const { radioId } = request.user
    if (!radioId) return reply.status(400).send({ error: 'Rádio não identificada.' })

    const { limit = '10' } = request.query as { limit?: string }

    const topTracks = await prisma.track.findMany({
      where: { radioId, isActive: true },
      orderBy: { playCount: 'desc' },
      take: parseInt(limit),
      select: {
        id: true,
        title: true,
        artist: true,
        genre: true,
        playCount: true,
        coverUrl: true,
      },
    })

    return reply.send({ tracks: topTracks })
  })

  // ── POST /analytics/listeners/session ────────────────────────────────────
  // Called by the public player to register listener sessions
  fastify.post('/listeners/session', async (request, reply) => {
    const { radioId, sessionId, device, country, city } = request.body as {
      radioId: string
      sessionId: string
      device?: string
      country?: string
      city?: string
    }

    // Get IP from request headers
    const ipAddress =
      (request.headers['x-forwarded-for'] as string)?.split(',')[0] ||
      request.socket.remoteAddress

    const session = await prisma.listenerSession.create({
      data: {
        radioId,
        sessionId,
        ipAddress,
        device,
        country,
        city,
      },
    })

    return reply.status(201).send({ sessionId: session.id })
  })

  // ── PATCH /analytics/listeners/session/:sessionId ─────────────────────────
  // Called when listener disconnects
  fastify.patch('/listeners/session/:sessionId', async (request, reply) => {
    const { sessionId } = request.params as { sessionId: string }
    const { durationSec } = request.body as { durationSec: number }

    await prisma.listenerSession.updateMany({
      where: { sessionId },
      data: {
        disconnectedAt: new Date(),
        durationSec,
      },
    })

    return reply.send({ success: true })
  })
}
