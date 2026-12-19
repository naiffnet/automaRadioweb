# Plano de Implementação — RadioHub

> Complementa `docs/RELATORIO_TECNICO.md`. Os códigos (U1, C3…) referem-se aos itens do relatório.
> Princípio: **contenção antes de construção**. Cada fase termina com algo verificável.

---

## Fase 0 — Contenção (≈ 1 semana) · *em execução*

Objetivo: ninguém de fora controla a rádio, nenhum cliente vê dados de outro, o deploy sobe e o playout não põe conteúdo falso no ar.

### 0.A Segurança da API (U2, U3, U4)
- [x] WebSocket `/realtime/ws`: token **obrigatório** (exceto papel `LISTENER`, somente leitura); verificar que o usuário é membro da rádio; papel derivado do servidor, nunca da query; `AGENT` só com token de agente; ouvintes não podem enviar `cmd.*`.
- [x] `POST /as-run`, `/realtime/alert`, `/realtime/recover`: exigir token de agente (`AGENT_TOKEN`, comparação em tempo constante) ou usuário autenticado membro da estação.
- [x] IDOR: toda busca/alteração por `id` também filtra pelo `radioId` do usuário (messages, ads, playlists, tracks, ai).
- [x] `PATCH /radios/:id` deixa de aceitar `plan`; `POST /billing/webhook-simulator` só fora de produção e só para rádio do próprio usuário.
- [x] Uploads: validar magic bytes (áudio e imagem), bloquear extensões perigosas; `.html`/`.svg` nunca servidos de `/uploads`. — 14/12: a rota estática do Fastify passou a usar allowlist (`isPublicUploadPath`: só mídia em `tracks/ads/logos/ai_voices/demo`); antes só o Caddy filtrava.
- [~] Mover `webhooks_config.json`, `push_subscriptions.json` e `uploads/emails` para fora de `/uploads` (diretório `runtime/`). — o código já grava em `runtime/`, mas os arquivos antigos continuam em `apps/api/uploads/` (mover bloqueado pelo SID antigo; ver 0.E). Já respondem 404.
- [x] (14/12) `automation.ts`: `start`/`stop`/`reload` exigem PRODUCER+ na rádio; `status` exige ser membro.
- [x] (14/12) `as-run.ts`: relatório e certificado buscam o anunciante filtrando a rádio; o ingest rejeita `trackId`/`advertiserId`/`programId` de outra estação.
- [x] Rotas que devolvem `err.message` → mensagem genérica (C5).
- [x] Escapar `radio.name` e remover quebras de linha/`#{` nos valores do `.liq` (C2).

### 0.B Deploy (U5)
- [x] Criar `apps/api/Dockerfile` e `apps/web/Dockerfile`.
- [x] Unificar o nome da variável: `ENCRYPTION_KEY` no compose, no `.env.example` e no `DEPLOYMENT.md`.
- [x] Scheduler: job de relatório de teste só com `NODE_ENV !== 'production'` e sem números aleatórios.

### 0.C Playout agent (U2, U6, C15)
- [x] Socket.IO: bind padrão `127.0.0.1`, CORS restrito, **token obrigatório** quando exposto fora do loopback, comparação `hmac.compare_digest`, token só no `auth` (não na query).
- [x] `CommandBridge`: trocar `getattr` livre por **lista explícita** de comandos permitidos; bloquear nomes com `_`.
- [x] `content_worker`: sem RSS → **não** gera notícia (pula o bloco e registra).
- [x] Dispatcher: sem medidor de nível → reportar "desconhecido" em vez de `0.5`; watchdog usa tempo real.
- [x] TTS Mock grava extensão coerente; voz por provider.
- [x] Docker do agente: porta 5000 publicada só em `127.0.0.1`.

### 0.D Testes
- [x] `apps/api`: helper de teste com `await`.
- [ ] `apps/api`: testes usando banco temporário. — **não feito**: as suítes usam o `prisma/dev.db` real (limpam o que criam, mas não são isoladas).
- [x] Rodar `npm --prefix apps/api test` e `pytest` do agente — verdes.
- [~] **Teste de playout ponta a ponta** (ver "Roteiro de teste do playout"). — app abre, painel em 127.0.0.1 e allowlist verificados ao vivo; falta tocar música e streaming Icecast (sem ffmpeg/Docker ativo).

### 0.E Higiene de repositório (U1) — *decisão do dono*
- [ ] Escolher: (a) monorepo único absorvendo os históricos (`git subtree`/`git filter-repo`), ou (b) manter repos separados e transformar a raiz em "meta-repo" com submódulos.
- [ ] Commit de tudo + remote privado para **cada** repo (prioridade: `services/playout-agent`).
- [ ] Tirar `archive/` e `apps/desktop/bin|obj` do disco de trabalho (mover para armazenamento frio).

---

## Fase 1 — Fundação (≈ 4 semanas)

