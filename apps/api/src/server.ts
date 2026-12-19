import Fastify from 'fastify'
import cors from '@fastify/cors'
import jwt from '@fastify/jwt'
import multipart from '@fastify/multipart'
import fastifyStatic from '@fastify/static'
import websocket from '@fastify/websocket'
import path from 'path'

import { authRoutes } from './routes/auth'
import { radioRoutes } from './routes/radio'
import { trackRoutes } from './routes/tracks'
import { analyticsRoutes } from './routes/analytics'
import { programRoutes } from './routes/programs'
import { adsRoutes } from './routes/ads'
import { messagesRoutes } from './routes/messages'
import { usersRoutes } from './routes/users'
import { automationRoutes } from './routes/automation'
import { SchedulerService } from './services/scheduler'
import { aiRoutes } from './routes/ai'
import { pushRoutes } from './routes/push'
import { playlistRoutes } from './routes/playlists'
import { billingRoutes } from './routes/billing'
import { developerRoutes } from './routes/developer'
import { asRunRoutes } from './routes/as-run'
import { realtimeRoutes } from './routes/realtime'
import { healthRoutes } from './routes/health'

import { securityConfig, isProduction } from './config/security'
import { isPublicUploadPath } from './utils/upload'

const app = Fastify({
  logger: {
    redact: [
      'req.headers.authorization',
      'req.headers["x-agent-token"]',
      'req.body.password',
      'req.body.streamPassword',
      'req.body.token',
      'req.body.refreshToken',
      'headers.authorization',
      'headers["x-agent-token"]',
      'body.password',
      'body.streamPassword',
    ],
    transport: {
      target: 'pino-pretty',
      options: {
        colorize: true,
        translateTime: 'SYS:standard',
        ignore: 'pid,hostname',
      },
    },
  },
})

// ─── Start Server Flow ──────────────────────────────────────────────────────
async function startServer() {
  // ─── Plugins ───────────────────────────────────────────────────────────────
  await app.register(fastifyStatic, {
    root: path.join(process.cwd(), 'uploads'),
    prefix: '/uploads/',
    // Only media inside the public subfolders; never JSON/HTML/configs.
    allowedPath: (pathname) => isPublicUploadPath(pathname),
  })

  await app.register(cors, {
    origin: process.env.FRONTEND_URL || 'http://localhost:3000',
    credentials: true,
  })

  await app.register(jwt, {
    secret: securityConfig.jwtSecret,
    sign: {
      expiresIn: securityConfig.accessTokenTtl,
    },
  })

  await app.register(multipart, {
    limits: {
      fileSize: 200 * 1024 * 1024, // 200MB max file size
    },
  })

  await app.register(websocket)

  // ─── Security Response Headers (OWASP Hardening) ───────────────────────────
  app.addHook('onSend', async (request, reply, payload) => {
    reply.header('X-Content-Type-Options', 'nosniff')
    reply.header('X-Frame-Options', 'SAMEORIGIN')
    reply.header('X-XSS-Protection', '1; mode=block')
    reply.header('Referrer-Policy', 'strict-origin-when-cross-origin')
    if (isProduction) {
      reply.header('Strict-Transport-Security', 'max-age=31536000; includeSubDomains')
    }
    return payload
  })

  // ─── Health & Observability Routes ─────────────────────────────────────────
  await app.register(healthRoutes, { prefix: '/health' })

  // Prometheus alias at root /metrics
  app.get('/metrics', { config: { skipAuth: true } }, async (_request, reply) => {
    return reply.redirect('/health/metrics')
  })

  // ─── API Routes ────────────────────────────────────────────────────────────
  const API_PREFIX = '/api/v1'

  await app.register(authRoutes, { prefix: `${API_PREFIX}/auth` })
  await app.register(usersRoutes, { prefix: `${API_PREFIX}/users` })
  await app.register(radioRoutes, { prefix: `${API_PREFIX}/radios` })
  await app.register(trackRoutes, { prefix: `${API_PREFIX}/tracks` })
  await app.register(programRoutes, { prefix: `${API_PREFIX}/programs` })
  await app.register(adsRoutes, { prefix: `${API_PREFIX}/ads` })
  await app.register(analyticsRoutes, { prefix: `${API_PREFIX}/analytics` })
  await app.register(messagesRoutes, { prefix: `${API_PREFIX}/messages` })
  await app.register(automationRoutes, { prefix: `${API_PREFIX}/automation` })
  await app.register(aiRoutes, { prefix: `${API_PREFIX}/ai` })
  await app.register(pushRoutes, { prefix: `${API_PREFIX}/push` })
  await app.register(playlistRoutes, { prefix: `${API_PREFIX}/playlists` })
  await app.register(billingRoutes, { prefix: `${API_PREFIX}/billing` })
  await app.register(developerRoutes, { prefix: `${API_PREFIX}/developer` })
  await app.register(asRunRoutes, { prefix: `${API_PREFIX}/as-run` })
  await app.register(realtimeRoutes, { prefix: `${API_PREFIX}/realtime` })

  // ─── Error Handler ─────────────────────────────────────────────────────────
  app.setErrorHandler((error, request, reply) => {
    app.log.error(error)

    if (error.validation) {
      return reply.status(400).send({
        error: 'Validation Error',
        message: error.message,
        statusCode: 400,
      })
    }

    if (error.statusCode === 401) {
      return reply.status(401).send({
        error: 'Unauthorized',
        message: 'Token inválido ou expirado',
        statusCode: 401,
      })
    }

    const is5xx = !error.statusCode || error.statusCode >= 500
    const message = is5xx && isProduction
      ? 'Erro interno do servidor'
      : (error.message || 'Erro interno do servidor')

    return reply.status(error.statusCode || 500).send({
      error: error.name || 'Internal Server Error',
      message,
      statusCode: error.statusCode || 500,
    })
  })

  // ─── Start Listen ──────────────────────────────────────────────────────────
  const PORT = Number(process.env.PORT) || 3001
  const HOST = process.env.HOST || '0.0.0.0'

  try {
    await app.listen({ port: PORT, host: HOST })
    console.log(`\n🎙️  RadioHub API running at http://localhost:${PORT}`)
    console.log(`📡  Health check: http://localhost:${PORT}/health`)
    console.log(`🔑  API prefix: http://localhost:${PORT}/api/v1\n`)
    
    // Start background job scheduler
    SchedulerService.start()
  } catch (err) {
    app.log.error(err)
    process.exit(1)
  }
}

startServer()
