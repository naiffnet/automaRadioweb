# 🎙️ RadioWeb — Plano de Execução Detalhado até Produção

> **Versão atual:** MediaPlayout v2.0 Desktop  
> **Objetivo final:** RaaS — Radio as a Service (multi-rádio na nuvem)  
> **Última atualização:** 2026-07-02

---

## 📍 Estado real do código hoje

Antes de qualquer plano, é importante saber o que **literalmente já existe nos arquivos**:

| Arquivo | O que faz | Estado |
|---------|-----------|--------|
| `main_qml.py` | App desktop com interface gráfica | ✅ Funcional |
| `main_headless.py` | Servidor sem interface (para nuvem) | ✅ Existe, não testado em produção |
| `src/network/SocketServer.py` | Servidor Socket.IO com todos os comandos | ✅ 365 linhas implementadas |
| `src/web/index.html` | Painel web de controle remoto | ✅ 579 linhas de HTML/JS |
| `src/web/static/` | CSS do painel web | ✅ Existe (diretório) |
| `Dockerfile` | Imagem Docker Linux headless | ✅ Escrito, não testado |
| `docker-compose.yml` | Orquestração: playout + icecast | ✅ Escrito, não testado |
| `src/modules/streaming/` | Módulo Icecast | ⚠️ Parcial |
| Sistema multi-rádio | Dashboard admin + multi-tenant | ❌ Não existe |

---

## 🔴 FASE 1 — Estabilização do Desktop

**Quando:** Agora  
**Objetivo:** App estável e sem bugs críticos para uso diário na rádio

### 1.1 — Validar bugs conhecidos

#### Bug: Volume não restaura após evento da agenda
- **Arquivo:** `src/modules/scheduler/services/dispatcher.py`
- **Sintoma:** O volume baixa para o evento mas não volta ao normal se o áudio do evento falha
- **O que verificar:** Se o bloco `finally` do dispatcher sempre chama `set_ducking(False)` mesmo em caso de erro

#### Bug: Seek manual quebra o app
- **Arquivo:** `src/qml/proxy/media_proxy.py` — **já corrigido**
- O `requestSeek` agora faz `hasattr` antes de chamar

#### Bug: Evento com categoria Vinheta/Comercial não tocava
- **Arquivo:** `src/modules/scheduler/services/dispatcher.py` — **já corrigido**
- Agora usa `core.play_overlay` em vez do método antigo

### 1.2 — Executar a suite de testes completa

```powershell
# Rodar todos os testes unitários
C:\Python313\python.exe -m pytest tests/unit/ -v

# Resultado esperado: todos passando
# Se algum falhar, investigar antes de avançar
```

### 1.3 — Validar o servidor headless localmente

```powershell
# Terminal 1: Iniciar o servidor headless
C:\Python313\python.exe main_headless.py --port 5000

# No celular ou outro PC na mesma rede Wi-Fi:
# Descobrir o IP da máquina:
ipconfig
# Procurar "Endereço IPv4" ex: 192.168.1.105

# Abrir no navegador do celular:
# http://192.168.1.105:5000
```

**O que deve aparecer:** O painel de controle web (`src/web/index.html`) com a música tocando, controles de Play/Pause/Skip, volume.

### 1.4 — Testar cada controle do painel web

Checklist de funcionalidades do painel remoto:

- [ ] Conexão Socket.IO estabelecida (ponto verde no canto superior)
- [ ] Nome da música atual aparece
- [ ] Botão Play/Pause funciona
- [ ] Botão Skip (próxima) funciona
- [ ] Controle de volume funciona (slider)
- [ ] Barra de progresso da música avança em tempo real
- [ ] Histórico de músicas aparece
- [ ] Playlist atual aparece
- [ ] Agenda de eventos aparece

**Critério de conclusão da Fase 1:** App desktop estável + controle remoto Wi-Fi funcionando.

---

## 🟡 FASE 2 — Controle Remoto Web Completo

**Quando:** Após Fase 1 (1–2 semanas)  
**Objetivo:** Painel web completo, seguro e polido para uso real do operador

### 2.1 — Auditar o painel web existente

O arquivo `src/web/index.html` já tem 579 linhas. Precisa verificar:

- **Quais seções existem:** Header com "Now Playing", controles de transporte, playlist, histórico
- **O que os botões chamam:** Via `socket.emit('command', { cmd: 'play' })` — padrão já implementado no `SocketServer.py`
- **O que está quebrado ou faltando visualmente**

```powershell
# Abrir o arquivo para revisão visual no navegador local:
start src\web\index.html
```

