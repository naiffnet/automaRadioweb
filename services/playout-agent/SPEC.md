# MediaPlayout — SPEC v1.0

> **Última atualização:** 2026-07-01
> **Versão do sistema:** 2.0 RaaS (Radio as a Service)
> **Propósito deste documento:** Contrato técnico do sistema. Qualquer desenvolvedor
> (humano ou IA) deve conseguir entender a arquitetura completa lendo apenas este arquivo.

---

## 📋 Sumário

1. [Princípios Arquiteturais](#1-princípios-arquiteturais)
2. [Módulos de Negócio](#2-módulos-de-negócio)
3. [AppContext — Barramento de Serviços](#3-appcontext--barramento-de-serviços)
4. [Sistema de Eventos (Sinais Qt)](#4-sistema-de-eventos-sinais-qt)
5. [API WebSocket (App Cliente Remoto)](#5-api-websocket-app-cliente-remoto)
6. [Invariantes e Regras de Ouro](#6-invariantes-e-regras-de-ouro)
7. [Stack Tecnológica](#7-stack-tecnológica)
8. [Estrutura de Diretórios](#8-estrutura-de-diretórios)

---

## 1. Princípios Arquiteturais

O MediaPlayout segue o padrão **MVVM modular**:

```
┌──────────────────────────────────────────────────────────┐
│                    VIEW (QML / Web)                       │
│  Declarativa. NÃO contém lógica. Reage a sinais Qt.      │
└──────────────────────┬───────────────────────────────────┘
                       │ Signals / Slots
┌──────────────────────▼───────────────────────────────────┐
│              VIEWMODEL (Backend.py)                       │
│  Expõe pyqtProperty, pyqtSlot e gerencia AppContext.     │
└──────────────────────┬───────────────────────────────────┘
                       │ AppContext.call_service()
┌──────────────────────▼───────────────────────────────────┐
│          MODEL (Módulos de Negócio + Services)           │
│  Core, News, AIVoice, Scheduler, Streaming, Station      │
└──────────────────────────────────────────────────────────┘
```

### Regras de Dependência entre Módulos

```
         ┌──────────────┐
         │     core     │  ← Todos dependem. Core não depende de ninguém.
         └──────┬───────┘
                │
    ┌───────────┼────────────┬──────────────┐
    │           │            │              │
    ▼           ▼            ▼              ▼
┌───────┐ ┌─────────┐ ┌──────────┐ ┌───────────┐
│ news  │ │ai_voice │ │scheduler │ │ streaming │
└───────┘ └─────────┘ └──────────┘ └───────────┘
    └───────────────────────────────────┘
    Comunicação APENAS via AppContext ou Signals.
    NUNCA import direto entre módulos.
```

---

## 2. Módulos de Negócio

Cada módulo implementa o `ModuleProtocol` definido em `src/spec/protocols.py`.

### 2.1 Core (`src/modules/core/`)

| Atributo | Valor |
|----------|-------|
| `name` | `"core"` |
| `version` | `"1.0.0"` |
| **Responsabilidade** | Reprodução de áudio: player principal, overlay, bed |

**Serviços expostos (`get_services()`):**

| Chave | Assinatura | Descrição |
|-------|-----------|-----------|
| `play` | `() -> None` | Inicia/retoma reprodução |
| `pause` | `() -> None` | Pausa |
| `stop` | `() -> None` | Para e descarrega |
| `load` | `(path: str) -> None` | Carrega arquivo |
| `seek` | `(ms: int) -> None` | Salta para posição |
| `play_overlay` | `(path: str, vol=200) -> None` | Reproduz overlay (notícia/voz) |
| `play_bed` | `(path: str, vol=40) -> None` | Reproduz music bed |
| `get_position` | `() -> int` | Posição atual (ms) |
| `get_duration` | `() -> int` | Duração total (ms) |

**Sinais emitidos:**
- `trackStarted(path: str)` — Nova faixa iniciou
- `trackEnded()` — Faixa terminou
- `positionChanged(ms: int)` — Posição atualizada
- `overlayStarted(path: str)` — Overlay iniciou
- `overlayEnded()` — Overlay terminou
- `bedStarted()` / `bedEnded()` — Music bed iniciou/parou

**Invariantes:**
- O `AudioEngine` (VLC wrapper) nunca deve ser acessado diretamente fora deste módulo.
- O roteamento de áudio é exclusividade do CoreModule: `news_manual` → OverlayPlayer, `announcement` → MainPlayer.

---

### 2.2 News (`src/modules/news/`)

| Atributo | Valor |
|----------|-------|
| `name` | `"news"` |
| `version` | `"5.0.0"` |
| **Responsabilidade** | Scraping, cache e normalização de notícias para TTS |

**Serviços expostos:**

| Chave | Assinatura | Descrição |
|-------|-----------|-----------|
| `get_news` | `(category: str) -> List[Dict]` | Retorna notícias normalizadas para TTS |
| `get_all_news` | `() -> List[Dict]` | Retorna todo o cache |
| `update_cache` | `(clear_first=False) -> None` | Dispara scraping |
| `delete_news` | `(news_id: str) -> None` | Remove item do cache |

**Sinais emitidos:**
- `newsUpdated()` — Cache atualizado
- `updateStarted()` — Scraping iniciou
- `updateFinished()` — Scraping terminou

**Invariantes:**
- Cache atualizado automaticamente a cada **30 minutos**.
- Texto normalizado para TTS: siglas expandidas, números por extenso, emojis removidos.
- Cache local em SQLite (`data/news_cache.db`).

---

### 2.3 AI Voice (`src/modules/ai_voice/`)

| Atributo | Valor |
|----------|-------|
| `name` | `"ai_voice"` |
| **Responsabilidade** | Síntese de voz TTS: notícias, clima, anúncios, locução de músicas |

**Backends suportados (implementam `TTSEngine`):**
- `PiperBackend` — TTS neural offline. Principal backend.
- `KokoroBackend` — Alta qualidade. Requer download do modelo.
- `EdgeTTSBackend` — TTS Microsoft (requer internet).

**Sinais emitidos:**
- `speechReady(path: str, category: str)` — Arquivo TTS pronto
- `speechFailed(error: str)` — Falha na síntese

**Invariantes:**
- Síntese sempre em **subprocesso separado** (não bloqueia a UI).
- Um erro na ONNX Runtime não derruba a interface gráfica.

---

### 2.4 Scheduler (`src/modules/scheduler/`)

| Atributo | Valor |
|----------|-------|
| `name` | `"scheduler"` |
| **Responsabilidade** | Agendamento de eventos por horário (news hour, previsão do tempo, etc.) |

**Tipos de eventos suportados:**
- `news` — Dispara leitura de notícias às HH:MM
- `ai_voice` — Dispara locução personalizada
- `file` — Toca arquivo de áudio específico
- `command` — Executa comando interno do sistema

**Sinais emitidos:**
- `eventTriggered(event_data: dict)` — Evento disparado pelo horário
- `eventsUpdated()` — Lista de eventos modificada

---

### 2.5 Streaming (`src/modules/streaming/`) *(em desenvolvimento)*

| Atributo | Valor |
|----------|-------|
| `name` | `"streaming"` |
| **Responsabilidade** | Conexão Icecast + SRT para locutor remoto |

**Sub-serviços:**
- `IcecastService` — Gerencia a conexão e envio de áudio ao Icecast-KH
- `SRTService` — Recebe áudio do locutor remoto via protocolo SRT (latência < 1s)
- `AuthService` — Gerencia tokens e autenticação multiusuário

**Sinais emitidos:**
- `connectionStateChanged(connected: bool)`
- `errorOccurred(error_msg: str)`
- `listenerCountChanged(count: int)`

---

### 2.6 Station (`src/modules/station/`)

| Atributo | Valor |
|----------|-------|
| `name` | `"station"` |
| **Responsabilidade** | Perfil da rádio: nome, logo, frequência, dados de contato |

Dados persistidos em `data/station.json`.

---

## 3. AppContext — Barramento de Serviços

O `AppContext` (`src/backend/context.py`) é o **único canal legítimo** de comunicação entre módulos.

```python
# Registrar um módulo:
context.register_module(NewsModule())

# Consumir um serviço de outro módulo:
news = context.get_module("news")
noticias = context.call_service("news.get_news", category="Política")

# Registrar serviço avulso:
context.register_service("settings.get", settings_service.get)
```

**Ciclo de vida:**
1. `Backend.__init__()` cria o `AppContext`.
2. Módulos são registrados via `context.register_module()`.
3. `context.initialize_all()` chama `module.initialize(context)` em cada módulo.
4. `Backend.close()` chama `module.shutdown()` em cada módulo.

---

## 4. Sistema de Eventos (Sinais Qt)

Veja o catálogo completo em [`src/spec/events.py`](src/spec/events.py).

### Fluxo típico de uma notícia:

```
[NewsTab.qml] → clica "Ler Notícias"
    → Backend.startNewsHour() [pyqtSlot]
        → AIController._generate_news_speech()
            → VoiceEngine.synthesize(texto)
                → PiperBackend (subprocesso)
                    → arquivo .wav gerado
                        → Backend.overlayTTSReady.emit(path, "news_manual")
                            → Backend._on_overlay_tts_ready()
                                → AudioEngine.play_overlay(path)
                                    → CoreModule.overlayStarted.emit(path)
```

---

## 5. API WebSocket (App Cliente Remoto)

O servidor expõe uma API Socket.io na porta **5000**.

### Eventos que o SERVIDOR emite para o CLIENT:

| Evento | Payload | Descrição |
|--------|---------|-----------|
| `player:state_changed` | `{state: "playing"\|"paused"\|"stopped"}` | Estado do player |
| `player:track_changed` | `{title, artist, path, duration_ms}` | Faixa atual |
| `player:position_changed` | `{position_ms: int}` | Posição de reprodução |
| `playlist:changed` | `{items: [...]}` | Playlist atualizada |
| `news:updated` | `{count: int}` | Cache de notícias atualizado |
| `streaming:connection_changed` | `{connected: bool}` | Estado do Icecast |
| `streaming:listeners_changed` | `{count: int}` | Número de ouvintes |

### Comandos que o CLIENT envia para o SERVIDOR:

| Comando | Payload | Ação |
|---------|---------|------|
| `player:play` | `{}` | Play |
| `player:pause` | `{}` | Pause |
| `player:skip` | `{}` | Pula para próxima faixa |
| `player:volume` | `{value: 0-100}` | Ajusta volume |
| `news:trigger` | `{category: str}` | Dispara leitura de notícias |

Mapa completo em [`src/spec/events.py`](src/spec/events.py) → `WEBSOCKET_EVENT_MAP`.

---

## 6. Invariantes e Regras de Ouro

| # | Regra | Motivo |
|---|-------|--------|
| 1 | **Nenhum arquivo Python > 600 linhas** | Verificado automaticamente pelo `code_guard.py` |
| 2 | **Módulos não importam diretamente uns dos outros** | Toda comunicação via `AppContext` ou sinais |
| 3 | **Hardware (VLC, áudio) sempre mockado em testes** | Testes devem funcionar em CI sem hardware |
| 4 | **TTS sempre em subprocesso separado** | Falha no TTS não derruba a UI |
| 5 | **Cache de notícias atualizado sempre H-1** | A rádio nunca para por falta de conteúdo |
| 6 | **Diálogos de arquivo abertos via Python** | FileDialog QML nativo causa crash no Windows |
| 7 | **Volume normalizado a EBU R128** | Consistência de volume entre músicas e locuções |
| 8 | **`AppContext` é criado antes de qualquer módulo** | Ordem de boot: Context → Módulos → initialize_all() |

---

## 7. Stack Tecnológica

| Componente | Tecnologia | Versão |
|------------|------------|--------|
| Linguagem | Python | 3.13 |
| Framework GUI | PyQt6 | 6.6.0 |
| Interface | Qt Quick / QML | 2.15+ |
| Motor Áudio (Principal) | libVLC (python-vlc) | 3.0.21203 |
| Motor Áudio (Cartucheira) | miniaudio | 1.61 |
| TTS Principal | Piper TTS | 1.3.0 |
| TTS Alta Qualidade | Kokoro ONNX | 0.2.0 |
| TTS Cloud (fallback) | Edge TTS | 7.2.7 |
| Processamento Áudio | pydub + FFmpeg | — |
| Streaming | Icecast-KH | — |
| WebSocket | python-socketio | 5.11.0 |
| Banco de dados | SQLite (via stdlib) | — |
| Deploy | Docker + docker-compose | — |
| Linting | Ruff | — |
| Testes | Pytest | — |

---

## 8. Estrutura de Diretórios

```
APP RADIOWEB/
├── SPEC.md                    # Este arquivo (leia primeiro)
├── APP_REFERENCE.md           # Referência técnica detalhada
├── main_headless.py           # Entrada headless (Docker / VPS)
├── main_qml.py                # Entrada com interface gráfica
├── Dockerfile                 # Imagem Docker do serviço
├── docker-compose.yml         # Orquestração: playout-core + icecast
├── requirements.txt           # Dependências Python
│
├── src/
│   ├── spec/                  # ← VOCÊ ESTÁ AQUI
│   │   ├── protocols.py       # Contratos formais (Protocols)
│   │   └── events.py          # Catálogo de sinais e eventos
│   │
│   ├── modules/               # Módulos de negócio (plugáveis)
│   │   ├── core/              # Player, EQ, Playlist
│   │   ├── news/              # Scraping, Cache, Normalização
│   │   ├── ai_voice/          # TTS, Locução, Previsão do Tempo
│   │   ├── scheduler/         # Agendamento de eventos
│   │   ├── station/           # Perfil da rádio
│   │   └── streaming/         # Icecast + SRT (em desenvolvimento)
│   │
│   ├── backend/               # Camada MVVM (ViewModel)
│   │   ├── backend.py         # Orquestrador + sinais QML
│   │   ├── context.py         # AppContext (barramento)
│   │   ├── controllers/       # Delegados especializados
│   │   ├── mixins/            # Lógica decomposta do Backend
│   │   ├── services/          # Serviços legados (migrar para modules/)
│   │   └── station/           # Perfil da estação
│   │
│   ├── player/                # AudioEngine (wrapper VLC) — migrar para core/
│   ├── audio/                 # AudioEngineer (DSP) — migrar para core/
│   ├── web/                   # Interface HTML do painel de controle
│   └── qml/                   # Interface QML (desktop)
│
├── tests/
│   ├── unit/                  # Testes unitários (sem hardware)
│   ├── integration/           # Testes de integração
│   └── hardware/              # Testes com VLC/áudio real
│
├── scripts/
│   └── code_guard.py          # Verificador de arquitetura
│
├── data/                      # Dados persistentes (gitignore)
├── logs/                      # Logs de execução (gitignore)
└── storage/
    ├── master/                # Biblioteca principal (read-only)
    └── private/               # Conteúdo privado da rádio
```

---

*Gerado automaticamente pelo plano de modularização. Para dúvidas, consulte `APP_REFERENCE.md`.*
