import { runtimePath } from '../config/security'
import fs from 'fs'
import path from 'path'

const EMAILS_DIR = runtimePath('emails')

if (!fs.existsSync(EMAILS_DIR)) {
  fs.mkdirSync(EMAILS_DIR, { recursive: true })
}

export const EmailService = {
  /**
   * Generates and sends/logs the weekly audience summary email
   */
  sendWeeklyAudienceReport: async (email: string, stats: {
    stationName: string
    listenersToday: number
    peakToday: number
    tracksPlayedToday: number
    totalTracks: number
    activeAdSpots: number
  }) => {
    const html = `
      <!DOCTYPE html>
      <html>
      <head>
        <meta charset="utf-8">
        <style>
          body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background-color: #f4f5f7;
            margin: 0;
            padding: 0;
            color: #333333;
          }
          .container {
            max-width: 600px;
            margin: 20px auto;
            background: #ffffff;
            border-radius: 8px;
            overflow: hidden;
            box-shadow: 0 4px 10px rgba(0,0,0,0.05);
          }
          .header {
            background: linear-gradient(135deg, #7c3aed, #a855f7);
            color: #ffffff;
            padding: 30px 20px;
            text-align: center;
          }
          .header h1 {
            margin: 0;
            font-size: 24px;
            font-weight: 700;
          }
          .header p {
            margin: 5px 0 0 0;
            opacity: 0.9;
            font-size: 14px;
          }
          .content {
            padding: 30px 20px;
          }
          .stats-grid {
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 15px;
            margin-bottom: 25px;
          }
          .stat-card {
            background: #f8fafc;
            border: 1px solid #e2e8f0;
            border-radius: 6px;
            padding: 15px;
            text-align: center;
          }
          .stat-value {
            font-size: 22px;
            font-weight: 700;
            color: #7c3aed;
            margin-bottom: 2px;
          }
          .stat-label {
            font-size: 11px;
            color: #64748b;
            text-transform: uppercase;
            letter-spacing: 0.5px;
          }
          .footer {
            background: #f1f5f9;
            padding: 20px;
            text-align: center;
            font-size: 12px;
            color: #94a3b8;
            border-top: 1px solid #e2e8f0;
          }
        </style>
      </head>
      <body>
        <div class="container">
          <div class="header">
            <h1>Relatório Semanal de Audiência</h1>
            <p>${stats.stationName} — RadioHub Dashboard</p>
          </div>
          <div class="content">
            <p>Olá, Operador!</p>
            <p>Aqui está o resumo operacional e de audiência da sua rádio referente à última semana:</p>
            
            <div class="stats-grid">
              <div class="stat-card">
                <div class="stat-value">${stats.listenersToday}</div>
                <div class="stat-label">Total de Ouvintes</div>
              </div>
              <div class="stat-card">
                <div class="stat-value">${stats.peakToday}</div>
                <div class="stat-label">Pico de Audiência</div>
              </div>
              <div class="stat-card">
                <div class="stat-value">${stats.tracksPlayedToday}</div>
                <div class="stat-label">Faixas Tocadas</div>
              </div>
              <div class="stat-card">
                <div class="stat-value">${stats.activeAdSpots}</div>
                <div class="stat-label">Spots de Publicidade</div>
              </div>
            </div>

            <p style="font-size: 14px; line-height: 1.6; color: #475569;">
              O desempenho geral da sua rádio está estável. Acesse o dashboard administrativo para visualizar gráficos detalhados de geolocalização e engajamento.
            </p>
          </div>
          <div class="footer">
            Este relatório foi enviado de forma automática por RadioHub.
          </div>
        </div>
      </body>
      </html>
    `
    const filename = `audience_report_${Date.now()}.html`
    const filepath = path.join(EMAILS_DIR, filename)
    fs.writeFileSync(filepath, html, 'utf-8')
    console.log(`✉️ Weekly Audience Email Report written to ${filepath} for ${email}`)

    return { filename, filepath }
  },

  /**
   * Generates and sends/logs campaign reports to advertisers
   */
  sendAdvertiserReport: async (email: string, stats: {
    advertiserName: string
    campaignName: string
    durationSec: number
    totalPlays: number
    completionRate: string
    estimatedReach: number
  }) => {
    const html = `
      <!DOCTYPE html>
      <html>
      <head>
        <meta charset="utf-8">
        <style>
          body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background-color: #f4f5f7;
            margin: 0;
            padding: 0;
            color: #333333;
          }
          .container {
            max-width: 600px;
            margin: 20px auto;
            background: #ffffff;
            border-radius: 8px;
            overflow: hidden;
            box-shadow: 0 4px 10px rgba(0,0,0,0.05);
          }
          .header {
            background: linear-gradient(135deg, #059669, #10b981);
            color: #ffffff;
            padding: 30px 20px;
            text-align: center;
          }
          .header h1 {
            margin: 0;
            font-size: 24px;
            font-weight: 700;
          }
          .header p {
            margin: 5px 0 0 0;
            opacity: 0.9;
            font-size: 14px;
          }
          .content {
            padding: 30px 20px;
          }
          .stats-box {
            border: 1px solid #e2e8f0;
            border-radius: 8px;
            padding: 20px;
            background: #f8fafc;
            margin: 20px 0;
          }
          .stats-row {
            display: flex;
            justify-content: space-between;
            margin-bottom: 12px;
            padding-bottom: 12px;
            border-b: 1px solid #e2e8f0;
          }
          .stats-row:last-child {
            margin-bottom: 0;
            padding-bottom: 0;
            border-bottom: none;
          }
          .stat-name {
            font-size: 13px;
            color: #64748b;
            font-weight: 500;
          }
          .stat-val {
            font-size: 14px;
            font-weight: 700;
            color: #0f172a;
          }
          .footer {
            background: #f1f5f9;
            padding: 20px;
            text-align: center;
            font-size: 12px;
            color: #94a3b8;
            border-top: 1px solid #e2e8f0;
          }
        </style>
      </head>
      <body>
        <div class="container">
          <div class="header">
            <h1>Relatório de Veiculação de Campanha</h1>
            <p>Comprovante de Inserção Publicitária</p>
          </div>
          <div class="content">
            <p>Prezado parceiro, <strong>${stats.advertiserName}</strong>,</p>
            <p>Segue o demonstrativo de veiculação e exibições do seu spot publicitário em nossa rádio:</p>
            
            <div class="stats-box">
              <div class="stats-row" style="display: flex; justify-content: space-between;">
                <span class="stat-name">Campanha:</span>
                <span class="stat-val">${stats.campaignName}</span>
              </div>
              <div class="stats-row" style="display: flex; justify-content: space-between;">
                <span class="stat-name">Duração do Spot:</span>
                <span class="stat-val">${stats.durationSec}s</span>
              </div>
              <div class="stats-row" style="display: flex; justify-content: space-between;">
                <span class="stat-name">Total de Inserções:</span>
                <span class="stat-val" style="color: #059669;">${stats.totalPlays} plays</span>
              </div>
              <div class="stats-row" style="display: flex; justify-content: space-between;">
                <span class="stat-name">Taxa de Completion (100% tocado):</span>
                <span class="stat-val">${stats.completionRate}</span>
              </div>
              <div class="stats-row" style="display: flex; justify-content: space-between;">
                <span class="stat-name">Alcance Estimado:</span>
                <span class="stat-val">${stats.estimatedReach.toLocaleString()} ouvintes únicos</span>
              </div>
            </div>

            <p style="font-size: 14px; line-height: 1.6; color: #475569;">
              Agradecemos a confiança e a parceria comercial. Qualquer dúvida, entre em contato com nossa equipe comercial.
            </p>
          </div>
          <div class="footer">
            Este relatório foi gerado automaticamente por RadioHub.
          </div>
        </div>
      </body>
      </html>
    `
    const filename = `advertiser_report_${Date.now()}.html`
    const filepath = path.join(EMAILS_DIR, filename)
    fs.writeFileSync(filepath, html, 'utf-8')
    console.log(`✉️ Advertiser Campaign Report Email written to ${filepath} for ${email}`)

    return { filename, filepath }
  },
}
