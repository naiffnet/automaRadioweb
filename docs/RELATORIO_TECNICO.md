# Relatório Técnico — RadioHub (RADIO_ECOSSISTEMA)

> Revisão de engenharia sênior · 13/12/2026
> Escopo: `apps/api`, `apps/web`, `apps/mobile`, `apps/desktop`, `services/playout-agent`, `packages/contracts`, `infra/`, organização do repositório.
> Método: leitura do código, typecheck/test da API e do web, verificação manual de cada achado crítico (arquivo:linha).

---

## Veredito

O projeto tem **muito domínio de rádio já escrito** — mais do que a maioria dos produtos nesse estágio — mas está em um ponto perigoso: **a documentação descreve um sistema que o código ainda não é**. O monorepo foi montado como estrutura de pastas, porém cada pasta ainda carrega o projeto antigo quase intacto. A "unificação" (NATS, Postgres+RLS, agente headless com Liquidsoap, contratos compartilhados) está no papel.

Se eu assumisse este projeto amanhã, a primeira semana seria de **contenção** (git, segurança, deploy que sobe), não de features. Nada aqui é irrecuperável; a base é boa. O risco real é continuar empilhando funcionalidades sobre fundações que não fecham.

| Dimensão | Nota | Comentário curto |
|---|---|---|
| Domínio / funcionalidades | **8/10** | Playout, IA/TTS, anúncios, as-run, cartucheira, markers — o conhecimento está lá |
| Arquitetura (alvo) | **8/10** | O plano de unificação é correto e bem fundamentado |
| Arquitetura (real) | **3/10** | Três motores de playout, nenhum barramento, contratos não usados |
| Segurança | **3/10** | Endpoints de controle sem autenticação, IDOR entre rádios |
| Qualidade / testes | **4/10** | Typecheck limpo, mas testes com falso positivo e muito mock |
| Operação / deploy | **2/10** | Compose de produção não builda; sem CI; sem backup |
| Documentação | **6/10** | Abundante, mas otimista — roadmap marca `[x]` em itens simulados |

---

## 1. Pontos fortes

