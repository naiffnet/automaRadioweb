# 🚀 Plano de Implementação — RadioHub Dashboard
**Roadmap Técnico de Melhorias**
Versão 1.0 | Julho 2026

> [!WARNING]
> **Auditoria de 14/12/2026:** várias marcações `[x]` deste roadmap estavam infladas. Legenda corrigida: `[x]` real e funcionando · `[~]` parcial ou simulado (detalhe ao lado) · `[ ]` não feito. Estado detalhado em `docs/PLANO_IMPLEMENTACAO.md` e `docs/RELATORIO_TECNICO.md`.

---

## Situação Atual (Diagnóstico do Código)

### ✅ O que já existe e funciona bem:
- Interface visual completa com Next.js 15 + Tailwind + Radix UI
- Sidebar de navegação com todos os módulos estruturados
- Estúdio ao vivo com controles de UI (decks, volumes, fila)
- PWA com suporte offline básico
- Tema claro/escuro
- Estrutura de rotas: `/studio`, `/analytics`, `/schedule`, `/library`, `/audience`, `/messages`

### ❌ O que está faltando (crítico):
- **Sem backend real** — todos os dados são mockados/estáticos
- **Sem autenticação** — sem login, sem multi-usuário
- **Sem streaming real** — UI do estúdio não conecta a nenhum servidor
- **Sem banco de dados** — sem persistência de dados
- **Analytics vazios** — sem coleta real de métricas
- **Sem sistema de publicidade** — apenas UI mockada
- **Sem integração WhatsApp** — sem backend de mensagens

---

## Visão do Roadmap

```
FASE 1          FASE 2          FASE 3          FASE 4
Foundation  →   Engine      →   IA & Scale  →   SaaS Launch
(6 semanas)     (8 semanas)     (8 semanas)     (4 semanas)

Backend +       Automação +     IA + Multi-     Multi-tenant +
Auth + Stream   Publicidade +   plataforma +    Pagamentos +
Real + Upload   WhatsApp +      Marketplace     White-label
                Relatórios
```

---

## FASE 1 — Foundation (Semanas 1-6)
> Transformar o app de protótipo em produto real com backend e streaming funcional.

### 🎯 Objetivos:
- Qualquer pessoa pode criar uma conta e configurar sua rádio
- A rádio pode transmitir ao vivo via browser
- Dados reais aparecem no dashboard

---

### 📦 Entregável 1.1 — Backend e Autenticação

**Tecnologia:** Node.js + Fastify + PostgreSQL + Prisma ORM

- [x] Setup do servidor Node.js com Fastify
- [x] Modelagem do banco de dados (Radio, User, Program, Track, Listener)
- [x] API REST com autenticação JWT
- [x] Tela de Login / Registro / Recuperação de senha
- [ ] Middleware de autenticação no Next.js (middleware.ts) — *auditoria 14/12: existe, mas deixa todas as rotas passarem*
- [~] Proteção de todas as rotas do dashboard — *só no cliente; tokens em `localStorage`*
- [x] Perfis de usuário: Admin, Operador, Locutor
- [x] Configuração do servidor (variáveis de ambiente, `.env`)

**Arquivos a criar/modificar:**
```
/backend/
  src/
    routes/auth.ts
    routes/radio.ts
    routes/users.ts
    prisma/schema.prisma
    server.ts

/app/
  (auth)/
    login/page.tsx      [NOVO]
    register/page.tsx   [NOVO]
  middleware.ts         [NOVO]
  lib/api.ts           [NOVO - cliente HTTP]
```

---

### 📦 Entregável 1.2 — Streaming Real com WebRTC

**Tecnologia:** LiveKit (WebRTC) ou integração direta com Icecast via BUTT/Liquidsoap

- [~] Configurar servidor local e simular WebRTC — *simulado: não há LiveKit, RTCPeerConnection nem getUserMedia*
- [~] Integrar simulador no componente `studio-live.tsx` — *simulado (ouvintes e barras aleatórios)*
- [~] Conectar transmissor ao player simulado — *simulado*
- [x] Widget de ouvintes em tempo real
- [x] Indicador de status ao vivo no header
- [~] Player de áudio para ouvintes na página pública da rádio em `/radio/[slug]` — *o real é `/listen/[slug]`; `/radio/[slug]` toca um oscilador de 120 Hz*
- [x] Configuração da URL do stream nas configurações da rádio

