import assert from 'assert'
import Fastify from 'fastify'
import jwt from '@fastify/jwt'
import { detectFileType, isPublicUploadPath } from '../utils/upload'
import { automationRoutes } from '../routes/automation'
import { liqString } from '../services/liquidsoap'
import { RealtimeGateway } from '../services/gateway'
import { playlistRoutes } from '../routes/playlists'
import { asRunRoutes } from '../routes/as-run'
import { prisma } from '../utils/prisma'
import { signAccessToken } from '../utils/tokens'

/**
 * Regression suite for the Fase 0 security hotfixes
 * (docs/PLANO_IMPLEMENTACAO.md, items U2–U4).
 */
async function run() {
  console.log('🛡️  Starting Hardening Regression Suite...\n')
  let passed = 0
  let failed = 0

  async function test(name: string, fn: () => void | Promise<void>) {
    try {
      await fn()
      console.log(` ✅ PASS: ${name}`)
      passed++
    } catch (e) {
      console.error(` ❌ FAIL: ${name}`)
      console.error(e)
      failed++
    }
  }

  // ── Upload magic bytes ─────────────────────────────────────────────────
  await test('detectFileType recognizes audio by magic bytes', () => {
    assert.strictEqual(detectFileType(Buffer.from('ID3\x04\x00\x00\x00\x00', 'latin1'))?.ext, '.mp3')
    assert.strictEqual(detectFileType(Buffer.from([0xff, 0xfb, 0x90, 0x00]))?.ext, '.mp3')
    assert.strictEqual(detectFileType(Buffer.from('fLaC\x00\x00\x00\x22', 'latin1'))?.ext, '.flac')
    assert.strictEqual(detectFileType(Buffer.from('OggS\x00\x02', 'latin1'))?.ext, '.ogg')
    assert.strictEqual(detectFileType(Buffer.from('RIFF\x24\x00\x00\x00WAVEfmt ', 'latin1'))?.ext, '.wav')
  })

  await test('detectFileType rejects HTML/SVG/scripts', () => {
    assert.strictEqual(detectFileType(Buffer.from('<!DOCTYPE html><script>')), null)
    assert.strictEqual(detectFileType(Buffer.from('<svg xmlns="http://www')), null)
    assert.strictEqual(detectFileType(Buffer.from('#!/bin/sh\nrm -rf /')), null)
  })

  await test('isPublicUploadPath serves only media in public subfolders', () => {
    for (const ok of ['/tracks/a.mp3', '/ads/spot.WAV', '/logos/logo.png', '/ai_voices/v.mp3', '/demo/x.ogg']) {
      assert.ok(isPublicUploadPath(ok), `should allow ${ok}`)
    }
    for (const bad of [
      '/webhooks_config.json',
      '/push_subscriptions.json',
      '/emails/report.html',
      '/liquidsoap/radio.liq',
      '/whatsapp_sent/msg.json',
      '/tracks/evil.html',
      '/logos/x.svg',
      '/tracks/.secret-abc.part',
      '/tracks/../webhooks_config.json',
      '/tracks/%2e%2e/webhooks_config.json',
      '/tracks/%E0%A4%A',
    ]) {
      assert.ok(!isPublicUploadPath(bad), `should block ${bad}`)
    }
  })

  // ── Liquidsoap escaping ────────────────────────────────────────────────
  await test('liqString neutralizes quotes, newlines and #{} interpolation', () => {
    const evil = 'x")\nsystem("rm -rf /")\n#{process.run("id")}'
    const out = liqString(evil)
    assert.ok(!out.includes('\n'), 'no newline')
    assert.ok(!out.includes('#{'), 'no interpolation')
    // every double quote must be escaped
    assert.ok(!/(^|[^\\])"/.test(out), `unescaped quote in: ${out}`)
  })

  // ── Gateway role enforcement ───────────────────────────────────────────
  await test('Gateway: LISTENER cannot send cmd.*; AGENT cannot send cmd.*; STUDIO can', () => {
    const gw = RealtimeGateway.getInstance()
    const received: Record<string, any[]> = { agent: [], studio: [], listener: [] }
    const fakeWs = (bucket: any[]) =>
      ({ OPEN: 1, readyState: 1, send: (m: string) => bucket.push(JSON.parse(m)), on() {}, ping() {}, close() {}, terminate() {} }) as any

    const room = `room_${Date.now()}`
    const agent = gw.registerClient('t_agent', room, 'AGENT', fakeWs(received.agent))
    const studio = gw.registerClient('t_studio', room, 'STUDIO', fakeWs(received.studio))
    const listener = gw.registerClient('t_listener', room, 'LISTENER', fakeWs(received.listener))
    for (const k of Object.keys(received)) received[k].length = 0 // drop connect ACKs

    gw.handleMessage(listener, JSON.stringify({ type: 'cmd.playback.stop' }))
    assert.strictEqual(received.agent.length, 0, 'listener command must not reach agent')

    gw.handleMessage(agent, JSON.stringify({ type: 'cmd.playback.stop' }))
    assert.ok(!received.studio.some((m) => m.type === 'cmd.playback.stop'), 'agent must not issue commands')

    gw.handleMessage(studio, JSON.stringify({ type: 'cmd.playback.play', stationId: 'OTHER' }))
    const cmd = received.agent.find((m) => m.type === 'cmd.playback.play')
    assert.ok(cmd, 'studio command reaches agent')
    assert.strictEqual(cmd.stationId, room, 'stationId is forced to the connection station')

    gw.handleMessage(studio, JSON.stringify({ type: 'evt.player.state', state: 'PLAYING' }))
    assert.ok(!received.listener.some((m) => m.type === 'evt.player.state'), 'studio cannot forge agent events')

    for (const id of ['t_agent', 't_studio', 't_listener']) gw.removeClient(id)
  })

  // ── IDOR + as-run auth (HTTP) ──────────────────────────────────────────
  const app = Fastify({ logger: false })
  await app.register(jwt, { secret: 'x'.repeat(64) })
  await app.register(playlistRoutes, { prefix: '/playlists' })
  await app.register(asRunRoutes, { prefix: '/as-run' })
  await app.register(automationRoutes, { prefix: '/automation' })
  await app.ready()

  const stamp = Date.now()
  const radioA = await prisma.radio.create({ data: { name: 'Tenant A', slug: `tenant-a-${stamp}` } })
  const radioB = await prisma.radio.create({ data: { name: 'Tenant B', slug: `tenant-b-${stamp}` } })
  const userB = await prisma.user.create({
    data: { name: 'B', email: `b-${stamp}@test.local`, password: 'x', role: 'OPERATOR' },
  })
  await prisma.radioMember.create({ data: { userId: userB.id, radioId: radioB.id, role: 'OWNER' } })
  const playlistA = await prisma.playlist.create({ data: { radioId: radioA.id, name: 'A only' } })
  const tokenB = signAccessToken(app as any, { userId: userB.id, radioId: radioB.id })
  const userViewerA = await prisma.user.create({
    data: { name: 'VA', email: `va-${stamp}@test.local`, password: 'x', role: 'OPERATOR' },
  })
  await prisma.radioMember.create({ data: { userId: userViewerA.id, radioId: radioA.id, role: 'VIEWER' } })
  const tokenViewerA = signAccessToken(app as any, { userId: userViewerA.id, radioId: radioA.id })
  const advertiserA = await prisma.advertiser.create({
    data: { radioId: radioA.id, name: 'Segredo A', cnpj: '00.000.000/0001-00' },
  })

  try {
    await test('IDOR: user of station B cannot read/alter/delete playlist of station A', async () => {
      const auth = { authorization: `Bearer ${tokenB}` }
      const get = await app.inject({ method: 'GET', url: `/playlists/${playlistA.id}`, headers: auth })
      assert.strictEqual(get.statusCode, 404)
      const put = await app.inject({
        method: 'PUT',
        url: `/playlists/${playlistA.id}/rules`,
        headers: auth,
        payload: { rules: '{}' },
      })
      assert.strictEqual(put.statusCode, 404)
      const del = await app.inject({ method: 'DELETE', url: `/playlists/${playlistA.id}`, headers: auth })
      assert.strictEqual(del.statusCode, 404)
      assert.ok(await prisma.playlist.findUnique({ where: { id: playlistA.id } }), 'playlist A still exists')
    })

    await test('automation: VIEWER cannot start/stop/reload; non-member cannot read status', async () => {
      const auth = { authorization: `Bearer ${tokenViewerA}` }
      for (const action of ['start', 'stop', 'reload']) {
        const res = await app.inject({ method: 'POST', url: `/automation/${action}`, headers: auth })
        assert.strictEqual(res.statusCode, 403, `${action} must be forbidden for VIEWER`)
      }
      // A token claiming station A from a user who is not a member of A
      const forged = signAccessToken(app as any, { userId: userB.id, radioId: radioA.id })
      const status = await app.inject({
        method: 'GET',
        url: '/automation/status',
        headers: { authorization: `Bearer ${forged}` },
      })
      assert.strictEqual(status.statusCode, 403)
    })

    await test('as-run: advertiser of another station is not exposed in report/certificate', async () => {
      const auth = { authorization: `Bearer ${tokenB}` }
      const report = await app.inject({
        method: 'GET',
        url: `/as-run/radio/${radioB.id}/report/advertiser/${advertiserA.id}`,
        headers: auth,
      })
      assert.strictEqual(report.statusCode, 404)
      assert.ok(!report.body.includes('Segredo A'), 'advertiser name must not leak')
      const cert = await app.inject({
        method: 'GET',
        url: `/as-run/radio/${radioB.id}/certificate/${advertiserA.id}`,
        headers: auth,
      })
      assert.strictEqual(cert.statusCode, 404)
      assert.ok(!cert.body.includes('Segredo A'), 'advertiser name must not leak')
    })

    await test('as-run: ingest rejects references that belong to another station', async () => {
      const res = await app.inject({
        method: 'POST',
        url: '/as-run',
        headers: { authorization: `Bearer ${tokenB}` },
        payload: {
          stationId: radioB.id,
          title: 'Cross-tenant spot',
          startedAt: new Date().toISOString(),
          endedAt: new Date().toISOString(),
          durationSec: 30,
          playedSec: 30,
          category: 'AD_SPOT',
          advertiserId: advertiserA.id,
        },
      })
      assert.strictEqual(res.statusCode, 400)
      assert.strictEqual(await prisma.asRunLog.count({ where: { advertiserId: advertiserA.id } }), 0)
    })

    await test('as-run: anonymous ingest is rejected; member of another station is rejected', async () => {
      const payload = {
        stationId: radioA.id,
        title: 'Forged spot',
        startedAt: new Date().toISOString(),
        endedAt: new Date().toISOString(),
        durationSec: 30,
        playedSec: 30,
        category: 'AD_SPOT',
      }
      const anon = await app.inject({ method: 'POST', url: '/as-run', payload })
      assert.strictEqual(anon.statusCode, 401)
      const cross = await app.inject({
        method: 'POST',
        url: '/as-run',
        headers: { authorization: `Bearer ${tokenB}` },
        payload,
      })
      assert.strictEqual(cross.statusCode, 401)
      assert.strictEqual(await prisma.asRunLog.count({ where: { radioId: radioA.id } }), 0)
    })
  } finally {
    await prisma.radio.deleteMany({ where: { id: { in: [radioA.id, radioB.id] } } })
    await prisma.user.deleteMany({ where: { id: { in: [userB.id, userViewerA.id] } } })
    await app.close()
    RealtimeGateway.getInstance().shutdown()
  }

  console.log(`\n🏁 Hardening Summary: ${passed} passed, ${failed} failed.\n`)
  if (failed > 0) process.exit(1)
  await prisma.$disconnect()
}

run().catch((err) => {
  console.error('Fatal hardening suite failure:', err)
  process.exit(1)
})
