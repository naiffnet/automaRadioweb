# 🎙️ Plano de Unificação — RADIO_ECOSSISTEMA → **RadioHub Platform**

> Escrito como se fosse a equipe inteira: arquitetura, backend, frontend, mobile, engenharia de áudio, DevOps/SRE, segurança, QA, produto/UX e dados/IA.
> Base: uma análise do código real em `x:\Programas\MEUS APPs\RADIO_ECOSSISTEMA` (20/10/2026).

---

## 1. Diagnóstico — o que existe hoje

### 1.1 Inventário

| Projeto | Stack | O que é de fato | Estado |
|---|---|---|---|
| **RadioWeb_Cloud_Docker** | Python 3.13, PyQt6/QML, libVLC, miniaudio, Piper/Kokoro/Edge TTS, Socket.IO, SQLite, Docker | Motor de playout + IA (notícias, clima, locução), modo headless, painel web simples, SPEC modular | ⭐ É o **motor mais evoluído** |
| **Playout_IA_Engine** | O mesmo código | **Fork antigo** do RadioWeb. Os 180 arquivos dele também existem no RadioWeb, e 59 deles divergiram. Não tem nenhum arquivo exclusivo | 🔁 Duplicado |
| **RadioHub_Dashboard** | Next.js 15, React 19, Tailwind/shadcn, Fastify, Prisma (SQLite), JWT | Painel SaaS: auth, biblioteca, analytics, anúncios, WhatsApp, IA, billing, API para desenvolvedores, gerador de Liquidsoap | ⭐ É o **plano de controle mais evoluído** |
| **App_Radio_Final/radio-dashboard** | Next.js | **Cópia antiga** (abr/2025) do mesmo repositório `naiffnet/Dashboard_Radio` | 🔁 Duplicado |
| **App_Radio_Final/app_mobile_radio** | Flutter, just_audio, GetX | Player para ouvintes (5 arquivos, sem integração com backend) | 🟡 Protótipo |
| **Eldoradio_Desktop_CS** | .NET 8 WinForms, NAudio, LibVLCSharp, Dapper/SQLite, DPAPI | Playout desktop completo (~450 KB de C#): cartucheira, waveform, marcadores, timeline, VU, detector de silêncio, streaming | 🟡 Funcional, mas é uma **3ª implementação de playout** |

### 1.2 Problemas estruturais

1. **Três motores de playout** (Python/VLC, C#/NAudio, Node→Liquidsoap) com lógica de playlist, agenda e crossfade reimplementada em cada um.
2. **Dois agendadores**: o `SchedulerService` do Node e o `modules/scheduler` do Python. Não existe uma fonte única de verdade.
3. **Quatro bancos isolados**: Prisma `dev.db`, `media_cache.db` (Python), SQLite do Eldoradio e arquivos `station.json`/`.mpl`.
4. **Dashboard e motor não se comunicam.** O dashboard "liga" o Liquidsoap por conta própria (`isSimulated`) e ignora o motor Python.
5. **O roadmap marca as fases 1–4 como `[x]`**, mas várias entregas estão simuladas (WebRTC, Liquidsoap). O status real é bem menor que o documentado.
6. Apenas 2 dos 5 projetos têm git com remote. Playout e RadioWeb **não têm remote**, então hoje não há backup.

### 1.3 🔴 Achados de segurança (verificados no código)

| # | Sev. | Achado | Onde |
|---|---|---|---|
| S1 | **Crítica** | Senha do Icecast em texto puro é escrita no `.liq` dentro de `uploads/liquidsoap/`, e `/uploads/` é servido **publicamente**. Qualquer pessoa pode baixar | [liquidsoap.ts:L19-20,L152](file:///x:/Programas/MEUS%20APPs/RADIO_ECOSSISTEMA/RadioHub_Dashboard/backend/src/services/liquidsoap.ts#L19-L20) + [server.ts:L40-43](file:///x:/Programas/MEUS%20APPs/RADIO_ECOSSISTEMA/RadioHub_Dashboard/backend/src/server.ts#L40-L43) |
| S2 | **Crítica** | Interpolação de string no script Liquidsoap, o que permite **injeção de código** no processo via `streamPassword`/nomes | [liquidsoap.ts:L152](file:///x:/Programas/MEUS%20APPs/RADIO_ECOSSISTEMA/RadioHub_Dashboard/backend/src/services/liquidsoap.ts#L152) |
| S3 | **Crítica** | Socket.IO do playout **sem autenticação**, com `cors='*'` e bind em `0.0.0.0`. Quem souber o IP controla a rádio | [SocketServer.py:L95,L111,L344](file:///x:/Programas/MEUS%20APPs/RADIO_ECOSSISTEMA/RadioWeb_Cloud_Docker/src/network/SocketServer.py#L95) |
| S4 | Alta | O fallback do segredo JWT está fixo no código (`radiohub-dev-secret-change-me`) | [server.ts:L51](file:///x:/Programas/MEUS%20APPs/RADIO_ECOSSISTEMA/RadioHub_Dashboard/backend/src/server.ts#L51) |
| S5 | Alta | Access e refresh usam o **mesmo segredo e não têm claim de tipo**, então um refresh token (30 dias) é aceito como access token. O refresh não é rotacionado e fica salvo em texto puro | [auth.ts:L93-112,L214-247](file:///x:/Programas/MEUS%20APPs/RADIO_ECOSSISTEMA/RadioHub_Dashboard/backend/src/routes/auth.ts#L93-L112) |
| S6 | Alta | **Não há RBAC por rádio**: todo usuário registrado recebe `role: ADMIN` global, `RadioMember.role` nunca é verificado e qualquer membro (até OPERATOR) pode alterar as configurações da rádio | [auth.ts:L70](file:///x:/Programas/MEUS%20APPs/RADIO_ECOSSISTEMA/RadioHub_Dashboard/backend/src/routes/auth.ts#L70), [radio.ts:L54-73](file:///x:/Programas/MEUS%20APPs/RADIO_ECOSSISTEMA/RadioHub_Dashboard/backend/src/routes/radio.ts#L54-L73) |
| S7 | Alta | `GET /radios/:id` devolve o objeto completo, **incluindo `streamPassword`**, para qualquer membro | [radio.ts:L37-50](file:///x:/Programas/MEUS%20APPs/RADIO_ECOSSISTEMA/RadioHub_Dashboard/backend/src/routes/radio.ts#L37-L50) |
| S8 | Alta | O middleware do Next.js **não protege nada**: todas as rotas passam | [middleware.ts:L33-35](file:///x:/Programas/MEUS%20APPs/RADIO_ECOSSISTEMA/RadioHub_Dashboard/middleware.ts#L33-L35) |
| S9 | Média | Senhas do Icecast `hackme` e caminho absoluto do Windows no compose | [docker-compose.yml:L26-29,L45](file:///x:/Programas/MEUS%20APPs/RADIO_ECOSSISTEMA/RadioWeb_Cloud_Docker/docker-compose.yml#L26-L29) |
| S10 | Média | Login sem rate limit, sem helmet/CSP e sem lockout. Erros 500 expõem `error.message` | [server.ts:L89-113](file:///x:/Programas/MEUS%20APPs/RADIO_ECOSSISTEMA/RadioHub_Dashboard/backend/src/server.ts#L89-L113) |
| S11 | Média | O IP de ouvintes é guardado em claro (`ListenerSession.ipAddress`) sem política de retenção, o que é um risco de **LGPD** | [schema.prisma:L240](file:///x:/Programas/MEUS%20APPs/RADIO_ECOSSISTEMA/RadioHub_Dashboard/backend/prisma/schema.prisma#L240) |
| S12 | Média | Upload de até 200 MB servido estaticamente. Falta validar magic bytes e quota por tenant | [server.ts:L57-61](file:///x:/Programas/MEUS%20APPs/RADIO_ECOSSISTEMA/RadioHub_Dashboard/backend/src/server.ts#L57-L61) |

> [!CAUTION]
> Se algum destes serviços estiver exposto na internet hoje, S1, S3 e S5 devem ser corrigidos **antes** de qualquer refatoração (veja a Fase 0).

---

## 2. Visão-alvo — um único sistema

### 2.1 Princípio central: **separar plano de controle e plano de áudio**

- **Plano de controle** (TypeScript): usuários, rádios, biblioteca, grade, anúncios, analytics e billing. É stateless e escala horizontalmente.
- **Plano de áudio** (Python): o *Playout Agent*. Cada rádio tem um processo isolado que gera o sinal 24/7, roda **na nuvem ou no estúdio local** e recebe ordens do plano de controle.
- **A rádio nunca para**: o agente guarda em cache local a grade e as mídias de H-1 a H+2. Se perder a conexão com a nuvem, continua tocando.

### 2.2 Arquitetura

```mermaid
graph TD
    subgraph Clientes
        WEB["Web Studio e Dashboard (Next.js)"]
        MOB["App Ouvinte (Flutter)"]
        ADV["Portal Anunciante"]
        PUB["Página Pública e Player"]
    end

    subgraph Borda
        CADDY["Caddy - TLS, WAF, rate limit"]
    end

    subgraph Controle["Plano de Controle"]
        API["API Gateway (Fastify) REST + WebSocket"]
        WRK["Workers Node - billing, e-mail, webhooks, WhatsApp"]
    end

    subgraph Dados
        PG[("PostgreSQL + RLS")]
        RD[("Redis - cache, presença, filas")]
        S3[("Object Storage S3/R2")]
        VAULT[("Secrets - KMS / Vault")]
    end

    subgraph Barramento
        NATS{{"NATS JetStream - comandos e eventos"}}
    end

    subgraph Audio["Plano de Áudio"]
        AG1["Playout Agent - Rádio A (nuvem)"]
        AG2["Playout Agent - Rádio B (estúdio local)"]
        AIW["AI/Media Worker - TTS, notícias, loudness, waveform"]
        LQ["Liquidsoap (mixagem e encoder)"]
        ICE["Icecast-KH"]
    end

    WEB --> CADDY
    MOB --> CADDY
    ADV --> CADDY
    PUB --> CADDY
    CADDY --> API
    CADDY --> ICE
    API --> PG
    API --> RD
    API --> S3
    API --> NATS
    WRK --> NATS
    WRK --> PG
    AG1 -- "saída mTLS" --> NATS
    AG2 -- "saída mTLS" --> NATS
    AIW --> NATS
    AIW --> S3
    AG1 --> LQ
    LQ --> ICE
    AG1 --> S3
    API --> VAULT
    AG1 --> VAULT
```

**Decisões e por quê:**

| Decisão | Escolha | Justificativa |
|---|---|---|
| Linguagem do controle | **TypeScript** (Fastify + Next.js) | O RadioHub_Dashboard já tem cerca de 70% do domínio pronto |
| Linguagem do áudio | **Python** (código do RadioWeb) | IA/TTS, scrapers e DSP já estão maduros e com SPEC modular |
| Motor de saída de áudio | **Liquidsoap** comandado pelo agente | VLC headless no Linux é frágil (o próprio plano do RadioWeb reconhece isso). Liquidsoap é o padrão da indústria para crossfade, fallback de silêncio e encoder |
| Comunicação controle ↔ áudio | **NATS JetStream** (ou Redis Streams no MVP) | Os agentes **só fazem conexões de saída**, então nenhuma porta de playout fica exposta (resolve S3). Funciona atrás de NAT em estúdios locais. Comandos são idempotentes e têm ACK |
| Banco | **PostgreSQL 16 + Row Level Security** | Isolamento de tenant no próprio banco, como defesa em profundidade |
| Mídia | **S3-compatível** (MinIO em dev, Cloudflare R2 em prod) com URLs assinadas | Acaba com o `/uploads` público (resolve S1 e S12) |
| Contratos | **OpenAPI 3.1** (REST) + **AsyncAPI** (eventos) em `packages/contracts` | Tipos gerados para TS, Python (pydantic) e Dart. Um contrato único para 4 linguagens |
| Live remoto | **WebRTC (LiveKit)** pelo navegador + **SRT** para uso profissional | O locutor entra pelo browser sem instalar nada |

### 2.3 Destino de cada projeto

| Projeto | Destino | Ação |
|---|---|---|
| RadioWeb_Cloud_Docker | ➡️ `services/playout-agent` + `services/ai-worker` | Remover PyQt/QML do caminho headless e trocar o `SocketServer` pelo cliente NATS |
| Playout_IA_Engine | 🗄️ Arquivar | Fazer diff de 3 vias nos **59 arquivos divergentes**, trazer as correções que valerem e arquivar |
| RadioHub_Dashboard | ➡️ `apps/web` + `apps/api` | Migrar de SQLite para Postgres, refazer auth/RBAC e remover `liquidsoap.ts` (passa a ser papel do agente) |
| App_Radio_Final/radio-dashboard | 🗄️ Arquivar | É uma versão antiga do mesmo repositório |
| app_mobile_radio | ➡️ `apps/mobile` | Reescrever a camada de dados sobre a API pública, com flavors white-label |
| Eldoradio_Desktop_CS | ⚠️ **Decisão sua** (ver §8) | Recomendação: congelar e portar as funcionalidades únicas para o Web Studio e o agente |

### 2.4 Estrutura do monorepo

```
radiohub/
├── apps/
│   ├── web/              # Next.js: dashboard, Web Studio, portal do anunciante, página pública
│   ├── api/              # Fastify: REST + WebSocket gateway
│   ├── mobile/           # Flutter: app do ouvinte (white-label)
│   └── desktop/          # (opcional) Tauri envolvendo o Web Studio + acesso à placa de som local
├── services/
│   ├── playout-agent/    # Python: motor de rádio 24/7 (cloud ou edge)
│   └── ai-worker/        # Python: TTS, notícias, clima, loudness EBU R128, waveform, tags
├── packages/
│   ├── contracts/        # OpenAPI + AsyncAPI → tipos TS / Python / Dart
│   ├── ui/               # Design system compartilhado (shadcn)
│   └── config/           # eslint, tsconfig, ruff
├── infra/
│   ├── compose/          # dev local (postgres, redis, nats, minio, icecast, liquidsoap)
│   ├── deploy/           # produção (Compose/Swarm → K8s quando escalar)
│   └── caddy/
├── docs/                 # ADRs, SPEC unificada, runbooks
└── .github/workflows/    # CI/CD
```
Ferramentas: **pnpm workspaces + Turborepo** (TS), **uv** (Python), **melos** (Dart, se crescer).

---

## 3. Modelo de domínio unificado

Hoje cada projeto tem um modelo próprio. O alvo junta os conceitos de rádio profissional que estão espalhados:

| Entidade | Origem atual | Observação |
|---|---|---|
| `Organization` → `Station` | Prisma `Radio` | Uma organização pode ter várias rádios (redes) |
| `Membership` + `Role` | Prisma `RadioMember` | Passa a ser a **base do RBAC** |
| `MediaAsset` (music, jingle, spot, voice, bed) | Prisma `Track` + Eldoradio `MediaItem` + `media_cache.db` | Guarda loudness LUFS, cue-in/out, intro/outro e marcadores (vêm do Eldoradio) |
| `Playlist` + `PlaylistItem` **tipado** | Prisma `Playlist` + `.mpl` do Python | Tipos de item: `static`, `random_folder`, `ranking_slot`, `smart_rule`, `ai_task` |
| `Clock` (relógio/formato de hora) | **Novo** | Modelo de hora com categorias, padrão em rádio |
| `ScheduleRule` / `Event` | Prisma `ProgramSchedule` + Python scheduler + Eldoradio `ScheduledEvent` | **Uma única agenda**: a API grava, o agente executa |
| `AdCampaign` / `AdSpot` / `AdInsertion` | Prisma | A inserção passa a ser registrada pelo agente |
| `AsRunLog` (log de veiculação) | Prisma `PlayHistory` | **Imutável**. Serve de comprovante para anunciante e ECAD |
| `Agent` | **Novo** | Registro, versão, heartbeat, local (cloud/edge) e certificado |
| `StreamOutput` | Campos `stream*` da `Radio` | Credenciais **criptografadas** e somente escrita |
| `AuditLog` | **Novo** | Quem fez o quê, quando e de onde |
| `ListenerSession` | Prisma | IP **truncado/hasheado**, com retenção de 90 dias |

---

## 4. Arquitetura de segurança (meta: OWASP ASVS nível 2)

**Identidade e sessão**
- Senhas com Argon2id. **MFA (TOTP)** obrigatório para OWNER/ADMIN.
- Access token JWT de 10 min com `aud`, `iss` e `typ=access`, assinado com **chaves assimétricas (EdDSA)** rotacionáveis e publicadas via JWKS.
- Refresh token **opaco e rotativo**, guardado como hash, em cookie `httpOnly; Secure; SameSite=Strict`, com detecção de reuso (reuso revoga a família inteira).
- O middleware do Next valida a sessão no servidor (corrige S8).

**Autorização**
- RBAC por membership: `OWNER > ADMIN > PRODUCER > OPERATOR > VIEWER`, além de `ADVERTISER`, com uma matriz de permissões declarada em código.
- **Contexto de tenant** em cada request: header `X-Station-Id`, validado contra a membership (não vem mais do "primeiro radioId" do JWT).
- **Postgres RLS** com `SET app.station_id` por transação. Mesmo um bug na API não vaza dados de outro tenant.

**Segredos**
- Credenciais de stream e chaves de OpenAI, ElevenLabs, WhatsApp e Stripe: **criptografia em envelope** (KMS/Vault/libsodium). Campos *write-only*, que nunca voltam ao cliente (corrige S7).
- A config do Liquidsoap é gerada **pelo agente**, em tmpfs, a partir de um template com escape e validação, e as credenciais vão por variável de ambiente (corrige S1 e S2).
- Zero segredo no git: `gitleaks` no pre-commit e na CI. O app falha no boot se faltar variável obrigatória (corrige S4).

**Rede e infraestrutura**
- Agentes só fazem conexões de saída, com **mTLS** e credencial por agente (NATS NKeys), revogável (corrige S3).
- Caddy com TLS, HSTS, CSP restritiva e rate limit (login com 5 tentativas/min por IP+conta). Corrige S10.
- Containers non-root, filesystem read-only, `cap_drop: ALL`, imagens assinadas (cosign) e scan com Trivy.

**Dados e conformidade (LGPD)**
- IP do ouvinte truncado para /24 ou hasheado com salt rotativo, com retenção configurável (corrige S11).
- Uploads: URL pré-assinada direto para o S3, validação de magic bytes, `ffprobe` em sandbox no worker e quota por plano (corrige S12).
- Webhooks enviados com assinatura HMAC. Webhooks recebidos (Stripe, Pagar.me, Meta) têm a assinatura verificada.
- Backups do Postgres com PITR e restore testado mensalmente. Mídias com versionamento.
- AuditLog imutável para ações administrativas.

**Ciclo de desenvolvimento seguro**
- SAST (Semgrep), SCA (Dependabot, `pip-audit`, `npm audit`), DAST (OWASP ZAP no staging), threat modeling (STRIDE) em cada épico e pentest antes do go-live.

---

## 5. Visão de cada papel da equipe

| Papel | Responsabilidades-chave neste projeto |
|---|---|
| **Arquiteto** | ADRs, contratos (OpenAPI/AsyncAPI), fronteiras entre controle e áudio, estratégia de migração *strangler* |
| **Backend (TS)** | Auth/RBAC/RLS, migração para Postgres, gateway WebSocket, publicação de comandos no NATS, billing |
| **Engenheiro de áudio (Python)** | Agente headless, integração com Liquidsoap (telnet/harbor), crossfade, ducking, overlay, EBU R128, detector de silêncio (lógica do `DeadAirDetector.cs`), cache H+2 |
| **Dados/IA** | ai-worker: providers de TTS atrás de uma interface (Piper, Kokoro, Edge, ElevenLabs), notícias com scrapers, tags de humor/energia, sugestão de próxima faixa |
| **Frontend** | Web Studio com paridade de recursos: cartucheira, waveform com marcadores, timeline, VU em tempo real, editor de relógio, PWA |
| **Mobile** | App Flutter consumindo a API pública, now-playing via WebSocket, push (FCM), áudio em segundo plano, CarPlay/Android Auto, build white-label |
| **DevOps/SRE** | Monorepo e CI/CD, IaC, observabilidade (OpenTelemetry, Prometheus, Grafana, Loki, Sentry), SLOs, runbooks, DR |
| **Segurança** | Itens da §4, revisão de PRs sensíveis, pentest, resposta a incidentes |
| **QA** | Pirâmide de testes, contract tests (Pact/Schemathesis), E2E com Playwright, **teste de soak de 72 h** do agente, testes de carga com k6 |
| **Produto/UX** | Matriz de paridade de recursos, onboarding, fluxos do operador ao vivo (latência e atalhos de teclado), acessibilidade |

**SLOs propostos:** stream no ar com **99,95%**; *dead air* menor que 5 s/mês; comando do estúdio aplicado em menos de 300 ms (p95); API com 99,9%.

---

## 6. Roadmap de migração (strangler: a rádio nunca sai do ar)

```mermaid
gantt
    dateFormat  YYYY-MM-DD
    title Unificação RadioHub
    section Fundação
    F0 Contenção e higiene            :f0, 2026-10-26, 10d
    F1 Monorepo, contratos e segurança :f1, after f0, 25d
    section Núcleo
    F2 Playout Agent                   :f2, after f1, 35d
    F3 Web Studio (paridade)           :f3, after f1, 40d
    F4 AI/Media Worker                 :f4, after f2, 20d
    section Produto
    F5 Apps de ouvinte                 :f5, after f3, 20d
    F6 Hardening e go-live             :f6, after f4, 20d
```

### Fase 0 — Contenção e higiene (≈ 2 semanas)
- [ ] **Hotfix de segurança no código atual**: S1 (tirar `liquidsoap/` de `uploads`), S3 (token no `connect` do Socket.IO, bind em `127.0.0.1`), S4 (falhar sem `JWT_SECRET`), S5 (claim `typ`), S7 (omitir `streamPassword`).
- [ ] Colocar **todos** os projetos no git com remote privado (Playout e RadioWeb não têm backup hoje).
- [ ] Rotacionar senhas expostas (`hackme`, as credenciais do seed `admin@radiohub.com`).
- [ ] Congelar novas features nos projetos legados.
- [ ] Diff de 3 vias Playout ↔ RadioWeb (59 arquivos) e arquivar Playout e `radio-dashboard`.
- [ ] Inventário de funcionalidades → **matriz de paridade** (planilha: recurso × projeto × destino).

### Fase 1 — Monorepo, contratos e segurança base (≈ 4–5 semanas)
- [ ] Monorepo com pnpm, Turborepo e uv, mais CI (lint, typecheck, testes, gitleaks, Trivy).
- [ ] `infra/compose` dev: Postgres, Redis, NATS, MinIO, Icecast, Liquidsoap e Mailpit.
- [ ] Prisma → Postgres, com o modelo de domínio da §3 e migrations versionadas.
- [ ] Auth nova (Argon2id, refresh opaco rotativo, cookies, MFA), RBAC, tenant context e **RLS**.
- [ ] `packages/contracts`: OpenAPI + AsyncAPI e geração de clientes TS, Python e Dart.
- [ ] Gerenciador de segredos e criptografia de campos sensíveis.
- [ ] Scripts de **migração de dados**: `dev.db`, `media_cache.db`, SQLite do Eldoradio, `.mpl` e `station.json` → Postgres + S3.

### Fase 2 — Playout Agent (≈ 5 semanas)
- [ ] Extrair de RadioWeb `modules/{core,scheduler,streaming,station}` para `services/playout-agent`, sem Qt no caminho headless.
- [ ] Trocar a saída VLC por **Liquidsoap** controlado pelo agente (fila, crossfade, overlay/ducking e fallback de silêncio).
- [ ] Cliente NATS: assinar `station.{id}.cmd.*` e publicar `station.{id}.evt.*` (now playing, níveis de VU a 10 Hz, as-run).
- [ ] Cache local H-1…H+2, com o agente operando **offline** a partir da última grade recebida.
- [ ] **Modo edge**: o mesmo binário roda no estúdio local, saindo pela placa de som e/ou Icecast.
- [ ] Remover `liquidsoap.ts` e o `SchedulerService` de execução do Node (o Node só agenda; quem executa é o agente).
- [ ] Teste de soak de 72 h sem *dead air*.

### Fase 3 — Web Studio com paridade de recursos (≈ 6 semanas, em paralelo à F2)
- [ ] Studio ao vivo ligado ao gateway WebSocket com dados reais.
- [ ] Portar recursos do QML e do Eldoradio: cartucheira, waveform com cue/marcadores, timeline, lista de eventos, EQ, VU, ranking/estrelas e pré-escuta.
- [ ] Editor de relógio/grade e smart playlists usando o `playlist-compiler` existente.
- [ ] Locutor remoto via WebRTC (LiveKit) → agente.
- [ ] (Opcional) `apps/desktop` em Tauri, para quem quer "app instalado" e pré-escuta na placa local.

### Fase 4 — AI/Media Worker (≈ 3 semanas)
- [ ] Mover notícias (scrapers G1, Brasil61, Gov, RSS), clima, curiosidades e TTS para uma fila de jobs.
- [ ] Pipeline de ingestão: ffprobe → loudness EBU R128 → waveform → tags de IA → pronto.
- [ ] Geração antecipada de blocos de voz (5 min antes da virada).

### Fase 5 — Apps de ouvinte (≈ 3 semanas)
- [ ] Flutter: catálogo e estação via API pública, now-playing por WebSocket, favoritos sincronizados, push FCM, white-label por flavor.
- [ ] Página pública `/[slug]` + PWA, com analytics de sessão respeitando a LGPD.

### Fase 6 — Hardening e go-live (≈ 3 semanas)
- [ ] Observabilidade completa, alertas de *dead air* e de agente offline, e status page.
- [ ] Testes de carga com k6 (API + Icecast), DAST e **pentest externo**.
- [ ] DR: restore do Postgres e failover do agente (rádio cloud de reserva assumindo uma edge).
- [ ] Runbooks, manual do operador e onboarding.
- [ ] Só depois disso: billing, marketplace e white-label comercial (código já existente, revisado).

**Total estimado: cerca de 22–26 semanas** com uma equipe pequena (3–4 devs). Com 1 dev + IA, conte com algo entre 1,5× e 2× esse prazo.

---

## 7. Estratégia de testes e qualidade

| Camada | Ferramenta | Gate na CI |
|---|---|---|
| Unitários TS / Python / Dart | Vitest / Pytest / flutter_test | Cobertura ≥ 70% no domínio |
| Contrato | Schemathesis (OpenAPI) e validação AsyncAPI | Obrigatório |
| Integração | Testcontainers (Postgres, NATS, MinIO) | Obrigatório |
| E2E | Playwright (fluxos do operador) | Smoke em todo PR, completo no nightly |
| Áudio | Agente com saída `null` + verificação de as-run; soak de 72 h | Antes de cada release |
| Segurança | Semgrep, gitleaks, Trivy, ZAP | Bloqueia em Alta/Crítica |
| Arquitetura | `code_guard.py` (já existe) + dependency-cruiser | Obrigatório |

---

## 8. Decisões que preciso de você

1. **Eldoradio (C#)**: (a) congelar e portar as funcionalidades para o Web Studio e o agente *(recomendado: uma linguagem a menos)*, ou (b) mantê-lo como cliente desktop nativo sobre a nova API?
2. **Público principal**: rádios FM/AM com estúdio físico (o **modo edge** vira prioridade), web rádios 100% nuvem, ou ambos?
3. **Hospedagem inicial**: VPS única (Hetzner/Hostinger, Compose) ou nuvem gerenciada (mais cara, mais simples de escalar)?
4. **App mobile**: manter o Flutter nativo (lojas, CarPlay/Android Auto) ou só PWA no início?
5. Algum desses serviços **já está em produção/exposto na internet**? Se sim, a Fase 0 começa imediatamente pelos hotfixes S1, S3 e S5.
