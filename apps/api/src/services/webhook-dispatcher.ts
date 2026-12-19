import { runtimePath } from '../config/security'
import fs from 'fs'
import path from 'path'

const CONFIG_FILE = runtimePath('webhooks_config.json')
const LOGS_FILE = runtimePath('webhooks_logs.json')

export interface WebhookConfig {
  radioId: string
  url: string
  events: string[]
  apiKey: string
  isActive: boolean
}

export interface WebhookLog {
  id: string
  radioId: string
  event: string
  url: string
  payload: any
  statusCode: number
  response: string
  timestamp: string
}

export const WebhookDispatcher = {
  getConfigs: (): WebhookConfig[] => {
    try {
      if (fs.existsSync(CONFIG_FILE)) {
        return JSON.parse(fs.readFileSync(CONFIG_FILE, 'utf-8'))
      }
    } catch (e) {
      console.error(e)
    }
    return []
  },

  saveConfigs: (configs: WebhookConfig[]) => {
    const dir = path.dirname(CONFIG_FILE)
    if (!fs.existsSync(dir)) fs.mkdirSync(dir, { recursive: true })
    fs.writeFileSync(CONFIG_FILE, JSON.stringify(configs, null, 2))
  },

  getLogs: (radioId: string): WebhookLog[] => {
    try {
      if (fs.existsSync(LOGS_FILE)) {
        const logs: WebhookLog[] = JSON.parse(fs.readFileSync(LOGS_FILE, 'utf-8'))
        return logs.filter(l => l.radioId === radioId)
      }
    } catch (e) {
      console.error(e)
    }
    return []
  },

  addLog: (log: Omit<WebhookLog, 'id' | 'timestamp'>) => {
    try {
      const logs: WebhookLog[] = fs.existsSync(LOGS_FILE) 
        ? JSON.parse(fs.readFileSync(LOGS_FILE, 'utf-8'))
        : []
      
      const newLog: WebhookLog = {
        ...log,
        id: `wlog_${Date.now()}_${Math.random().toString(36).substr(2, 5)}`,
        timestamp: new Date().toISOString()
      }
      
      // Keep only last 100 logs globally to prevent file bloating
      logs.unshift(newLog)
      const sliced = logs.slice(0, 100)
      
      const dir = path.dirname(LOGS_FILE)
      if (!fs.existsSync(dir)) fs.mkdirSync(dir, { recursive: true })
      fs.writeFileSync(LOGS_FILE, JSON.stringify(sliced, null, 2))
    } catch (e) {
      console.error(e)
    }
  },

  dispatch: async (radioId: string, event: string, payload: any) => {
    const configs = WebhookDispatcher.getConfigs()
    const config = configs.find(c => c.radioId === radioId && c.isActive)
    
    if (!config || !config.url || !config.events.includes(event)) {
      return // Webhook not configured or not subscribed to this event
    }

    const payloadWithMetadata = {
      event,
      radioId,
      timestamp: new Date().toISOString(),
      data: payload
    }

    try {
      // Fire HTTP request in background without holding main loop
      const response = await fetch(config.url, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-RadioHub-Key': config.apiKey || ''
        },
        body: JSON.stringify(payloadWithMetadata)
      })

      const responseText = await response.text()
      WebhookDispatcher.addLog({
        radioId,
        event,
        url: config.url,
        payload: payloadWithMetadata,
        statusCode: response.status,
        response: responseText.slice(0, 200) // cap size
      })
    } catch (err: any) {
      WebhookDispatcher.addLog({
        radioId,
        event,
        url: config.url,
        payload: payloadWithMetadata,
        statusCode: 500,
        response: err.message || 'Network Failure'
      })
    }
  }
}
