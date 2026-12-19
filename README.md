# 🎙️ RadioHub — Unified Broadcast & Streaming Platform

Plataforma de radiodifusão modular, resiliente e escalável unificando automação de estúdio, plano de controle em nuvem, playout autônomo com IA e aplicativos de ouvintes.

---

## 🏗️ Arquitetura Modular por Responsabilidade

O ecossistema adota o padrão **decoupled control plane & audio plane** com separação modular estrita:

```
RADIO_ECOSSISTEMA/
├── apps/
│   ├── web/                  # [Frontend] Next.js 15, React 19, Tailwind, Web Studio Cockpit, VU Meters, Cartridge Pad
│   ├── api/                  # [Control Plane] Fastify 4 REST API, WebSocket Gateway, Prisma ORM, Audio Markers, EBU R128
│   ├── mobile/               # [Ouvintes] Flutter 3.24 multi-plataforma (Android, iOS, Web) com background audio e stream
│   └── desktop/              # [Desktop Studio] Eldoradio C# WinForms — automação legado para referência e operação desktop
├── services/
│   └── playout-agent/        # [Playout & Áudio] Python 3.13, Liquidsoap, Dead Air Watchdog, Segue/Markers, AI Content Worker
├── packages/
│   └── contracts/            # [Contratos Unificados] Schemas de eventos, comandos e telemetria (TypeScript & Python)
├── infra/
│   ├── compose/              # [Infraestrutura Local] Docker Compose: Postgres 16, Redis 7, NATS, MinIO S3, Icecast 2.4, Mailpit
│   ├── caddy/                # [Edge Proxy] Proxy reverso e terminação TLS
│   └── scripts/              # [Scripts de Ciclo de Vida] dev-up.ps1 e dev-down.ps1
└── archive/                  # [Arquivo Histórico] Implementações e protótipos legados descontinuados
```

---

## 🚀 Comandos Rápidos

### 1. Infraestrutura Local (Docker)
```powershell
# Subir Postgres, Redis, NATS, MinIO, Icecast, Mailpit
.\infra\scripts\dev-up.ps1

# Derrubar serviços
.\infra\scripts\dev-down.ps1
```

### 2. Painel de Controle e Web Studio
```powershell
# Iniciar API Backend (Porta 3001)
npm run dev:api

# Iniciar Web Studio Frontend (Porta 3000)
npm run dev:web
```

### 3. Agente de Playout e Worker de IA
```powershell
# Executar testes unitários do agente de áudio
npm run test:playout
# ou diretamente (use o Python 3.13 do venv, não o do sistema):
cd services/playout-agent
.\.venv\Scripts\python.exe -m pytest tests/unit -q -p no:cacheprovider
```

### 4. Compilação e Validação de Tipos
```powershell
# Typecheck completo de TypeScript (0 erros)
npm run typecheck

# Build de contratos e serviços
npm run build
```

---

## 📡 Portas Padrão em Desenvolvimento

| Serviço | Porta | Descrição |
|---|---|---|
| **Web Studio** | `3000` | Interface Next.js 15 e Cockpit de Operação |
| **API Control Plane** | `3001` | Fastify REST API e WebSocket Gateway (`/api/v1/realtime/ws`) |
| **Icecast Stream** | `8000` | Servidor de streaming de áudio |
| **MinIO S3** | `9000` / `9001` | Armazenamento de mídia e console de administração |
| **PostgreSQL** | `5432` | Previsto para a Fase 1 (RLS). Hoje a API ainda usa SQLite (`apps/api/prisma/dev.db`) |
| **Redis** | `6379` | Cache e sessões de ouvinte |
| **NATS JetStream**| `4222` / `8222`| Mensageria assíncrona e monitoramento |
| **Mailpit** | `8025` / `1025`| Servidor SMTP fake e painel de inspeção de emails |
