import assert from 'node:assert/strict'
import { buildProofOfPlayCertificate, renderCertificateHtml } from '../services/certificate'

function run() {
  console.log('\n🧾 Starting Advertiser Certificate Spec Suite (P4-3)...\n')

  const cert = buildProofOfPlayCertificate({
    radioName: 'Rádio Cidade FM',
    advertiser: { id: 'adv-1', name: 'Padaria Central', cnpj: '12.345.678/0001-99' },
    from: '2026-12-01T00:00:00Z',
    to: '2026-12-31T23:59:59Z',
    entries: [
      {
        id: 'e1',
        title: 'Spot Natal 30s',
        startedAt: '2026-12-10T10:00:00Z',
        endedAt: '2026-12-10T10:00:30Z',
        durationSec: 30,
        playedSec: 30,
        isReconciled: true,
        source: 'COMMERCIAL_BREAK',
      },
      {
        id: 'e2',
        title: 'Spot Natal 30s',
        startedAt: '2026-12-10T15:00:00Z',
        endedAt: '2026-12-10T15:00:29Z',
        durationSec: 30,
        playedSec: 29,
        isReconciled: true,
        source: 'COMMERCIAL_BREAK',
      },
    ],
  })

  assert.equal(cert.summary.totalAired, 2)
  assert.equal(cert.summary.reconciledAired, 2)
  assert.equal(cert.summary.complianceRatePercent, 100)
  assert.equal(cert.verificationSha256.length, 64)
  assert.ok(cert.certificateId.startsWith('CERT-'))

  const html = renderCertificateHtml(cert)
  assert.ok(html.includes('Padaria Central'))
  assert.ok(html.includes(cert.verificationSha256))

  console.log(' ✅ PASS: Proof-of-play certificate JSON + HTML + SHA-256 verified')
  console.log('\n🏁 Certificate Summary: 1 passed, 0 failed.\n')
}

run()
