import assert from 'assert'
import { checkStorageLimit } from '../middleware/limits'
import { WebhookDispatcher } from '../services/webhook-dispatcher'
import { PlaylistCompiler } from '../services/playlist-compiler'
import { AIService } from '../services/ai'
import { prisma } from '../utils/prisma'

async function runTests() {
  console.log('🤖 Starting automated Security and Robustness Spec Suite...\n')

  let passed = 0
  let failed = 0

  // Must await: without it, async tests always "passed" even when they threw.
  async function test(name: string, fn: () => void | Promise<void>) {
    try {
      await fn()
      console.log(` ✅ PASS: ${name}`)
      passed++
    } catch (e: any) {
      console.error(` ❌ FAIL: ${name}`)
      console.error(e)
      failed++
    }
  }

  // ─── Test 1: Webhook Configuration Storage ───
  await test('WebhookDispatcher config storage & retrieval', () => {
    const originalConfigs = WebhookDispatcher.getConfigs()
    
    const mockConfig = {
      radioId: 'test_radio_id_123',
      url: 'https://test-webhook.com/endpoint',
      events: ['track.started'],
      apiKey: 'test_secret_key_abc',
      isActive: true
    }

    // Save
    WebhookDispatcher.saveConfigs([...originalConfigs, mockConfig])
    
    // Retrieve
    const current = WebhookDispatcher.getConfigs()
    const found = current.find(c => c.radioId === 'test_radio_id_123')
    
    assert.ok(found, 'Should retrieve saved webhook config')
    assert.strictEqual(found?.url, 'https://test-webhook.com/endpoint')
    assert.strictEqual(found?.events[0], 'track.started')

    // Clean up
    WebhookDispatcher.saveConfigs(originalConfigs)
  })

  // ─── Test 2: Webhook Audit Logs ───
  await test('WebhookDispatcher logs insertion', () => {
    const radioId = `test_log_radio_456_${Date.now()}`
    
    // Add mock log
    WebhookDispatcher.addLog({
      radioId,
      event: 'ad.played',
      url: 'https://webhook.org/logs',
      payload: { test: true },
      statusCode: 200,
      response: 'OK'
    })

    const logs = WebhookDispatcher.getLogs(radioId)
    assert.strictEqual(logs.length, 1, 'Should find 1 logged webhook event')
    assert.strictEqual(logs[0].event, 'ad.played')
    assert.strictEqual(logs[0].statusCode, 200)
    assert.strictEqual(logs[0].response, 'OK')
  })

  // ─── Test 3: Limits Verification Mock Reply ───
  await test('checkStorageLimit mock evaluation', async () => {
    // Mock Fastify Request and Reply
    let replyStatus: number = 200
    let replySentPayload: any = null

    const mockRequest: any = {
      user: { radioId: 'non_existent_radio_id' }
    }

    const mockReply: any = {
      status(code: number) {
        replyStatus = code
        return this
      },
      send(payload: any) {
        replySentPayload = payload
        return this
      }
    }

    await checkStorageLimit(mockRequest, mockReply)
    assert.strictEqual(replyStatus, 404, 'Non-existent radio should return 404')
    assert.strictEqual(replySentPayload.error, 'Rádio não encontrada.')
  })

  // ─── Test 4: AI Service Fallbacks ───
  await test('AIService script generation fallback without API keys', async () => {
    const script = await AIService.generateScript('weather', 'Weather alert')
    assert.ok(script, 'Should return fallback script template')
    assert.ok(script.includes('programação'), 'Should contain fallback programming text')
  })

  await test('AIService TTS voice synthesis fallback', async () => {
    const result = await AIService.generateSpeech('Hello listener', 'mock_voice_id_789')
    assert.ok(result.audioUrl, 'Should return a valid fallback audio URL')
    assert.ok(result.audioUrl.endsWith('.mp3'), 'Fallback audio should be mp3 path')
  })

  // ─── Summary ───
  console.log(`\n🏁 Spec Run Summary: ${passed} passed, ${failed} failed.\n`)
  if (failed > 0) {
    process.exit(1)
  }
}

runTests().catch(err => {
  console.error('Fatal spec runner failure:', err)
  process.exit(1)
})
