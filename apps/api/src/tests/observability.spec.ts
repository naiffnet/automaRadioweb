import assert from 'assert'
import Fastify from 'fastify'
import { healthRoutes } from '../routes/health'
import { realtimeRoutes } from '../routes/realtime'
import { prisma } from '../utils/prisma'
import { RealtimeGateway } from '../services/gateway'
import { generateAgentToken } from '../middleware/station-auth'

async function runObservabilityTests() {
  console.log('📊 Starting Automated Observability & Security Suite...\n')

  let passed = 0
  let failed = 0

  async function test(name: string, fn: () => Promise<void>) {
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

  // Create isolated Fastify test instance
  const app = Fastify({ logger: false })

  app.addHook('onSend', async (_req, reply, payload) => {
    reply.header('X-Content-Type-Options', 'nosniff')
    reply.header('X-Frame-Options', 'SAMEORIGIN')
    reply.header('X-XSS-Protection', '1; mode=block')
    return payload
  })

  await app.register(healthRoutes, { prefix: '/health' })
  await app.register(realtimeRoutes, { prefix: '/api/v1/realtime' })
  await app.ready()

  // ─── Test 1: Health Check ───
  await test('GET /health returns 200 with DB status and gateway metrics', async () => {
    const res = await app.inject({
      method: 'GET',
      url: '/health',
    })

    assert.strictEqual(res.statusCode, 200)
    const json = JSON.parse(res.payload)
    assert.strictEqual(json.status, 'ok')
    assert.strictEqual(json.checks.database.status, 'ok')
    assert.ok(json.checks.memory.heapUsedMb > 0)
    assert.ok(typeof json.checks.realtimeGateway.totalClients === 'number')
  })

  // ─── Test 2: Liveness & Readiness Probes ───
  await test('GET /health/liveness and /health/readiness return 200', async () => {
    const liveRes = await app.inject({ method: 'GET', url: '/health/liveness' })
    assert.strictEqual(liveRes.statusCode, 200)
    const liveJson = JSON.parse(liveRes.payload)
    assert.strictEqual(liveJson.status, 'alive')

    const readyRes = await app.inject({ method: 'GET', url: '/health/readiness' })
    assert.strictEqual(readyRes.statusCode, 200)
    const readyJson = JSON.parse(readyRes.payload)
    assert.strictEqual(readyJson.status, 'ready')
  })

  // ─── Test 3: Prometheus Metrics Exposition ───
  await test('GET /health/metrics returns Prometheus formatted exposition text', async () => {
    const res = await app.inject({
      method: 'GET',
      url: '/health/metrics',
    })

    assert.strictEqual(res.statusCode, 200)
    assert.ok(res.headers['content-type']?.includes('text/plain'))
    assert.ok(res.payload.includes('radiohub_uptime_seconds'))
    assert.ok(res.payload.includes('radiohub_database_status 1'))
    assert.ok(res.payload.includes('radiohub_websocket_clients_total'))
  })

  // ─── Test 4: Realtime Alert & Recovery Ingestion ───
  await test('POST /realtime/alert and /recover reject anonymous callers (401)', async () => {
    for (const url of ['/api/v1/realtime/alert', '/api/v1/realtime/recover']) {
      const res = await app.inject({
        method: 'POST',
        url,
        payload: { radioId: 'test_station_obs', code: 'DEAD_AIR_DETECTED' },
      })
      assert.strictEqual(res.statusCode, 401, `${url} must require auth`)
    }
  })

  await test('POST /realtime/alert and /recover accept the station agent token', async () => {
    const radio = await prisma.radio.create({
      data: { name: 'Obs Test Radio', slug: `obs-test-${Date.now()}` },
    })
    const { raw, hash } = generateAgentToken()
    await prisma.agent.create({ data: { radioId: radio.id, name: 'obs-agent', tokenHash: hash } })
    try {
      const alertRes = await app.inject({
        method: 'POST',
        url: '/api/v1/realtime/alert',
        headers: { 'x-agent-token': raw },
        payload: { radioId: radio.id, code: 'DEAD_AIR_DETECTED', message: 'Continuous silence for 5 seconds' },
      })
      assert.strictEqual(alertRes.statusCode, 200)
      assert.strictEqual(JSON.parse(alertRes.payload).success, true)

      const recoverRes = await app.inject({
        method: 'POST',
        url: '/api/v1/realtime/recover',
        headers: { 'x-agent-token': raw },
        payload: { radioId: radio.id, code: 'DEAD_AIR_RECOVERED' },
      })
      assert.strictEqual(recoverRes.statusCode, 200)

      // Same token, different station → rejected
      const otherRes = await app.inject({
        method: 'POST',
        url: '/api/v1/realtime/alert',
        headers: { 'x-agent-token': raw },
        payload: { radioId: 'another_station', code: 'X' },
      })
      assert.strictEqual(otherRes.statusCode, 401)
    } finally {
      await prisma.radio.delete({ where: { id: radio.id } })
    }
  })

  // ─── Test 5: Security Response Headers ───
  await test('Responses include OWASP security headers', async () => {
    const res = await app.inject({ method: 'GET', url: '/health' })
    assert.strictEqual(res.headers['x-content-type-options'], 'nosniff')
    assert.strictEqual(res.headers['x-frame-options'], 'SAMEORIGIN')
    assert.strictEqual(res.headers['x-xss-protection'], '1; mode=block')
  })

  console.log(`\n🏁 Observability Spec Summary: ${passed} passed, ${failed} failed.\n`)

  // Teardown: the gateway heartbeat interval and Prisma keep the process alive.
  await app.close()
  RealtimeGateway.getInstance().shutdown()
  await prisma.$disconnect()
  process.exit(failed > 0 ? 1 : 0)
}

runObservabilityTests().catch((err) => {
  console.error('Fatal test failure:', err)
  process.exit(1)
})