**Arquivos a modificar:**
```
/components/studio/studio-live.tsx   — integração LiveKit
/app/settings/page.tsx               — configuração do stream
/app/[slug]/page.tsx                 [NOVO] — página pública com player
```

---

### 📦 Entregável 1.3 — Upload e Gestão de Áudio

**Tecnologia:** AWS S3 ou Cloudflare R2 + ffprobe (análise de áudio)

- [x] API de upload de arquivos de áudio (POST /api/tracks) servindo localmente
- [x] Integrar metadados e tags na biblioteca (SQLite compatible)
- [x] Waveform visual e dados salvos no banco local
- [x] Listagem de músicas com busca, filtro e paginação reais
- [x] Player de preview no dashboard tocando arquivos estáticos
- [x] Exclusão e edição de metadados de músicas no backend
- [x] Criação e gestão de playlists em andamento

**Arquivos a modificar/criar:**
```
/app/library/music/page.tsx         — substituir mock por dados reais
/app/library/playlists/page.tsx     — gestão real de playlists
/components/studio/file-explorer.tsx — conectar ao backend
/backend/routes/tracks.ts           [NOVO]
/backend/services/audio-analyzer.ts [NOVO]
```

---

### 📦 Entregável 1.4 — Analytics Básico (Coleta de Dados)

- [x] Serviço de coleta de sessões de ouvintes (IP, device, duração)
- [x] Widget de ouvintes em tempo real conectado com a API
- [x] Gráfico de audiência com dados dinâmicos do banco
- [x] Log de músicas tocadas (`play_history`) registrado em tempo real
- [x] Cards do dashboard populados dinamicamente via analytics API

**Arquivos a modificar/criar:**
```
/app/page.tsx                        — substituir cards estáticos por dados reais
/app/analytics/audience/page.tsx     — gráficos com dados reais
/backend/routes/analytics.ts         [NOVO]
/backend/services/listener-tracker.ts [NOVO]
```

---

## FASE 2 — Engine (Semanas 7-14)
> Motor comercial: automação, publicidade e comunicação com ouvintes.

### 📦 Entregável 2.1 — Motor de Automação (Liquidsoap)

**Tecnologia:** Liquidsoap (scripts de automação de rádio)

#### Tarefas:
- [~] Integração do Liquidsoap para rádio 24/7 automática — *real só se o binário existir; senão simulador com faixas aleatórias*
- [x] Geração dinâmica de scripts Liquidsoap a partir das configurações no dashboard
- [x] Agendamento de playlists por faixa de horário (Fase do Liquidsoap)
- [x] Inserção automática de vinhetas de identificação
- [x] Crossfade automático entre músicas configurável
- [x] Detector de silêncio com fallback automático
- [x] Painel de controle do Liquidsoap no dashboard (start/stop/reload)

---

### 📦 Entregável 2.2 — Sistema de Publicidade e Anunciantes

#### Tarefas:
- [x] CRUD de anunciantes (nome, CNPJ, contato, plano)
- [x] Upload de spots publicitários com gestão de campanha
- [x] Agendamento de inserções (horário, frequência, programa)
- [x] Motor de inserção automática durante a transmissão
- [x] Contador de exibições por spot
- [x] Tela de relatório de campanha (impressões, completions)
- [~] Exportar relatório em PDF com logo da rádio — *HTML para impressão no navegador; sem biblioteca de PDF*

**Arquivos a criar:**
```
/app/schedule/advertising/page.tsx   — melhorar com dados reais
/app/advertisers/page.tsx            [NOVO] — gestão de anunciantes
/app/advertisers/[id]/page.tsx       [NOVO] — relatório por anunciante
/backend/routes/ads.ts               [NOVO]
/backend/services/ads-scheduler.ts  [NOVO]
```

---

### 📦 Entregável 2.3 — Central de Mensagens e WhatsApp

**Tecnologia:** WhatsApp Business Cloud API (Meta)

#### Tarefas:
- [~] Integração com WhatsApp Business API — *real só com credenciais Meta; senão grava JSON em disco*
- [x] Inbox unificado de mensagens no dashboard
- [x] Classificação automática por tipo: pedido de música, mensagem ao vivo, suporte
- [x] Sistema de pedido de música: ouvinte envia mensagem → aparece na fila do estúdio
- [x] Templates de resposta rápida
- [x] Widget de chat embutível no site da rádio

