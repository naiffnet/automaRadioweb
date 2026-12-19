import { FastifyPluginAsync } from 'fastify'
import { prisma } from '../utils/prisma'
import { authenticate } from '../middleware/auth'
import { WhatsAppService } from '../services/whatsapp'
import { z } from 'zod'

const incomingSchema = z.object({
  radioId: z.string().min(1),
  channel: z.string().max(32).optional(),
  source: z.string().max(32).optional(),
  from: z.string().max(128).optional(),
  fromName: z.string().max(128).optional(),
  senderName: z.string().max(128).optional(),
  content: z.string().min(1).max(2000),
  type: z.enum(['GENERAL', 'MUSIC_REQUEST', 'SHOUTOUT', 'LIVE_MESSAGE', 'SUPPORT']).optional(),
  trackRequest: z.string().max(256).optional(),
})

export const messagesRoutes: FastifyPluginAsync = async (fastify) => {
  fastify.addHook('preHandler', authenticate)

  // ── GET /messages ────────────────────────────────────────────────────────
  fastify.get('/', async (request, reply) => {
    const { radioId } = request.user
    const { type, unread, page = '1' } = request.query as {
      type?: string
      unread?: string
      page?: string
    }

    const where = {
      radioId: radioId!,
      ...(type && { type: type as any }),
      ...(unread === 'true' && { isRead: false }),
    }

    const [messages, total] = await Promise.all([
      prisma.message.findMany({
        where,
        orderBy: { createdAt: 'desc' },
        take: 50,
        skip: (parseInt(page) - 1) * 50,
      }),
      prisma.message.count({ where }),
    ])

    return reply.send({ data: messages, total })
  })

  // ── PATCH /messages/:id/read ─────────────────────────────────────────────
  fastify.patch('/:id/read', async (request, reply) => {
    const { id } = request.params as { id: string }
    const { radioId } = request.user
    const res = await prisma.message.updateMany({ where: { id, radioId: radioId! }, data: { isRead: true } })
    if (res.count === 0) return reply.status(404).send({ error: 'Mensagem não encontrada.' })
    return reply.send({ success: true })
  })

  // ── POST /messages/incoming ──────────────────────────────────────────────
  // Webhook endpoint for WhatsApp / chat messages (no auth required)
  fastify.post(
    '/incoming',
    { config: { skipAuth: true } },
    async (request, reply) => {
      const parsed = incomingSchema.safeParse(request.body)
      if (!parsed.success) {
        return reply.status(400).send({ error: 'Payload inválido.' })
      }
      const body = parsed.data
      const radioId = body.radioId
      // Accept both the canonical fields and the legacy web/mobile ones.
      const channel = body.channel || body.source || 'WEB'
      const from = body.from || 'anonymous'
      const fromName = body.fromName || body.senderName
      const { content, type, trackRequest } = body

      const radio = await prisma.radio.findUnique({ where: { id: radioId }, select: { id: true } })
      if (!radio) return reply.status(404).send({ error: 'Rádio não encontrada.' })

      const message = await prisma.message.create({
        data: {
          radioId,
          channel,
          from,
          fromName,
          content,
          type: type || 'GENERAL',
          trackRequest,
        },
      })

      return reply.status(201).send({ id: message.id })
    }
  )

  // ── GET /messages/requests ────────────────────────────────────────────────
  // Music requests queue for the studio
  fastify.get('/requests', async (request, reply) => {
    const { radioId } = request.user
    const requests = await prisma.message.findMany({
      where: { radioId: radioId!, type: 'MUSIC_REQUEST', isRead: false },
      orderBy: { createdAt: 'asc' },
      take: 20,
    })
    return reply.send({ data: requests })
  })

  // ── GET /messages/whatsapp/webhook ─────────────────────────────────────────
  // Verification webhook for Meta developer setup
  fastify.get(
    '/whatsapp/webhook',
    { config: { skipAuth: true } },
    async (request, reply) => {
      try {
        const challenge = WhatsAppService.verifyWebhook(request.query as any)
        return reply.send(challenge)
      } catch (err: any) {
        fastify.log.warn({ err }, 'WhatsApp webhook verification failed')
        return reply.status(403).send({ error: 'Verificação do webhook falhou.' })
      }
    }
  )

  // ── POST /messages/whatsapp/webhook ────────────────────────────────────────
  // Incoming message webhook from Meta Graph API
  fastify.post(
    '/whatsapp/webhook',
    { config: { skipAuth: true } },
    async (request, reply) => {
      try {
        const message = await WhatsAppService.handleIncomingPayload(request.body)
        return reply.status(200).send({ success: true, messageId: message?.id })
      } catch (err: any) {
        fastify.log.error(err)
        // Always return 200 to WhatsApp to avoid hook retries, but log errors
        return reply.status(200).send({ success: false })
      }
    }
  )

  // ── POST /messages/:id/reply ──────────────────────────────────────────────
  // Send reply message via WhatsApp API
  fastify.post('/:id/reply', async (request, reply) => {
    const { id } = request.params as { id: string }
    const { text } = (request.body ?? {}) as { text?: string }
    if (!text || typeof text !== 'string' || text.length > 4096) {
      return reply.status(400).send({ error: 'Texto da resposta inválido.' })
    }
    const { radioId } = request.user

    const message = await prisma.message.findFirst({
      where: { id, radioId: radioId! },
    })

    if (!message) {
      return reply.status(404).send({ error: 'Mensagem original não encontrada.' })
    }

    // Call WhatsApp send API
    const result = await WhatsAppService.sendMessage(message.from, text)

    // Mark original message as read
    await prisma.message.update({
      where: { id },
      data: { isRead: true },
    })

    return reply.send(result)
  })
}