### 2.2 — Adicionar autenticação básica

> [!CAUTION]
> Sem autenticação, qualquer pessoa que descobrir o IP consegue controlar a rádio.

**Arquivo a criar:** `src/network/auth_middleware.py`

**O que implementar:**
- Token simples configurado em `data/station.json` no campo `"remote_token": "minha-senha-123"`
- O servidor Socket.IO verifica o token na conexão
- A interface web pede o token na primeira vez e salva no `localStorage` do navegador

**Exemplo de verificação no SocketServer.py:**
```python
@self.sio.event
async def connect(sid, environ, auth):
    token = (auth or {}).get('token', '')
    expected = self.backend.station_service.getProfile().get('remote_token', '')
    if expected and token != expected:
        raise ConnectionRefusedError('Token inválido')
```

### 2.3 — Melhorar a interface móvel

A interface atual foi projetada para desktop. Para funcionar bem no celular:

- [ ] Verificar se o CSS é responsivo (media queries para telas < 480px)
- [ ] Botões grandes o suficiente para toque (mínimo 44×44px)
- [ ] Evitar hover effects que não funcionam no touch
- [ ] Testar em iOS Safari e Android Chrome

### 2.4 — Adicionar controles que faltam no painel web

Comparando com o app desktop, verificar se estão no painel web:
- [ ] Ativar/desativar Modo Locutor
- [ ] Disparar leitura de notícias
- [ ] Visualizar e disparar eventos da agenda
- [ ] Controle da cartucheira (slots de efeito sonoro)

### 2.5 — Documentação de uso para o operador

Criar um arquivo `MANUAL_OPERADOR.md` com:
- Como ligar o servidor headless
- Como descobrir o IP
- Como acessar pelo celular
- Como configurar o token de acesso

**Critério de conclusão da Fase 2:** Operador consegue controlar a rádio pelo celular de qualquer cômodo, com segurança por token.

---

## 🟢 FASE 3 — Deploy na Nuvem / VPS

**Quando:** Após Fase 2 (2–4 semanas)  
**Objetivo:** Rádio rodando 24/7 em servidor Linux, acessível de qualquer lugar do mundo

### 3.1 — Escolher e contratar o VPS

**Provedores recomendados (mais baratos e confiáveis no Brasil):**

| Provedor | Plano | RAM | CPU | Custo/mês |
|----------|-------|-----|-----|-----------|
| Hetzner Cloud | CX22 | 4GB | 2 vCPU | ~R$ 40 |
| DigitalOcean | Basic | 2GB | 1 vCPU | ~R$ 50 |
| Hostinger VPS | VPS 2 | 4GB | 2 vCPU | ~R$ 60 |
| OVH VPS | Essential | 2GB | 1 vCPU | ~R$ 35 |

**Sistema operacional:** Ubuntu 22.04 LTS (obrigatório — o Dockerfile usa `python:3.13-slim` baseado em Debian/Ubuntu)

**Portas que precisam estar abertas no firewall do VPS:**
- `5000` — Painel web / Socket.IO
- `8000` — Icecast (streaming de áudio para ouvintes)
- `22` — SSH (acesso administrativo)
- `80/443` — HTTP/HTTPS (se usar domínio)

### 3.2 — Testar o Docker localmente antes de subir

```powershell
# No seu computador Windows, com Docker Desktop instalado:
cd "x:\Programas\MEUS APP's\APP RADIOWEB"

# Construir a imagem
docker build -t radioweb:latest .

# Rodar localmente para testar
docker-compose up
```

**Problemas conhecidos que precisam resolver:**

#### Problema 1: VLC sem interface gráfica no Linux
O Dockerfile já tem `ENV QT_QPA_PLATFORM=offscreen` mas o VLC pode precisar de configurações adicionais:
```dockerfile
# Adicionar ao Dockerfile:
ENV LIBVLC_ARGS="--no-xlib --intf dummy"
```

#### Problema 2: Áudio sem placa de som no servidor
Um servidor Linux VPS não tem placa de som física. O áudio do VLC precisa de um destino virtual:
- Opção A: **PulseAudio virtual** (já incluso no Dockerfile com `pulseaudio`)
- Opção B: **VLC direto para Icecast** (stream de saída, sem áudio local)
- Opção C: **Liquidsoap** como motor de áudio (mais robusto para servidores)

> [!IMPORTANT]
> Esta é a parte mais complexa tecnicamente. O VLC no servidor não vai "tocar" áudio no sentido físico — ele vai gerar o stream que o Icecast distribui para os ouvintes.