> **Status em 14/12/2026: nenhuma entrega desta fase foi feita.** Prisma segue em `sqlite` sem `prisma/migrations/` (o Postgres do compose sobe mas a API não o usa, e o backup do `DEPLOYMENT.md` copia um banco vazio); sem RLS, cookie httpOnly, rate limit/helmet/CSP, truncamento de IP, CI ou gitleaks; ninguém importa `packages/contracts`; existem três lockfiles, dependências `latest` e `ignoreBuildErrors: true`. Também da Fase 2: `liquidsoap.ts` e o simulador ainda rodam na API.

| Entrega | Critério de pronto |
|---|---|
| Prisma → **PostgreSQL** com migrations versionadas; `DATABASE_URL` obrigatório | `prisma migrate deploy` em banco limpo; seed reproduzível |
| **RLS** por `station_id` (`SET app.station_id` por transação) | Teste de integração: usuário A não lê nada de B, mesmo com query sem filtro |
| Auth web por **cookie httpOnly**; middleware Next valida sessão no servidor (C1) | Acesso a `/library` sem sessão → redirect `/login` sem renderizar |
| Rate limit (`@fastify/rate-limit`) + `@fastify/helmet` com CSP (C3) | 6ª tentativa de login/min → 429 |
| IP de ouvinte truncado /24 + hash com salt; retenção 90 dias (C4) | Nenhum IP completo no banco |
| `packages/contracts` consumido por api, web e agente; geração a partir de AsyncAPI/JSON Schema (C11, C20) | Mudar um campo no contrato quebra o typecheck dos consumidores |
| CI: lint, typecheck, testes, gitleaks, Trivy (C21) | PR vermelho bloqueia merge |
| Limpeza: lockfile único (pnpm), sem `"latest"`, sem `ignoreBuildErrors` (C18, C19) | `pnpm install --frozen-lockfile` + `next build` verdes |

## Fase 2 — Playout Agent headless (≈ 5 semanas)

| Entrega | Critério de pronto |
|---|---|
| Núcleo sem PyQt no caminho headless (trocar `QObject`/`QSettings`/`QTimer` por asyncio) | `main_headless.py` roda sem PyQt instalado |
| Saída por **Liquidsoap** (telnet/harbor) com crossfade, fallback de silêncio e encoder | Stream contínuo no Icecast com transição suave |
| Cliente **NATS** com credencial por agente (NKey), `station.{id}.cmd.*` / `evt.*` | Comando do Studio aplicado < 300 ms p95 |
| Dispatcher real (`load_playlist`, `insert`, `clear_queue`, `reload_config`) (C16) | Testes de integração com Liquidsoap em modo `null` |
| Cache offline H-1…H+2 | Derrubar a rede por 30 min: a rádio continua tocando a grade |
| API deixa de executar playout (`liquidsoap.ts` e simulador removidos) | Um só motor de playout no sistema |
| Soak test 72 h | Zero dead air > 5 s |

## Fase 3 — Web Studio real (≈ 5 semanas, paralela à Fase 2)

> **Status em 14/12/2026:** C9 (`listen/[slug]`) e C10 (VU) corrigidos. O resto continua pendente: analytics/*, audience, history e calendar com dados fixos; `radio/[slug]` (oscilador "WebRTC simulado") ainda existe; três service workers e ~50 componentes `ui/`. Fase 4 mobile também pendente: sem permissão INTERNET no manifest de release, URLs `localhost` fixas, assinatura debug, `audio_service` declarado mas não usado, teste-template do Flutter.
- Substituir as páginas mock (analytics, audience, history, calendar) por dados da API.
- VU com telemetria real (C10); comandos refletem o estado confirmado pelo agente, não o otimista.
- Corrigir `listen/[slug]` (C9) e remover a página simulada `radio/[slug]`.
- Remover código morto (componentes sem uso, service workers duplicados).

## Fase 4 — AI worker, Mobile e go-live (≈ 6 semanas)
- Extrair TTS/notícias/clima para `services/ai-worker` com fila de jobs.
- Mobile: config por `--dart-define`/flavors, `audio_service` em segundo plano, permissões, assinatura release, testes reais (C12).
- Observabilidade (OpenTelemetry, alertas de dead air e agente offline), DR, pentest externo.
- Decidir o destino do desktop Eldoradio (recomendação: congelar e portar recursos únicos para o Web Studio).

---

## Roteiro de teste do playout (fim da Fase 0)

1. Subir Icecast local (`infra/compose/docker-compose.dev.yml`) **ou** usar o modo local do app.
2. Rodar o agente (`main_headless.py` via Docker, ou `main_qml.py` no Windows com VLC).
3. Carregar uma pasta de músicas de teste, iniciar a reprodução e verificar:
   - transição entre faixas (crossfade) sem silêncio;
   - stream audível em `http://localhost:8000/<mount>`;
   - Socket.IO recusando conexão sem token e recusando comando fora da lista;
   - watchdog reportando estado "desconhecido" quando não há medidor, em vez de nível falso.