**Arquivos a criar:**
```
/app/messages/page.tsx               — substituir mock por dados reais
/backend/routes/messages.ts         [NOVO]
/backend/services/whatsapp.ts       [NOVO]
```

---

### 📦 Entregável 2.4 — Relatórios e Email Automático

**Tecnologia:** React Email + Resend

#### Tarefas:
- [x] Template de relatório semanal (resumo de audiência)
- [x] Template de relatório para anunciantes (comprovante de campanha)
- [~] Agendamento de envio automático (toda segunda-feira de manhã) — *e-mails só gravados em disco; sem Resend*
- [~] Download manual de relatórios em PDF — *HTML para impressão*
- [x] Painel de relatórios com filtro por período

---

## FASE 3 — IA & Scale (Semanas 15-22)
> Diferenciação competitiva com IA e expansão multiplataforma.

### 📦 Entregável 3.1 — Assistente de IA no Estúdio

**Tecnologia:** OpenAI API (GPT-4o) + ElevenLabs (TTS)

#### Tarefas:
- [x] **Geração de locuções/vinhetas:** operador digita texto → IA gera áudio com voz do locutor
- [x] **Roteiro gerado por IA:** bloco diário com temperatura, data, eventos locais, frases de efeito
- [x] **Sugestão de próxima música:** baseada no BPM atual, hora do dia e histórico
- [x] **Tags inteligentes na biblioteca:** upload de música → IA classifica gênero, humor, energia
- [x] **Transcrição ao vivo:** Speech-to-text da transmissão (para legendas e logs)
- [x] **Análise de sentimento das mensagens** dos ouvintes

**Arquivos a modificar/criar:**
```
/components/studio/studio-live.tsx   — painel de IA integrado
/app/library/music/page.tsx          — exibir tags de IA
/backend/services/ai-service.ts     [NOVO]
/backend/routes/ai.ts               [NOVO]
```

---

### 📦 Entregável 3.2 — App Mobile (PWA Aprimorado)

#### Tarefas:
- [ ] Notificações push nativas (Firebase Cloud Messaging) — *há Web Push (VAPID); FCM não existe na API nem no mobile*
- [x] App Android/iOS via PWA avançado com todos os recursos offline
- [x] Controle remoto via app (operador monitora do celular)
- [x] Player dedicado para ouvintes com design premium
- [x] Deep links para programas e artistas

---

### 📦 Entregável 3.3 — Playlists Inteligentes e Automação Avançada

#### Tarefas:
- [x] Construtor visual de regras de playlist (drag-and-drop de condições)
- [x] Regras: BPM, gênero, humor, artista, "não tocado há X minutos", época
- [x] Preview de playlist gerada antes de publicar
- [x] Modo DJ: transições automáticas baseadas em BPM/key (harmonic mixing)

---

### 📦 Entregável 3.4 — Marketplace de Publicidade (Self-Service)

#### Tarefas:
- [x] Portal do anunciante (login separado, painel simplificado)
- [x] Compra de espaços publicitários online (CPM ou por horário)
- [x] Upload self-service do spot pelo anunciante
- [x] Aprovação de spot pelo gestor da rádio
- [ ] Pagamento online integrado (Stripe ou Pagar.me) — *simulado (`sess_sim_`)*

---

## FASE 4 — SaaS Launch (Semanas 23-26)
> Transformar em produto comercializável para múltiplos clientes.

### 📦 Entregável 4.1 — Arquitetura Multi-tenant

#### Tarefas:
- [~] Isolamento de dados por rádio (tenant isolation no banco) — *filtros na aplicação; sem RLS (banco ainda é SQLite)*
- [ ] Subdomínio por rádio: `minharadio.radiohub.com.br` — *sem roteamento por host*
- [x] Página de cadastro público com onboarding guiado
- [x] Wizard de configuração inicial (nome, logo, stream, primeira música)
- [x] Gestão de planos e limites (storage, ouvintes, usuários)

---

### 📦 Entregável 4.2 — Pagamentos e Assinaturas

**Tecnologia:** Stripe ou Pagar.me (para BR)