#### Problema 3: Arquivos de música não estão no servidor
As músicas estão no seu HD local. Opções para resolver:

| Opção | Como funciona | Custo | Complexidade |
|-------|--------------|-------|-------------|
| **Upload manual** | `rsync` ou `scp` para o VPS | R$ 0 | Baixa |
| **Google Drive** | Montar como volume com `rclone` | R$ 0 | Média |
| **Backblaze B2** | Storage S3-compatível barato | ~R$ 5/mês por 100GB | Média |
| **Volume NFS** | Servidor de arquivos na rede local | R$ 0 | Alta |

### 3.3 — Subir o servidor no VPS

```bash
# Conectar ao VPS via SSH
ssh root@IP_DO_SEU_VPS

# Instalar Docker no Ubuntu
curl -fsSL https://get.docker.com | sh

# Clonar ou fazer upload do projeto
# Opção A: Git
git clone https://github.com/SEU_USUARIO/radioweb.git
cd radioweb

# Opção B: Upload via SCP
# (no Windows PowerShell local):
# scp -r "x:\Programas\MEUS APP's\APP RADIOWEB" root@IP:/app/radioweb

# Subir os serviços
docker-compose up -d

# Verificar se está rodando
docker-compose logs -f
```

### 3.4 — Configurar HTTPS com Nginx + Let's Encrypt (opcional mas recomendado)

```bash
# Instalar Nginx e Certbot
apt install nginx certbot python3-certbot-nginx -y

# Criar configuração do Nginx
nano /etc/nginx/sites-available/radioweb
```

Configuração básica do Nginx:
```nginx
server {
    server_name minha-radio.com.br;
    
    location / {
        proxy_pass http://localhost:5000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
```

```bash
# Gerar certificado SSL gratuito
certbot --nginx -d minha-radio.com.br

# Agora o painel fica em:
# https://minha-radio.com.br
```

**Critério de conclusão da Fase 3:** Rádio tocando 24/7 no VPS, painel web acessível via HTTPS de qualquer dispositivo no mundo.

---

## 🔵 FASE 4 — Streaming Icecast ao Vivo (Ouvintes)

**Quando:** Após Fase 3 (1–2 meses)  
**Objetivo:** Qualquer pessoa pode ouvir a rádio via link público no navegador ou app

### 4.1 — Validar o Icecast no docker-compose

O `docker-compose.yml` já tem um serviço Icecast configurado. Verificar:

```yaml
# Verificar se icecast está no docker-compose.yml
# Deve ter algo como:
services:
  icecast:
    image: moul/icecast
    ports:
      - "8000:8000"
```

**Testar o Icecast isolado:**
```bash
# Acessar: http://IP_DO_VPS:8000
# Deve aparecer a página de status do Icecast
```

### 4.2 — Conectar o VLC ao Icecast

O VLC pode ser configurado para enviar o áudio como stream para o Icecast em vez de tocar localmente. Isso requer modificar como o `AudioEngine` inicializa o VLC no servidor:

**Arquivo:** `src/player/vlc_player.py` (ou equivalente)

```python
# Parâmetros do VLC para stream para Icecast:
vlc_args = [
    '--no-video',
    '--sout', '#transcode{acodec=mp3,ab=128,channels=2,samplerate=44100}'
             ':standard{access=shout,mux=ogg,dst=source:senha@localhost:8000/radio}'
]
```

### 4.3 — Criar o link público de escuta

Depois que o stream estiver funcionando:
- **Link Icecast:** `http://IP_DO_VPS:8000/radio`
- **Embed em site:** `<audio src="http://IP_DO_VPS:8000/radio" controls autoplay>`
- **Aplicativos de rádio:** VLC Player, TuneIn (cadastrar via API deles)

### 4.4 — Locutor Remoto via SRT (avançado)

Permite que o locutor fale de qualquer lugar do mundo e o áudio apareça ao vivo:

**Protocolo:** SRT (Secure Reliable Transport) — latência < 500ms

**Software necessário no computador do locutor:**
- OBS Studio (gratuito) com saída SRT configurada
- Ou Butt (Broadcast Using This Tool) — mais simples

**No servidor:**
```bash
# Instalar ffmpeg com suporte a SRT
apt install ffmpeg libsrt-dev -y

# O módulo src/modules/streaming/SRTService.py já existe
# Precisa verificar/completar a implementação
```

### 4.5 — VU Meter em tempo real no painel web

