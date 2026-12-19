# 🚀 Guia de Implantação e Operação em Produção — RadioHub Platform

Este documento fornece as diretrizes completas de arquitetura, segurança, orquestração e recuperação de desastres para colocar o ecossistema **RadioHub** em produção (VPS Linux, Docker Swarm ou Kubernetes).

---

## 🏛️ 1. Arquitetura do Sistema

O ecossistema é desacoplado em 3 camadas funcionais de alta resiliência:

```
                      ┌──────────────────────────────────────────┐
                      │          Caddy TLS Reverse Proxy         │
                      │        (HTTP/3, Let's Encrypt, 443)      │
                      └─────────────────────┬────────────────────┘
                                            │
               ┌────────────────────────────┴───────────────────────────┐
               ▼                                                        ▼
┌──────────────────────────────┐                         ┌──────────────────────────────┐
│       Web Studio (PWA)       │                         │       Fastify REST API       │
│      Next.js 15 (Cockpit)    │◄────── Realtime ───────►│    & WebSocket Gateway       │
│        (Port 3000)           │        (ws://.../ws)    │         (Port 3001)          │
└──────────────────────────────┘                         └──────────────┬───────────────┘
                                                                        │
        ┌───────────────────────────────────────────────────────────────┴─────────────────┐
        ▼                                                                                 ▼
┌──────────────────────────────┐                                           ┌──────────────────────────────┐
│  Playout Agent (Nuvem/Edge)  │                                           │        Banco de Dados        │
│   Python 3.13 + Liquidsoap   │                                           │   PostgreSQL 16 + Redis 7    │
│  Watchdog, TTS & Segue Engine│                                           │   (Prisma ORM + AES-256)     │
└──────────────┬───────────────┘                                           └──────────────────────────────┘
               │
               ▼ (Icecast Source Protocol)
┌──────────────────────────────┐
│    Icecast 2.4 Streaming     │
│   (320 kbps MP3 / AAC+ OGG)  │
└──────────────┬───────────────┘
               │
               ▼
┌──────────────────────────────────────────────────────────────┐
│                    Clientes Ouvintes                         │
│   • App Mobile Flutter (Android / iOS)                       │
│   • Web Listener PWA (/listen/:slug)                         │
└──────────────────────────────────────────────────────────────┘
```

---

## 📋 2. Requisitos de Infraestrutura

### Requisitos Mínimos Recomendados (VPS Cloud - ex: Hetzner, DigitalOcean, AWS Lightsail):
- **CPU:** 2 vCPUs (x86_64 ou ARM64)
- **RAM:** 4 GB RAM (8 GB recomendado com múltiplas rádios)
- **Disco:** 40 GB NVMe SSD (armazenamento de banco e áudio em cache)
- **SO:** Ubuntu 22.04 LTS / Debian 12
- **Portas abertas:** `80` (HTTP), `443` (HTTPS/QUIC), `8000` (Icecast público opcional)

---

## 🔐 3. Variáveis de Ambiente e Segredos de Produção

Crie o arquivo `.env.production` em `infra/compose/.env.production` com segredos criptograficamente seguros:

```bash
# Gere os segredos usando Node.js ou OpenSSL:
# node -e "console.log(require('crypto').randomBytes(48).toString('hex'))"
JWT_SECRET=coloque_aqui_seu_jwt_secret_forte_com_no_minimo_32_caracteres
ENCRYPTION_KEY=coloque_aqui_sua_chave_aes_256_hex_de_64_caracteres

# Domínio e URL
DOMAIN=suaradio.com.br
FRONTEND_URL=https://radio.suaradio.com.br

# Banco de Dados
POSTGRES_DB=radiohub_prod
POSTGRES_USER=radiohub_admin
POSTGRES_PASSWORD=sua_senha_postgresql_super_forte
REDIS_PASSWORD=sua_senha_redis_super_forte

# Streaming Icecast
ICECAST_SOURCE_PASSWORD=senha_fonte_icecast_forte
ICECAST_ADMIN_PASSWORD=senha_admin_icecast_forte
ICECAST_RELAY_PASSWORD=senha_relay_icecast_forte
```

---

## 🚀 4. Passo a Passo de Deploy (Docker Compose)

### 4.1 Clonar o Repositório no Servidor
```bash
git clone https://github.com/seu-usuario/RADIO_ECOSSISTEMA.git /opt/radiohub
cd /opt/radiohub
```

