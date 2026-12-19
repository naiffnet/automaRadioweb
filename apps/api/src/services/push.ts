import { runtimePath } from '../config/security'
import fs from 'fs'
import path from 'path'
import webpush from 'web-push'

const SUBSCRIPTIONS_FILE = runtimePath('push_subscriptions.json')

// Ensure uploads dir exists
if (!fs.existsSync(path.dirname(SUBSCRIPTIONS_FILE))) {
  fs.mkdirSync(path.dirname(SUBSCRIPTIONS_FILE), { recursive: true })
}

// Ensure subscription file exists
if (!fs.existsSync(SUBSCRIPTIONS_FILE)) {
  fs.writeFileSync(SUBSCRIPTIONS_FILE, JSON.stringify([]))
}

// Generate or use VAPID keys
let vapidKeys = {
  publicKey: process.env.VAPID_PUBLIC_KEY || '',
  privateKey: process.env.VAPID_PRIVATE_KEY || '',
}

if (!vapidKeys.publicKey || !vapidKeys.privateKey) {
  // Generate transient keys for dev if not configured in environment
  const generated = webpush.generateVAPIDKeys()
  vapidKeys = generated
}

webpush.setVapidDetails(
  'mailto:support@radiohub.com.br',
  vapidKeys.publicKey,
  vapidKeys.privateKey
)

interface PushSubscription {
  radioId: string
  userId: string
  subscription: any
}

export const PushService = {
  getPublicKey: (): string => {
    return vapidKeys.publicKey
  },

  subscribe: (radioId: string, userId: string, subscription: any): void => {
    const data = fs.readFileSync(SUBSCRIPTIONS_FILE, 'utf-8')
    const subscriptions: PushSubscription[] = JSON.parse(data || '[]')

    // Remove old subscription for the same user
    const filtered = subscriptions.filter(
      (sub) => sub.userId !== userId || sub.radioId !== radioId
    )

    filtered.push({ radioId, userId, subscription })
    fs.writeFileSync(SUBSCRIPTIONS_FILE, JSON.stringify(filtered, null, 2))
  },

  sendNotification: async (
    radioId: string,
    payload: { title: string; body: string; url?: string }
  ): Promise<{ successCount: number; failureCount: number }> => {
    const data = fs.readFileSync(SUBSCRIPTIONS_FILE, 'utf-8')
    const subscriptions: PushSubscription[] = JSON.parse(data || '[]')

    const radioSubs = subscriptions.filter((sub) => sub.radioId === radioId)
    let successCount = 0
    let failureCount = 0

    const payloadString = JSON.stringify(payload)

    for (const sub of radioSubs) {
      try {
        await webpush.sendNotification(sub.subscription, payloadString)
        successCount++
      } catch (err: any) {
        console.error('Failed to send push to user:', sub.userId, err.message)
        failureCount++
        // Clean up expired/unsubscribed push tokens
        if (err.statusCode === 410 || err.statusCode === 404) {
          PushService.unsubscribe(sub.radioId, sub.userId)
        }
      }
    }

    return { successCount, failureCount }
  },

  unsubscribe: (radioId: string, userId: string): void => {
    const data = fs.readFileSync(SUBSCRIPTIONS_FILE, 'utf-8')
    const subscriptions: PushSubscription[] = JSON.parse(data || '[]')
    const filtered = subscriptions.filter(
      (sub) => sub.userId !== userId || sub.radioId !== radioId
    )
    fs.writeFileSync(SUBSCRIPTIONS_FILE, JSON.stringify(filtered, null, 2))
  },
}
