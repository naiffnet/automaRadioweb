<div align="center">

# 📻 automaRadioweb

**Automação de rádio gratuita, com locução por IA, para rádios comunitárias e web rádios.**

Toca a programação sozinha, fala a hora certa, a previsão do tempo, as notícias e os fatos do dia com voz sintetizada, e deixa o locutor entrar ao vivo com vários microfones, sem custo de licença.

![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![PyQt6](https://img.shields.io/badge/PyQt6-QML-41CD52?logo=qt&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-15-000000?logo=nextdotjs)
![Fastify](https://img.shields.io/badge/Fastify-4-202020?logo=fastify)
![Flutter](https://img.shields.io/badge/Flutter-3.24-02569B?logo=flutter)
![Status](https://img.shields.io/badge/status-MVP-orange)

</div>

---

## Sumário

- [Por que existe](#por-que-existe)
- [O que ele faz](#o-que-ele-faz)
- [Os módulos](#os-módulos)
- [Começando (app desktop)](#começando-app-desktop)
- [Configuração rápida](#configuração-rápida)
- [Ecossistema completo (web, API, mobile)](#ecossistema-completo-web-api-mobile)
- [Testes](#testes)
- [Estrutura de pastas](#estrutura-de-pastas)
- [Roteiro](#roteiro)
- [Perguntas frequentes](#perguntas-frequentes)

---

## Por que existe

Rádios comunitárias e web rádios pequenas costumam operar com uma pessoa só, pouco dinheiro e computador modesto. Os sistemas de automação profissionais são caros, e os gratuitos não falam com o ouvinte.

O **automaRadioweb** junta as duas coisas: uma automação de playout de verdade (fila, vinhetas, crossfade, pré-escuta) e uma **locução automática por IA**, tudo com ferramentas gratuitas e rodando no próprio computador.

> Público-alvo: rádios comunitárias e web rádios. Recolhimento de direitos autorais (ECAD) está fora do escopo.

---

## O que ele faz

### 🎚️ Automação de estúdio
- Playlist com modos sequencial, aleatório e repetição, itens fixos e âncoras de sequência.
- Dois decks com crossfade (motor VLC) e pré-escuta independente (miniaudio).
- Vinhetas, carimbos e cartucheira configuráveis por pasta.
- Barra de operação feita para uso ao vivo, com temas de cor.

### 🗣️ Locução por IA (gratuita)
| Conteúdo | De onde vem |
|---|---|
| **Hora certa** | Relógio do sistema, com temperatura opcional ("São 21 horas e 18 minutos, 24 graus em Porto Alegre.") |
| **Previsão do tempo** | Serviço meteorológico público |
| **Notícias** | Google News (principal), G1, CNN Brasil, UOL e Gazeta, filtradas por região e times |
| **Fato histórico** | Wikipédia, "Neste dia" (eventos trágicos filtrados) |
| **Curiosidade do artista** | Resumo da Wikipédia sobre quem está tocando |

- Vozes neurais locais com **Piper** e **Kokoro**, sem API paga.
- **Pré-geração**: a próxima locução é sintetizada enquanto a música toca e entra no ar sem espera.
- **Composição**: vinheta de abertura + voz sobre trilha de fundo (com fade) + vinheta de fechamento, montadas automaticamente.
- Janela de composição com pré-escuta de cada vinheta, da trilha, da voz e do resultado final.

### 🎙️ Entradas e saídas de áudio
- Janela **Entradas e saídas de áudio**, no estilo de mesa de som: Saída principal, Auxiliar 1 e Auxiliar 2, cada uma com driver e volume.
- Vários microfones ao mesmo tempo, cada um com nome, volume, medidor e liga/desliga.
- Tratamento "básico de rádio" em cada microfone: filtro passa-alta de 80 Hz, noise gate, compressor 3:1 e limitador.
- **Ducking automático**: a música baixa só quando o locutor fala.
- Dois fones de pré-escuta (FONE 1 / FONE 2), com troca sem perder a posição.

---

## Os módulos

| Módulo | Pasta | Tecnologia | Papel |
|---|---|---|---|
| **MediaPlayout** ⭐ | `services/playout-agent` | Python 3.13, PyQt6 + QML, VLC, miniaudio, Piper/Kokoro | O app desktop: automação, locução por IA e áudio. **É o coração do projeto.** |
| Painel web | `apps/web` | Next.js 15, React 19, Tailwind | Cockpit de operação remota pelo navegador |
| API | `apps/api` | Fastify 4, Prisma, WebSocket | Plano de controle, autenticação e tempo real |
| App do ouvinte | `apps/mobile` | Flutter 3.24 | Ouvir a rádio no Android, iOS e web |
| Eldoradio (legado) | `apps/desktop` | C# WinForms | Automação antiga, mantida só como referência |
| Contratos | `packages/contracts` | TypeScript e Python | Esquemas de eventos, comandos e telemetria |
| Infraestrutura | `infra/` | Docker Compose, Caddy | Postgres, Redis, NATS, MinIO, Icecast |

---

## Começando (app desktop)

### Pré-requisitos
- **Windows 10/11** (Linux funciona no modo headless).
- **Python 3.13** 64-bit.
- **VLC Media Player 64-bit**: <https://www.videolan.org/>
- **FFmpeg** no PATH (usado na composição das locuções): <https://ffmpeg.org/>

### Instalação

```powershell
git clone https://github.com/naiffnet/automaRadioweb.git
cd automaRadioweb\services\playout-agent
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### Vozes

Os modelos de voz não ficam no repositório (são grandes). Baixe uma voz do Piper em português, por exemplo `pt_BR-faber-medium`, em <https://huggingface.co/rhasspy/piper-voices>, e coloque os arquivos `.onnx` e `.onnx.json` em:

```
services/playout-agent/data/voices/
```

### Rodar

```powershell
.\.venv\Scripts\python.exe main_qml.py
```

As configurações ficam em `%LOCALAPPDATA%\MediaPlayout\app_settings.json`.

---

## Configuração rápida

| Quero... | Onde fica |
|---|---|
| Escolher placa de som, fones e microfones | **Configurações → Entradas e saídas de áudio…** |
| Montar vinhetas e trilha da previsão e da hora certa | **Ferramentas → Composição da locução…** |
| Configurar vinhetas e carimbos | **Ferramentas → Vinhetas e carimbos…** |
| Inserir uma hora certa agora | **Inserir → Hora certa** |
| Entrar ao vivo | Botão **LOCUTOR** na barra de operação (a música abaixa quando você fala) |

---

## Ecossistema completo (web, API, mobile)

Só é necessário se você quiser o painel web e o app do ouvinte. O app desktop funciona sozinho.

```powershell
# Infraestrutura local (Docker): Postgres, Redis, NATS, MinIO, Icecast, Mailpit
.\infra\scripts\dev-up.ps1

# Dependências JavaScript
pnpm install

# API (porta 3001) e painel web (porta 3000)
npm run dev:api
npm run dev:web

# Derrubar a infraestrutura
.\infra\scripts\dev-down.ps1
```

Copie `.env.example` para `.env` e ajuste antes de subir a API.

### Portas em desenvolvimento

| Serviço | Porta |
|---|---|
| Painel web | `3000` |
| API + WebSocket (`/api/v1/realtime/ws`) | `3001` |
| Icecast (stream) | `8000` |
| MinIO (S3 / console) | `9000` / `9001` |
| PostgreSQL | `5432` (hoje a API ainda usa SQLite) |
| Redis | `6379` |
| NATS | `4222` / `8222` |
| Mailpit | `8025` / `1025` |

---

## Testes

```powershell
# App desktop (cerca de 450 testes unitários)
cd services\playout-agent
.\.venv\Scripts\python.exe -m pytest tests/unit -q -p no:cacheprovider

# TypeScript (API e web)
npm run typecheck
```

---

## Estrutura de pastas

```
automaRadioweb/
├── services/
│   └── playout-agent/        # MediaPlayout (app desktop)
│       ├── main_qml.py       # ponto de entrada
│       ├── main_headless.py  # modo servidor, sem interface
│       ├── src/
│       │   ├── backend/      # lógica do app (playlist, IA, configurações)
│       │   ├── player/       # motores de áudio, mixer de microfones
│       │   ├── audio/        # composição de locuções
│       │   ├── modules/      # voz, notícias, clima, fatos históricos
│       │   └── qml/          # interface (telas, janelas, componentes)
│       └── tests/            # testes unitários
├── apps/
│   ├── web/                  # painel Next.js
│   ├── api/                  # API Fastify
│   ├── mobile/               # app Flutter do ouvinte
│   └── desktop/              # Eldoradio C# (legado)
├── packages/contracts/       # contratos compartilhados
├── infra/                    # Docker Compose, Caddy, scripts, systemd
└── docs/                     # planos e relatório técnico
```

---

## Roteiro

- [x] Automação com decks, crossfade, vinhetas e pré-escuta
- [x] Locução por IA: hora certa, previsão, notícias, fatos e curiosidades
- [x] Pré-geração e composição com vinhetas e trilha
- [x] Entradas e saídas de áudio profissionais, vários microfones e ducking
- [ ] Interação com ouvintes pelo Telegram e WhatsApp
- [ ] Instalador para Windows

---

## Perguntas frequentes

**Precisa de internet?**
Só para notícias, previsão do tempo e Wikipédia. A automação e as vozes Piper/Kokoro funcionam offline.

**Tem custo?**
Não. Tudo usa bibliotecas e serviços gratuitos.

**Por que a primeira locução demora?**
A primeira síntese carrega o modelo de voz. Depois disso, a pré-geração deixa a próxima locução pronta antes de entrar no ar.

**Posso usar minha própria voz de locutor?**
Sim. Grave vinhetas e carimbos e aponte as pastas em **Composição da locução**.

---

<div align="center">

Feito para quem faz rádio com pouco e quer soar grande. 🎙️

</div>