1. **Conhecimento de domínio de broadcast.** As-run log imutável, dead-air detector, segue/markers, cartucheira, inserção de spots, relógios — isso é o que separa um player de um sistema de rádio, e já existe em código (Python e C#).
2. **Motor de IA/conteúdo maduro no playout.** Notícias com scrapers, clima, TTS multi-provider (Piper, Kokoro, Edge, ElevenLabs) com fallback. É o diferencial competitivo do produto.
3. **API com boas decisões recentes.**
   - JWT com `typ: access`, segredo com *fail-fast* em produção (`apps/api/src/config/security.ts`).
   - Refresh token opaco, guardado como hash SHA-256 e rotacionado (`apps/api/src/services/tokens.ts`).
   - `streamPassword` cifrado com AES-GCM e omitido das respostas (`apps/api/src/routes/radio.ts`).
   - Validação com `zod` nas rotas; error handler que oculta 5xx em produção.
   - `tsc --noEmit` passa sem erros em `apps/api` e `apps/web`.
4. **Arquitetura-alvo correta.** Separar plano de controle (TS, stateless) de plano de áudio (Python, por estação, só conexões de saída) é exatamente o padrão certo para rádio que "nunca para". O `plano_unificacao_radiohub.md` é um bom documento de arquitetura.
5. **Infra de desenvolvimento pensada.** `docker-compose.dev.yml` já traz Postgres 16, Redis, NATS, MinIO, Icecast e Mailpit; scripts `dev-up/dev-down`.
6. **Contratos iniciados em duas linguagens** (`packages/contracts/src/*.ts` e `python/models.py`) — a semente do contrato único existe.
7. **Web Studio com UI rica.** Next 15 + React 19 + shadcn; cockpit, VU, cartucheira, file explorer. A camada visual está à frente do backend.
8. **Suíte de testes unitários do agente (118 testes)** com `conftest` que permite rodar sem Qt/VLC — útil para CI.

---

## 2. Pontos fracos URGENTES (resolver antes de qualquer feature)

> Critério: risco de perda de dados, controle não autorizado da rádio, ou impossibilidade de colocar no ar.

### U1 — Não existe backup do código
- O repositório raiz tem branch `master` **sem nenhum commit**; tudo está untracked e sem remote.
- Há **seis `.git` aninhados** (`apps/api`, `apps/web`, `apps/mobile`, `services/playout-agent`, e dois em `archive/`). Um `git add .` na raiz transformaria tudo em submódulos quebrados.
- Só `apps/web` tem remote. O playout-agent (o ativo mais valioso) **não tem cópia fora desta máquina** e tem 244 arquivos alterados sem commit.

### U2 — Qualquer pessoa pode controlar a rádio
- **WebSocket da API** (`apps/api/src/routes/realtime.ts:19-41`): token opcional; `radioId` e `role` vêm da query string. Um cliente anônimo entra como `AGENT` em qualquer estação e envia `cmd.*`, que o gateway repassa.
- **Socket.IO do playout** (`services/playout-agent/src/network/SocketServer.py:96-104`): CORS `*`, bind `0.0.0.0`, token opcional, e o comando `command` resolve **qualquer atributo do backend via `getattr`** (inclui métodos privados e `sync_service.apply_snapshot`). É execução remota de métodos arbitrários.
- **`POST /as-run`** (`apps/api/src/routes/as-run.ts:26`): sem autenticação — permite forjar o comprovante de veiculação que o anunciante paga. `/realtime/alert` e `/realtime/recover` também são públicos.

### U3 — Vazamento e escalada entre clientes (multi-tenant quebrado)
- **IDOR**: rotas buscam registros só por `id`, sem filtrar `radioId` — `messages.ts`, `ads.ts`, `playlists.ts`, `tracks.ts`, `ai.ts`. Um usuário de uma rádio lê/edita/apaga dados de outra.
- **Upgrade de plano grátis**: `PATCH /radios/:id` aceita o campo `plan`; `POST /billing/webhook-simulator` altera o plano de qualquer rádio.
- Todo registro cria usuário com `role: 'ADMIN'` global (`auth.ts:76`).

### U4 — Upload vira XSS armazenado e `/uploads` vaza segredos
- Sem verificação de magic bytes; logo e anúncios sem validação de tipo. `.html`/`.svg` são servidos em `/uploads` na mesma origem.
- `/uploads` (público via Caddy) contém `webhooks_config.json` com `apiKey`, `push_subscriptions.json` e relatórios de e-mail.

### U5 — O deploy de produção não sobe
- `docker-compose.prod.yml` referencia `apps/api/Dockerfile` e `apps/web/Dockerfile`, **que não existem**.
- O compose passa `STORAGE_ENCRYPTION_KEY`, mas o código lê `ENCRYPTION_KEY` (`apps/api/src/utils/crypto.ts:13`) → toda cifragem falha em produção.
- Prisma usa `sqlite` com `url = "file:./dev.db"` fixo — ignora o Postgres do compose.

### U6 — O playout coloca conteúdo falso no ar
- `content_worker.py`: se o RSS falha, gera **notícias inventadas** e as locuciona.
- O watchdog de dead air **nunca dispara**: o dispatcher devolve nível fixo `0.5` quando não há medidor real.
- O scheduler da API roda um job de teste a cada boot (inclusive produção) com **estatísticas aleatórias** e grava em `uploads/emails` (público).

---

## 3. A corrigir (importante, não bloqueante)

### Segurança
| # | Item | Onde |
|---|---|---|
| C1 | Middleware do Next não protege rota alguma; tokens em `localStorage` | `apps/web/middleware.ts`, `hooks/use-auth.tsx` |
| C2 | Injeção no `.liq`: `radio.name` em comentário sem escape; só `"` e `\` são removidos | `apps/api/src/services/liquidsoap.ts:119,149-153` |
| C3 | Sem rate limit no login; sem CSP | `apps/api/src/server.ts` |
| C4 | IP de ouvinte em claro, via `X-Forwarded-For` falsificável (LGPD) | `analytics.ts:154-162` |
| C5 | Rotas devolvendo `err.message` ao cliente | `billing.ts`, `messages.ts` |
| C6 | Race no refresh token (dois usos simultâneos passam); sem revogação de família | `tokens.ts:49-57` |
| C7 | Compose dev publica Redis/NATS sem senha em `0.0.0.0`; prod com senhas default | `infra/compose/*` |
| C8 | Token JWT na query string do WebSocket (vaza em logs) | `use-realtime-studio.ts:59` |

### Correção funcional
| # | Item | Onde |
|---|---|---|
| C9 | `listen/[slug]` monta `/api/v1/api/v1/...` → página pública sempre cai na demo | `apps/web/app/listen/[slug]/page.tsx` |
| C10 | VU do Studio sobrescreve telemetria real com ruído | `apps/web/hooks/use-realtime-studio.ts:177-219` |
| C11 | Campos divergentes do contrato (`leftDbfs`, `peakL` vs `levels.leftPeak`; `senderName` vs `fromName`) | web e mobile |
| C12 | Mobile: sem permissão INTERNET no manifesto; favoritos nunca persistem; URLs `localhost` fixas | `apps/mobile` |
| C13 | Busca de tracks com `mode: 'insensitive'` (não suportado no SQLite) | `tracks.ts:42-44` |
| C14 | Analytics de sessão exige login — o player anônimo não consegue registrar | `analytics.ts:6` |
| C15 | Playout: fallback Mock grava WAV com extensão `.mp3`; voz Edge repassada à ElevenLabs; `dead_air` conta checagens como segundos | `src/agent/*` |
| C16 | Dispatcher do agente: `load_playlist`, `insert`, `clear_queue`, `reload_config` são stubs que respondem "ok" | `src/agent/dispatcher.py:294-311` |

### Qualidade e processo
| # | Item |
|---|---|
| C17 | Testes da API: helper `test()` não faz `await` → testes async sempre passam; testes gravam no `dev.db` real |
| C18 | `next.config.mjs` com `ignoreBuildErrors: true` e `ignoreDuringBuilds: true` |
| C19 | Dependências em `"latest"`; nome do pacote `my-v0-project`; dois lockfiles; npm workspaces + `pnpm-workspace.yaml` |
| C20 | `packages/contracts` não é importado por ninguém |
| C21 | Sem CI (`.github/workflows` inexistente na raiz) |
| C22 | README diz desktop WPF (é WinForms); roadmap marca `[x]` em itens simulados |
| C23 | `apps/desktop/*.csproj` aponta saída para `C:\Users\Will\...` (quebra build em outra máquina) |

---

## 4. Dívida estrutural (médio prazo)

1. **Três motores de playout** (Python/VLC, C#/NAudio, Node→Liquidsoap/simulador). Precisa haver **um**: o agente Python.
2. **O agente ainda é o app desktop PyQt6/VLC.** `src/agent/` (dispatcher, watchdog, content worker) não está ligado ao runtime — só aos testes.
3. **Sem barramento.** Não há NATS/Redis/S3 no código. O gateway WS é relay em memória, mono-instância.
4. **Sem Postgres nem RLS.** Multi-tenant depende só de filtros na aplicação — que hoje faltam (U3).
5. **`archive/` com ~2,7 GB** (duplica vozes `.onnx`, `node_modules`, `.next`) e `apps/desktop/bin` com 589 MB.
6. Muito código morto e duplicado no web (≈20 componentes shadcn sem uso, três service workers, duas páginas de player público).

---

## 5. Recomendação

1. **Esta semana:** U1 → U2 → U3 → U4 → U5 → U6, nessa ordem. Ver `docs/PLANO_IMPLEMENTACAO.md`, Fase 0.
2. **Corrigir o roadmap** para refletir o estado real — decisões erradas nascem de status inflado.
3. Só então retomar o plano de unificação, começando pelo **agente headless** (é onde está o valor e o maior risco).
