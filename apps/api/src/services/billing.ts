import { prisma } from '../utils/prisma'

export interface CheckoutSessionParams {
  radioId: string
  plan: 'STARTER' | 'PRO' | 'ENTERPRISE'
  successUrl: string
  cancelUrl: string
}

export const BillingService = {
  createCheckoutSession: async (params: CheckoutSessionParams) => {
    const { radioId, plan, successUrl, cancelUrl } = params
    
    // In a real implementation we would call:
    // const session = await stripe.checkout.sessions.create({ ... })
    // For our simulated high-fidelity SaaS billing, we return a mock URL pointing to our backend simulation
    const mockSessionId = `sess_sim_${radioId}_${Date.now()}`
    
    return {
      id: mockSessionId,
      url: `http://localhost:3000/settings/billing?checkout_session=${mockSessionId}&plan=${plan}`
    }
  },

  /** Extracts the radioId from a simulated session id: `sess_sim_<radioId>_<ts>`. */
  radioIdFromSession: (sessionId: string): string | null => {
    const m = /^sess_sim_([A-Za-z0-9]+)_\d+$/.exec(sessionId)
    return m ? m[1] : null
  },

  handleWebhook: async (sessionId: string, plan: string) => {
    const radioId = BillingService.radioIdFromSession(sessionId)

    if (!radioId) throw new Error('Invalid session ID')

    // Update subscription plan in database
    await prisma.radio.update({
      where: { id: radioId },
      data: {
        plan: plan.toUpperCase(),
        isActive: true
      }
    })

    return { success: true, radioId, plan }
  }
}