### 4.2 Ajustar Domínios no Caddyfile
Edite `infra/caddy/Caddyfile` e substitua `yourdomain.com` pelo seu domínio real configurado no DNS.

### 4.3 Subir os Contêineres de Produção
```bash
docker compose -f infra/compose/docker-compose.prod.yml --env-file infra/compose/.env.production up -d --build
```

### 4.4 Aplicar as Migrações do Prisma no Banco de Produção
```bash
docker compose -f infra/compose/docker-compose.prod.yml exec api npx prisma migrate deploy
```

---

## 🎙️ 5. Execução do Agente de Playout em Estúdio Físico (Edge / On-Premise)

Se sua rádio transmite a partir de uma mesa de som ou computador físico na emissora (Windows ou Linux):

### 5.1 No Windows (Serviço em Segundo Plano via NSSM):
1. Baixe o [NSSM (Non-Sucking Service Manager)](https://nssm.cc/).
2. Instale o serviço:
```powershell
nssm install RadioHubAgent "C:\Python313\python.exe" "x:\Programas\MEUS APPs\RADIO_ECOSSISTEMA\services\playout-agent\main_headless.py"
nssm set RadioHubAgent AppDirectory "x:\Programas\MEUS APPs\RADIO_ECOSSISTEMA\services\playout-agent"
nssm set RadioHubAgent AppEnvironmentExtra "RADIOHUB_API_URL=https://radio.suaradio.com.br" "RADIOHUB_STATION_ID=sua_radio_id"
nssm start RadioHubAgent
```

### 5.2 No Linux / Raspberry Pi (Systemd Unit):
Crie `/etc/systemd/system/radiohub-agent.service`:
```ini
[Unit]
Description=RadioHub Edge Playout Engine
After=network.target sound.target

[Service]
Type=simple
User=radio
WorkingDirectory=/opt/radiohub/services/playout-agent
ExecStart=/usr/bin/python3 main_headless.py
Restart=always
RestartSec=5
Environment=RADIOHUB_API_URL=https://radio.suaradio.com.br
Environment=RADIOHUB_STATION_ID=sua_radio_id

[Install]
WantedBy=multi-user.target
```
Ative o serviço:
```bash
sudo systemctl daemon-reload
sudo systemctl enable --now radiohub-agent
```

---

## 📊 6. Observabilidade e Monitoramento

### 6.1 Endpoints de Saúde
- **Saúde Global:** `GET https://radio.suaradio.com.br/health` (Retorna latência de banco de dados, clientes WebSocket conectados por função e consumo de memória)
- **Liveness Probe (Kubernetes/Docker):** `GET https://radio.suaradio.com.br/health/liveness`
- **Readiness Probe:** `GET https://radio.suaradio.com.br/health/readiness`
- **Métricas Prometheus:** `GET https://radio.suaradio.com.br/metrics`

### 6.2 Métricas Chave do Prometheus:
- `radiohub_database_status`: 1 se o banco de dados responder, 0 se houver falha.
- `radiohub_websocket_clients_total{role="OPERATOR|STUDIO|AGENT|LISTENER"}`: ouvintes e operadores conectados em tempo real.
- `radiohub_uptime_seconds`: tempo de atividade contínuo do serviço.
- `radiohub_asrun_logs_total`: total acumulado de inserções comerciais e faixas registradas no livro razão.

---

## 🛡️ 7. Política de Backup e Recuperação de Desastres

### 7.1 Backup Diário do PostgreSQL
Agende um cronjob diário no servidor:
```bash
0 3 * * * docker compose -f /opt/radiohub/infra/compose/docker-compose.prod.yml exec -T postgres pg_dump -U radiohub_admin radiohub_prod | gzip > /opt/backups/radiohub_$(date +\%F).sql.gz
```

### 7.2 Retenção e Rotação
- Mantenha 7 backups diários, 4 semanais e 12 mensais.
- Sincronize `/opt/backups` com um bucket seguro S3 ou Wasabi via Rclone.

### 7.3 Failover de Silêncio (Dead Air Watchdog)
Caso ocorra pane na conexão do estúdio principal:
1. O `DeadAirWatchdog` no agente detecta silêncio contínuo após 5 segundos.
2. Dispara automaticamente failover de emergência para a trilha offline local (`media_cache.db`).
3. Dispara o evento `evt.agent.error` via WebSocket e webhook para a API, alertando os operadores no Web Studio Cockpit.
