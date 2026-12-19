/**
 * Advertiser Proof-of-Play Certificate Builder (P4-3 / E4)
 *
 * Builds an auditable JSON payload and a printable HTML/PDF-ready certificate
 * with a deterministic SHA-256 verification hash over the As-Run entries.
 */

import crypto from 'crypto'

export interface CertificateEntry {
  id: string
  title: string
  startedAt: string
  endedAt: string
  durationSec: number
  playedSec: number
  isReconciled: boolean
  source: string
}

export interface ProofOfPlayCertificate {
  certificateId: string
  issuedAt: string
  radioName: string
  advertiser: {
    id: string
    name: string
    cnpj?: string | null
  }
  period: {
    from: string
    to: string
  }
  summary: {
    totalAired: number
    reconciledAired: number
    unreconciledCount: number
    totalSecondsAired: number
    complianceRatePercent: number
  }
  verificationSha256: string
  entries: CertificateEntry[]
}

function escapeHtml(s: string): string {
  return s
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;')
}

export function buildProofOfPlayCertificate(params: {
  radioName: string
  advertiser: { id: string; name: string; cnpj?: string | null }
  from: string
  to: string
  entries: CertificateEntry[]
  issuedAt?: string
}): ProofOfPlayCertificate {
  const issuedAt = params.issuedAt ?? new Date().toISOString()
  const totalAired = params.entries.length
  const reconciledAired = params.entries.filter((e) => e.isReconciled).length
  const totalSecondsAired = params.entries.reduce((sum, e) => sum + e.playedSec, 0)
  const complianceRatePercent =
    totalAired > 0 ? parseFloat(((reconciledAired / totalAired) * 100).toFixed(2)) : 100

  const canonical = JSON.stringify({
    radioName: params.radioName,
    advertiserId: params.advertiser.id,
    from: params.from,
    to: params.to,
    entries: params.entries.map((e) => [e.id, e.startedAt, e.playedSec, e.isReconciled]),
  })
  const verificationSha256 = crypto.createHash('sha256').update(canonical).digest('hex')

  return {
    certificateId: `CERT-${verificationSha256.slice(0, 12).toUpperCase()}`,
    issuedAt,
    radioName: params.radioName,
    advertiser: params.advertiser,
    period: { from: params.from, to: params.to },
    summary: {
      totalAired,
      reconciledAired,
      unreconciledCount: totalAired - reconciledAired,
      totalSecondsAired,
      complianceRatePercent,
    },
    verificationSha256,
    entries: params.entries,
  }
}

export function renderCertificateHtml(cert: ProofOfPlayCertificate): string {
  const rows = cert.entries
    .map(
      (e) =>
        `<tr><td>${escapeHtml(e.startedAt)}</td><td>${escapeHtml(e.title)}</td>` +
        `<td>${e.playedSec}s / ${e.durationSec}s</td><td>${e.isReconciled ? 'OK' : 'INCOMPLETO'}</td></tr>`
    )
    .join('\n')

  return `<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8" />
<title>Certificado de Veiculação — ${escapeHtml(cert.advertiser.name)}</title>
<style>
  body { font-family: Arial, sans-serif; margin: 32px; color: #111; }
  h1 { margin-bottom: 4px; }
  .meta { color: #444; margin-bottom: 20px; }
  table { width: 100%; border-collapse: collapse; margin-top: 16px; }
  th, td { border: 1px solid #ccc; padding: 6px 8px; text-align: left; font-size: 13px; }
  th { background: #f3f4f6; }
  .hash { font-family: monospace; font-size: 12px; color: #555; margin-top: 24px; }
</style>
</head>
<body>
  <h1>Certificado de Veiculação Comercial</h1>
  <div class="meta">
    <strong>Emissora:</strong> ${escapeHtml(cert.radioName)}<br/>
    <strong>Anunciante:</strong> ${escapeHtml(cert.advertiser.name)}${cert.advertiser.cnpj ? ` (CNPJ: ${escapeHtml(cert.advertiser.cnpj)})` : ''}<br/>
    <strong>Período:</strong> ${escapeHtml(cert.period.from)} a ${escapeHtml(cert.period.to)}<br/>
    <strong>Certificado:</strong> ${escapeHtml(cert.certificateId)} · <strong>Emitido em:</strong> ${escapeHtml(cert.issuedAt)}
  </div>
  <p>
    <strong>Total veiculado:</strong> ${cert.summary.totalAired} inserções ·
    <strong>Reconciliadas:</strong> ${cert.summary.reconciledAired} (${cert.summary.complianceRatePercent}%) ·
    <strong>Tempo total no ar:</strong> ${cert.summary.totalSecondsAired}s
  </p>
  <table>
    <thead><tr><th>Início (UTC)</th><th>Spot</th><th>Duração</th><th>Status</th></tr></thead>
    <tbody>${rows}</tbody>
  </table>
  <div class="hash">SHA-256 de verificação: ${cert.verificationSha256}</div>
</body>
</html>`
}
