import { FastifyPluginAsync } from 'fastify'
import { z } from 'zod'
import { PushService } from '../services/push'
import { authenticate } from '../middleware/auth'

const subscribeSchema = z.object({
  subscription: z.any(),
})

const sendTestSchema = z.object({
  title: z.string().min(1),
  body: z.string().min(1),
  url: z.string().optional(),
})

export const pushRoutes: FastifyPluginAsync = async (fastify) => {
  fastify.addHook('preHandler', authenticate)

  // ── GET /push/key ─────────────────────────────────────────────────────────
  fastify.get('/key', async (request, reply) => {
    const key = PushService.getPublicKey()
    return reply.send({ publicKey: key })
  })

  // ── POST /push/subscribe ──────────────────────────────────────────────────
  fastify.post('/subscribe', async (request, reply) => {
    const { radioId, userId } = request.user
    if (!radioId || !userId) {
      return reply.status(400).send({ error: 'Rádio ou usuário não identificados.' })
    }

    const result = subscribeSchema.safeParse(request.body)
    if (!result.success) {
      return reply.status(400).send({ error: result.error.errors[0].message })
    }

    PushService.subscribe(radioId, userId, result.data.subscription)
    return reply.send({ success: true })
  })

  // ── POST /push/send-test ──────────────────────────────────────────────────
  fastify.post('/send-test', async (request, reply) => {
    const { radioId } = request.user
    if (!radioId) {
      return reply.status(400).send({ error: 'Rádio não identificada.' })
    }

    const result = sendTestSchema.safeParse(request.body)
    if (!result.success) {
      return reply.status(400).send({ error: result.error.errors[0].message })
    }

    const report = await PushService.sendNotification(radioId, {
      title: result.data.title,
      body: result.data.body,
      url: result.data.url,
    })

    return reply.send({ success: true, ...report })
  })
}