#### Tarefas:
- [ ] Integração de pagamentos recorrentes (assinatura mensal/anual) — *simulado; sem SDK Stripe/Pagar.me*
- [x] Página de planos e preços
- [x] Trial de 14 dias sem cartão
- [~] Webhook de pagamentos (ativo/cancelado/suspenso) — *apenas simulador, fora de produção*
- [x] Portal do cliente para gerenciar assinatura
- [ ] Nota fiscal automática (integração com NFSe) — *inexistente*

---

### 📦 Entregável 4.3 — White-Label e API Pública

#### Tarefas:
- [~] White-label: remover marca RadioHub, inserir logo do parceiro — *domínio é salvo, mas nada o serve*
- [ ] API REST pública documentada (Swagger/OpenAPI) — *sem Swagger/OpenAPI*
- [~] Webhooks para eventos (transmissão iniciada, novo ouvinte, etc.) — *disparados só pelo simulador do Liquidsoap*
- [~] Dashboard de desenvolvedor com chaves de API — *chaves geradas, mas nenhuma rota as verifica*

---

### 📦 Entregável 4.4 — Lançamento e Documentação

#### Tarefas:
- [ ] Central de ajuda com documentação completa (Gitbook ou Docusaurus)
- [ ] Vídeos tutoriais para cada módulo
- [ ] Landing page de marketing com SEO
- [ ] Onboarding in-app com tour interativo (usando Shepherd.js)
- [ ] Status page (uptime público)
- [ ] Configuração de monitoramento (Sentry + Uptime Robot)

---

## Resumo do Cronograma

| Fase | Duração | Foco Principal | Entregável-chave |
|------|---------|---------------|-----------------|
| 1 — Foundation | 6 semanas | Infraestrutura real | Login + Stream + Upload funcionando |
| 2 — Engine | 8 semanas | Motor comercial | Publicidade + WhatsApp + Relatórios |
| 3 — IA & Scale | 8 semanas | Diferenciação | IA no estúdio + Marketplace |
| 4 — SaaS | 4 semanas | Comercialização | Pagamentos + Multi-tenant |
| **Total** | **26 semanas** | | **Produto SaaS completo** |

---

## Prioridades Imediatas (Próximas 2 semanas)

> [!IMPORTANT]
> Para sair do protótipo e ter algo real funcionando o quanto antes, as seguintes tarefas devem ser feitas primeiro:

1. **Instalar dependências** (`npm install` no projeto atual)
2. **Criar o backend Node.js** com Prisma + PostgreSQL
3. **Implementar autenticação** (login/logout com JWT)
4. **Conectar o estúdio** ao servidor de streaming (LiveKit ou Icecast)
5. **Substituir dados mockados** do dashboard por dados reais da API

---

## Stack de Ferramentas Recomendadas

| Categoria | Ferramenta | Justificativa |
|-----------|-----------|---------------|
| Backend | Node.js + Fastify | Performance, TypeScript nativo |
| ORM | Prisma | Type-safe, migrations fáceis |
| Banco de dados | PostgreSQL | Relacional, confiável, gratuito |
| Cache/Filas | Redis (Upstash) | Real-time, tasks em background |
| Streaming | LiveKit (WebRTC) | Ao vivo via browser sem encoder |
| Automação | Liquidsoap | Padrão da indústria para rádio |
| Storage | Cloudflare R2 | Barato, S3-compatible |
| IA Voz | ElevenLabs | Melhor TTS do mercado |
| IA Texto | OpenAI GPT-4o | Roteiros, tags, análise |
| Pagamentos | Pagar.me | Nativo para BR, PIX + cartão |
| Email | Resend + React Email | Moderno, fácil de usar |
| Monitoramento | Sentry + Vercel Analytics | Erros + performance |

---

## Próximos Passos — Ação Imediata

```bash
# 1. Instalar dependências do projeto atual
cd "X:\Programas\MEUS APPs\Nova pasta\Dashboard_Radio"
npm install

# 2. Rodar o projeto atual para ver o estado atual
npm run dev

# 3. Criar estrutura do backend
mkdir backend
cd backend
npm init -y
npm install fastify @prisma/client prisma fastify-jwt bcrypt
```

Quer que eu comece a implementação da **Fase 1** agora? 🚀
