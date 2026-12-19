import { FastifyPluginAsync } from 'fastify'
import { z } from 'zod'
import { authenticate } from '../middleware/auth'
import { BillingService } from '../services/billing'
import { getMembershipRole, ROLE_RANK } from '../middleware/station-auth'
import { isProduction } from '../config/security'

export const billingRoutes: FastifyPluginAsync = async (fastify) => {
  // ── POST /billing/checkout ────────────────────────────────────────────────
  fastify.post('/checkout', { preHandler: [authenticate] }, async (request, reply) => {
    const { radioId } = request.user
    const schema = z.object({
      plan: z.enum(['STARTER', 'PRO', 'ENTERPRISE']),
      successUrl: z.string().url(),
      cancelUrl: z.string().url()
    })

    const result = schema.safeParse(request.body)
    if (!result.success) {
      return reply.status(400).send({ error: result.error.errors[0].message })
    }

    try {
      const session = await BillingService.createCheckoutSession({
        radioId: radioId!,
        plan: result.data.plan,
        successUrl: result.data.successUrl,
        cancelUrl: result.data.cancelUrl
      })
      return reply.send(session)
    } catch (err: any) {
      request.log.error({ err }, 'checkout failed')
      return reply.status(500).send({ error: 'Não foi possível iniciar o checkout.' })
    }
  })

  // ── POST /billing/webhook-simulator ───────────────────────────────────────
  // DEV ONLY. Simulates the payment provider webhook. Disabled in production and
  // restricted to the caller's own station when the caller is OWNER/ADMIN.
  fastify.post('/webhook-simulator', { preHandler: [authenticate] }, async (request, reply) => {
    if (isProduction || process.env.BILLING_SIMULATOR !== 'true') {
      return reply.status(404).send({ error: 'Not Found' })
    }

    const schema = z.object({
      sessionId: z.string(),
      plan: z.enum(['STARTER', 'PRO', 'ENTERPRISE']),
    })

    const result = schema.safeParse(request.body)
    if (!result.success) {
      return reply.status(400).send({ error: result.error.errors[0].message })
    }

    const { radioId, userId } = request.user
    if (!radioId || BillingService.radioIdFromSession(result.data.sessionId) !== radioId) {
      return reply.status(403).send({ error: 'Sessão de checkout não pertence à sua rádio.' })
    }
    const role = await getMembershipRole(userId, radioId)
    if (!role || (ROLE_RANK[role] ?? -1) < ROLE_RANK.ADMIN) {
      return reply.status(403).send({ error: 'Apenas administradores podem alterar o plano.' })
    }

    try {
      const outcome = await BillingService.handleWebhook(result.data.sessionId, result.data.plan)
      return reply.send(outcome)
    } catch (err: any) {
      request.log.error({ err }, 'billing simulator failed')
      return reply.status(500).send({ error: 'Falha ao processar pagamento simulado.' })
    }
  })
}
