import type { FastifyPluginAsync } from 'fastify'
import { prisma } from '../utils/prisma'
import { RealtimeGateway } from '../services/gateway'

export const healthRoutes: FastifyPluginAsync = async (app) => {
  // ─── Main Comprehensive Health Check ──────────────────────────────────────
  app.get('/', { config: { skipAuth: true } }, async (request, reply) => {
    const startTime = Date.now()
    let dbStatus = 'ok'
    let dbLatencyMs = 0

    try {
      const dbCheckStart = Date.now()
      await prisma.$queryRawUnsafe('SELECT 1')
      dbLatencyMs = Date.now() - dbCheckStart
    } catch (err: any) {
      dbStatus = 'error'
      app.log.error(`[HealthCheck] Database connection failed: ${err.message}`)
    }

    const mem = process.memoryUsage()
    const gatewayStats = RealtimeGateway.getInstance().getStats()
    const uptimeSec = Math.floor(process.uptime())
    const totalDurationMs = Date.now() - startTime

    const isHealthy = dbStatus === 'ok'
    const statusCode = isHealthy ? 200 : 503

    reply.header('Cache-Control', 'no-cache, no-store, must-revalidate')
    return reply.status(statusCode).send({
      status: isHealthy ? 'ok' : 'degraded',
      timestamp: new Date().toISOString(),
      version: '1.0.0',
      uptimeSec,
      totalDurationMs,
      checks: {
        database: {
          status: dbStatus,
          latencyMs: dbLatencyMs,
        },
        memory: {
          rssMb: Math.round(mem.rss / 1024 / 1024 * 100) / 100,
          heapTotalMb: Math.round(mem.heapTotal / 1024 / 1024 * 100) / 100,
          heapUsedMb: Math.round(mem.heapUsed / 1024 / 1024 * 100) / 100,
          externalMb: Math.round(mem.external / 1024 / 1024 * 100) / 100,
        },
        realtimeGateway: gatewayStats,
      },
    })
  })

  // ─── Orchestrator Liveness Probe ──────────────────────────────────────────
  app.get('/liveness', { config: { skipAuth: true } }, async (_request, reply) => {
    reply.header('Cache-Control', 'no-cache')
    return reply.status(200).send({ status: 'alive', timestamp: new Date().toISOString() })
  })

  // ─── Orchestrator Readiness Probe ─────────────────────────────────────────
  app.get('/readiness', { config: { skipAuth: true } }, async (_request, reply) => {
    reply.header('Cache-Control', 'no-cache')
    try {
      await prisma.$queryRawUnsafe('SELECT 1')
      return reply.status(200).send({ status: 'ready', timestamp: new Date().toISOString() })
    } catch (err: any) {
      return reply.status(503).send({ status: 'not_ready', error: 'Database unavailable' })
    }
  })

  // ─── Prometheus Metrics Endpoint ──────────────────────────────────────────
  app.get('/metrics', { config: { skipAuth: true } }, async (_request, reply) => {
    reply.header('Content-Type', 'text/plain; version=0.0.4; charset=utf-8')
    reply.header('Cache-Control', 'no-cache')

    const mem = process.memoryUsage()
    const gatewayStats = RealtimeGateway.getInstance().getStats()
    const uptimeSec = Math.floor(process.uptime())

    let dbConnected = 0
    let radiosCount = 0
    let tracksCount = 0
    let asRunTotal = 0

    try {
      await prisma.$queryRawUnsafe('SELECT 1')
      dbConnected = 1
      radiosCount = await prisma.radio.count()
      tracksCount = await prisma.track.count()
      asRunTotal = await prisma.asRunLog.count()
    } catch {
      dbConnected = 0
    }

    const lines = [
      '# HELP radiohub_uptime_seconds Process uptime in seconds.',
      '# TYPE radiohub_uptime_seconds gauge',
      `radiohub_uptime_seconds ${uptimeSec}`,
      '',
      '# HELP radiohub_memory_heap_bytes Process heap memory used in bytes.',
      '# TYPE radiohub_memory_heap_bytes gauge',
      `radiohub_memory_heap_bytes ${mem.heapUsed}`,
      '',
      '# HELP radiohub_memory_rss_bytes Process RSS memory in bytes.',
      '# TYPE radiohub_memory_rss_bytes gauge',
      `radiohub_memory_rss_bytes ${mem.rss}`,
      '',
      '# HELP radiohub_database_status Database connectivity (1 = connected, 0 = disconnected).',
      '# TYPE radiohub_database_status gauge',
      `radiohub_database_status ${dbConnected}`,
      '',
      '# HELP radiohub_websocket_clients_total Active realtime WebSocket clients by role.',
      '# TYPE radiohub_websocket_clients_total gauge',
      `radiohub_websocket_clients_total{role="OPERATOR"} ${gatewayStats.operators}`,
      `radiohub_websocket_clients_total{role="STUDIO"} ${gatewayStats.studios}`,
      `radiohub_websocket_clients_total{role="AGENT"} ${gatewayStats.agents}`,
      `radiohub_websocket_clients_total{role="LISTENER"} ${gatewayStats.listeners}`,
      '',
      '# HELP radiohub_websocket_rooms_total Active realtime station rooms.',
      '# TYPE radiohub_websocket_rooms_total gauge',
      `radiohub_websocket_rooms_total ${gatewayStats.totalRooms}`,
      '',
      '# HELP radiohub_radios_total Total configured radio stations.',
      '# TYPE radiohub_radios_total gauge',
      `radiohub_radios_total ${radiosCount}`,
      '',
      '# HELP radiohub_tracks_total Total tracks in catalog.',
      '# TYPE radiohub_tracks_total gauge',
      `radiohub_tracks_total ${tracksCount}`,
      '',
      '# HELP radiohub_asrun_logs_total Total as-run broadcast audit entries.',
      '# TYPE radiohub_asrun_logs_total counter',
      `radiohub_asrun_logs_total ${asRunTotal}`,
      '',
    ]

    return reply.status(200).send(lines.join('\n'))
  })
}