O servidor já emite eventos `position_update` via Socket.IO a cada segundo. Para VU meter:

**Arquivo a modificar:** `src/network/SocketServer.py`
- Adicionar emissão de `audio_levels` com valores de pico e RMS a cada 100ms
- Conectar ao sinal `AudioEngineer.levelsUpdated` se existir

**No HTML do painel:**
- Adicionar barras animadas que reagem ao `audio_levels` em tempo real

**Critério de conclusão da Fase 4:** Link público de streaming funcionando, ouvintes conseguem escutar via navegador.

---

## 🟣 FASE 5 — Multi-Rádio / SaaS

**Quando:** Após Fase 4 (3–6 meses)  
**Objetivo:** Vender o sistema para outras rádios como plataforma

### 5.1 — Isolar cada rádio em seu próprio container

**Arquitetura alvo:**
```
Servidor VPS
├── nginx (proxy reverso)
├── radio-rme/           ← Container da Rádio RME
│   ├── playout-core
│   └── icecast
├── radio-cliente2/      ← Container do Cliente 2
│   ├── playout-core
│   └── icecast
└── dashboard-admin/     ← Painel administrativo global
```

**Volumes separados por rádio:**
```yaml
# docker-compose.yml por rádio
volumes:
  - ./musicas_master:/app/storage/master:ro  # Biblioteca global (read-only, compartilhada)
  - ./rme_privado:/app/storage/private:rw    # Vinhetas/comerciais da rádio específica
```

### 5.2 — Dashboard administrativo multi-rádio

**O que criar:** Nova aplicação web separada (pode ser simples HTML + JS)

**Funcionalidades mínimas:**
- Lista de rádios com status (online/offline)
- Botão para iniciar/parar cada rádio
- Ver logs de cada rádio
- Criar nova rádio (provisionar container)

**Tecnologia sugerida:** FastAPI (Python) + HTML simples

### 5.3 — Sistema de autenticação multi-usuário

Cada rádio tem:
- Admin da rádio (gerencia tudo)
- Operador (pode controlar o player, não gerencia configurações)
- Só leitura (pode ver o que está tocando, não controla)

**Implementação sugerida:** JWT tokens + tabela de usuários por rádio em SQLite

### 5.4 — Biblioteca musical compartilhada

Músicas populares (que todas as rádios usam) ficam em um volume compartilhado read-only. Cada rádio só sobe suas vinhetas e comerciais (volume privado menor).

**Economia:** Em vez de 50GB de músicas por rádio, tem-se 50GB total compartilhados + ~500MB privados por rádio.

### 5.5 — Modelo de negócio sugerido

| Plano | O que inclui | Preço sugerido |
|-------|-------------|---------------|
| **Básico** | 1 rádio, 128kbps, sem locutor remoto | R$ 79/mês |
| **Profissional** | 1 rádio, 256kbps, locutor remoto, painel web | R$ 149/mês |
| **Enterprise** | Múltiplas rádios, CDN, suporte | Negociar |

**Custos do servidor por rádio (estimativa):**
- VPS para 5 rádios: ~R$ 200/mês
- Custo por rádio: ~R$ 40/mês
- Margem no plano básico (R$ 79 - R$ 40 = R$ 39): ~50% de margem

---

## ⚡ Quadro Resumo: O que fazer primeiro

```
HOJE → AMANHÃ → 2 SEMANAS → 1 MÊS → 3 MESES
  │         │           │          │         │
  ▼         ▼           ▼          ▼         ▼
Corrigir  Testar     Adicionar  Deploy    Streaming
 bugs     painel     auth no    no VPS    ao vivo +
restantes  web no    painel     Linux     SaaS
          celular    web
```

## 📋 Checklist Geral de Prioridades

### Imediato (esta semana)
- [ ] Rodar `main_headless.py` e testar no celular
- [ ] Verificar que cada controle do painel web funciona
- [ ] Rodar `pytest tests/unit/ -v` e corrigir falhas

### Curto prazo (1–2 semanas)
- [ ] Adicionar token de autenticação ao Socket.IO
- [ ] Testar o Docker localmente com `docker-compose up`
- [ ] Resolver o problema do áudio VLC headless no Linux

### Médio prazo (1–2 meses)
- [ ] Contratar VPS e subir o servidor
- [ ] Configurar domínio + HTTPS
- [ ] Colocar o streaming Icecast funcionando

### Longo prazo (3–6 meses)
- [ ] Dashboard multi-rádio
- [ ] Sistema de usuários e permissões
- [ ] Primeiro cliente pagante externo
