# 🚀 RadioHub — Guia de Desenvolvimento

## Pré-requisitos

- Node.js 18+
- PostgreSQL 14+ (ou Docker)
- npm ou pnpm

---

## Configuração Inicial

### 1. Clone e instale as dependências

```bash
# Frontend
npm install --legacy-peer-deps

# Backend
cd backend
npm install
```

### 2. Configure o banco de dados

#### Opção A: PostgreSQL local
```bash
# Instale o PostgreSQL e crie o banco
psql -U postgres -c "CREATE DATABASE radiohub;"
psql -U postgres -c "CREATE USER radiohub WITH PASSWORD 'password';"
psql -U postgres -c "GRANT ALL PRIVILEGES ON DATABASE radiohub TO radiohub;"
```

#### Opção B: Docker (recomendado para desenvolvimento)
```bash
docker run --name radiohub-db \
  -e POSTGRES_DB=radiohub \
  -e POSTGRES_USER=radiohub \
  -e POSTGRES_PASSWORD=password \
  -p 5432:5432 \
  -d postgres:16
```

#### Opção C: Supabase (nuvem gratuita)
1. Acesse https://supabase.com e crie um projeto
2. Copie a Connection String do painel
3. Cole em `backend/.env`

### 3. Configure as variáveis de ambiente

```bash
# Frontend
cp .env.example .env.local

# Backend
cd backend
cp .env.example .env
# Edite backend/.env com sua DATABASE_URL
```

### 4. Configure o banco de dados

```bash
cd backend

# Gera o Prisma Client
npm run db:generate

# Cria as tabelas
npm run db:push

# Popula com dados de demonstração
npm run db:seed
```

---

## Rodando em Desenvolvimento

### Terminal 1 — Backend API

```bash
cd backend
npm run dev
# API rodando em http://localhost:3001
```

### Terminal 2 — Frontend

```bash
# Na raiz do projeto
npm run dev
# App rodando em http://localhost:3000
```

---

## Credenciais de Demo (após seed)

```
Email:  admin@radiohub.com
Senha:  radiohub123
```

---

## Estrutura do Projeto

```
Dashboard_Radio/
├── app/                    # Next.js App Router (páginas)
│   ├── login/              # Página de login
│   ├── register/           # Página de cadastro
│   ├── studio/             # Estúdio ao vivo
│   ├── analytics/          # Análises
│   ├── library/            # Biblioteca de mídia
│   ├── schedule/           # Programação
│   └── settings/           # Configurações
├── components/             # Componentes React
│   ├── studio/             # Componentes do estúdio
│   ├── dashboard/          # Header e shell
│   └── ui/                 # shadcn/ui components
├── hooks/
│   ├── use-auth.tsx        # Contexto de autenticação
│   └── use-toast.ts        # Toasts
├── lib/
│   └── api.ts              # Cliente HTTP para o backend
├── middleware.ts            # Proteção de rotas Next.js
├── backend/                # API Node.js + Fastify
│   ├── src/
│   │   ├── routes/         # Endpoints da API
│   │   │   ├── auth.ts     # Login, registro, JWT
│   │   │   ├── radio.ts    # Gestão da rádio
│   │   │   ├── tracks.ts   # Biblioteca de músicas
│   │   │   ├── analytics.ts# Métricas e audiência
│   │   │   ├── programs.ts # Programação
│   │   │   ├── ads.ts      # Publicidade
│   │   │   ├── messages.ts # Inbox de mensagens
│   │   │   └── users.ts    # Perfil de usuário
│   │   ├── middleware/
│   │   │   └── auth.ts     # Middleware JWT
│   │   └── utils/
│   │       ├── prisma.ts   # Cliente Prisma singleton
│   │       └── seed.ts     # Script de seed
│   └── prisma/
│       └── schema.prisma   # Modelo do banco de dados
└── .env.local              # Variáveis de ambiente (frontend)
```

---

## API Endpoints

### Auth
| Método | Endpoint | Descrição |
|--------|----------|-----------|
| POST | `/api/v1/auth/register` | Criar conta + rádio |
| POST | `/api/v1/auth/login` | Login |
| POST | `/api/v1/auth/refresh` | Renovar token |
| POST | `/api/v1/auth/logout` | Logout |
| GET | `/api/v1/auth/me` | Dados do usuário logado |

### Radio
| Método | Endpoint | Descrição |
|--------|----------|-----------|
| GET | `/api/v1/radios/:id` | Dados da rádio |
| PATCH | `/api/v1/radios/:id` | Atualizar configurações |
| GET | `/api/v1/radios/:id/stats` | KPIs da rádio |

### Analytics
| Método | Endpoint | Descrição |
|--------|----------|-----------|
| GET | `/api/v1/analytics/overview` | KPIs do dashboard |
| GET | `/api/v1/analytics/listeners/timeline` | Gráfico de audiência |
| GET | `/api/v1/analytics/tracks/top` | Músicas mais tocadas |
| POST | `/api/v1/analytics/listeners/session` | Registrar sessão |

### Tracks
| Método | Endpoint | Descrição |
|--------|----------|-----------|
| GET | `/api/v1/tracks` | Listar músicas |
| POST | `/api/v1/tracks/upload` | Upload de arquivo |
| PATCH | `/api/v1/tracks/:id` | Editar metadados |
| DELETE | `/api/v1/tracks/:id` | Remover música |
| POST | `/api/v1/tracks/:id/play` | Registrar reprodução |

---

## Próximos Passos (Fase 2+)

- [ ] Integração com Liquidsoap (automação 24/7)
- [ ] WhatsApp Business API
- [ ] Motor de inserção publicitária automática
- [ ] IA para geração de locuções (ElevenLabs)
- [ ] App mobile (PWA avançado)
- [ ] Marketplace de publicidade
- [ ] Sistema de pagamentos (Pagar.me)
- [ ] Multi-tenant SaaS
