import { FastifyPluginAsync } from 'fastify'
import { z } from 'zod'
import crypto from 'crypto'
import { authenticate } from '../middleware/auth'
import { WebhookDispatcher, WebhookConfig } from '../services/webhook-dispatcher'

export const developerRoutes: FastifyPluginAsync = async (fastify) => {
  fastify.addHook('preHandler', authenticate)

  // ── GET /developer/config ────────────────────────────────────────────────
  fastify.get('/config', async (request, reply) => {
    const { radioId } = request.user
    const configs = WebhookDispatcher.getConfigs()
    let config = configs.find(c => c.radioId === radioId)

    if (!config) {
      config = {
        radioId: radioId!,
        url: '',
        events: [],
        apiKey: '',
        isActive: false
      }
    }

    return reply.send(config)
  })

  // ── POST /developer/config ───────────────────────────────────────────────
  fastify.post('/config', async (request, reply) => {
    const { radioId } = request.user
    const schema = z.object({
      url: z.string().url().or(z.literal('')),
      events: z.array(z.string()),
      isActive: z.boolean()
    })

    const result = schema.safeParse(request.body)
    if (!result.success) {
      return reply.status(400).send({ error: result.error.errors[0].message })
    }

    const configs = WebhookDispatcher.getConfigs()
    let config = configs.find(c => c.radioId === radioId)

    if (!config) {
      config = {
        radioId: radioId!,
        url: result.data.url,
        events: result.data.events,
        apiKey: crypto.randomBytes(24).toString('hex'),
        isActive: result.data.isActive
      }
      configs.push(config)
    } else {
      config.url = result.data.url
      config.events = result.data.events
      config.isActive = result.data.isActive
    }

    WebhookDispatcher.saveConfigs(configs)
    return reply.send(config)
  })

  // ── GET /developer/logs ──────────────────────────────────────────────────
  fastify.get('/logs', async (request, reply) => {
    const { radioId } = request.user
    const logs = WebhookDispatcher.getLogs(radioId!)
    return reply.send(logs)
  })

  // ── POST /developer/generate-key ──────────────────────────────────────────
  fastify.post('/generate-key', async (request, reply) => {
    const { radioId } = request.user
    const configs = WebhookDispatcher.getConfigs()
    let config = configs.find(c => c.radioId === radioId)

    const newKey = `rh_live_${crypto.randomBytes(24).toString('hex')}`

    if (!config) {
      config = {
        radioId: radioId!,
        url: '',
        events: [],
        apiKey: newKey,
        isActive: false
      }
      configs.push(config)
    } else {
      config.apiKey = newKey
    }

    WebhookDispatcher.saveConfigs(configs)
    return reply.send({ apiKey: newKey })
  })
}
