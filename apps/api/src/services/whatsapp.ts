import { runtimePath } from '../config/security'
import fs from 'fs'
import path from 'path'
import { prisma } from '../utils/prisma'

const WHATSAPP_SENT_DIR = runtimePath('whatsapp_sent')

if (!fs.existsSync(WHATSAPP_SENT_DIR)) {
  fs.mkdirSync(WHATSAPP_SENT_DIR, { recursive: true })
}

export const WhatsAppService = {
  /**
   * Validates Meta WhatsApp Webhook Subscription
   */
  verifyWebhook: (query: {
    'hub.mode'?: string
    'hub.challenge'?: string
    'hub.verify_token'?: string
  }) => {
    const mode = query['hub.mode']
    const token = query['hub.verify_token']
    const challenge = query['hub.challenge']

    const verifyToken = process.env.WHATSAPP_VERIFY_TOKEN || 'radiohub-whatsapp-verify-token-change-me'

    if (mode === 'subscribe' && token === verifyToken) {
      console.log('📡 WhatsApp Webhook Verified successfully!')
      return challenge
    }

    throw new Error('Forbidden: Verification token mismatch')
  },

  /**
   * Parses WhatsApp Webhook Incoming Payload and inserts into database
   */
  handleIncomingPayload: async (body: any) => {
    // Basic Meta WhatsApp message structure validation
    const entry = body.entry?.[0]
    const changes = entry?.changes?.[0]
    const value = changes?.value
    const metadata = value?.metadata
    const message = value?.messages?.[0]
    const contact = value?.contacts?.[0]

    if (!message) return null // Status updates or other webhooks

    const from = message.from // Phone number
    const fromName = contact?.profile?.name || 'WhatsApp Listener'
    const content = message.text?.body || ''
    const messageId = message.id

    // Find radio by some configured metadata or fallback to the first radio
    // In production, we'd lookup based on the phone number ID or business account ID.
    // For local setup, we default to the first radio in database.
    let radio = await prisma.radio.findFirst()
    if (!radio) {
      // Create a default radio if none exists
      radio = await prisma.radio.create({
        data: {
          name: 'RadioHub Demo',
          slug: 'radiohub-demo',
        },
      })
    }

    // Basic AI/rule-based detector for music request
    let type = 'GENERAL'
    let trackRequest: string | null = null

    const lowerContent = content.toLowerCase().trim()
    if (
      lowerContent.startsWith('toca ') ||
      lowerContent.startsWith('pedido ') ||
      lowerContent.startsWith('musica ') ||
      lowerContent.includes('tocar a musica') ||
      lowerContent.includes('toca a musica')
    ) {
      type = 'MUSIC_REQUEST'
      // Extract track name
      trackRequest = content
        .replace(/^(toca|pedido|musica|tocar a musica|toca a musica)\s+/i, '')
        .trim()
    }

    const newMessage = await prisma.message.create({
      data: {
        radioId: radio.id,
        channel: 'whatsapp',
        from,
        fromName,
        content,
        type,
        trackRequest,
      },
    })

    console.log(`💬 New WhatsApp message from ${fromName} (${from}): "${content}" [Type: ${type}]`)
    return newMessage
  },

  /**
   * Sends an outgoing message through Meta Graph API or locally simulates it
   */
  sendMessage: async (to: string, text: string) => {
    const token = process.env.WHATSAPP_TOKEN
    const phoneId = process.env.WHATSAPP_PHONE_NUMBER_ID

    console.log(`📤 Outgoing WhatsApp message to ${to}: "${text}"`)

    if (token && phoneId) {
      try {
        const url = `https://graph.facebook.com/v18.0/${phoneId}/messages`
        const response = await fetch(url, {
          method: 'POST',
          headers: {
            'Authorization': `Bearer ${token}`,
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            messaging_product: 'whatsapp',
            recipient_type: 'individual',
            to,
            type: 'text',
            text: { preview_url: false, body: text },
          }),
        })

        if (!response.ok) {
          const errBody = await response.json().catch(() => ({}))
          console.error('Meta API Error payload:', errBody)
          throw new Error(`Meta API error: ${response.statusText}`)
        }

        const data = (await response.json()) as any
        return { success: true, messageId: data.messages?.[0]?.id, simulated: false }
      } catch (err: any) {
        console.error('Failed to send WhatsApp message via Meta:', err.message)
        // Fallback to simulation
      }
    }

    // Simulation fallback
    const mockFile = path.join(WHATSAPP_SENT_DIR, `msg_${Date.now()}_${to}.json`)
    fs.writeFileSync(
      mockFile,
      JSON.stringify(
        {
          timestamp: new Date().toISOString(),
          to,
          content: text,
          status: 'simulated_sent',
        },
        null,
        2
      )
    )

    return { success: true, file: mockFile, simulated: true }
  },
}
