# 📻 Manual do Usuário - MediaPlayout v2.0

## Sistema Profissional de Automação de Rádio com Inteligência Artificial

---

# 📖 Índice

1. [Introdução](#introdução)
2. [Primeiros Passos](#primeiros-passos)
3. [Interface Principal](#interface-principal)
4. [Player de Áudio](#player-de-áudio)
5. [Playlist e Biblioteca](#playlist-e-biblioteca)
6. [Locução Automática (IA)](#locução-automática-ia)
7. [Notícias Automatizadas](#notícias-automatizadas)
8. [Previsão do Tempo](#previsão-do-tempo)
9. [Processamento de Áudio](#processamento-de-áudio)
10. [Agendamento de Eventos](#agendamento-de-eventos)
11. [Configurações](#configurações)
12. [FAQ - Perguntas Frequentes](#faq---perguntas-frequentes)

---

# Introdução

## O que é o MediaPlayout?

O **MediaPlayout** é um sistema completo de automação de rádio que combina:

- 🎵 **Player de áudio profissional** com suporte a múltiplos formatos
- 🤖 **Inteligência Artificial** para locução automática
- 📰 **Busca automatizada de notícias** de portais brasileiros
- 🌤️ **Previsão do tempo** em tempo real
- 📅 **Agendamento de eventos** com Hard/Soft Start
- 🎛️ **Processamento de áudio profissional** (EQ, Compressor, Spatial)

## Para quem é este software?

- Rádios comunitárias e web rádios
- DJs e produtores de áudio
- Estúdios de gravação
- Qualquer pessoa que precise automatizar reprodução de áudio

---

# Primeiros Passos

## Requisitos do Sistema

| Componente | Mínimo | Recomendado |
|------------|--------|-------------|
| Sistema Operacional | Windows 10 | Windows 11 |
| RAM | 4 GB | 8 GB |
| Processador | Dual Core | Quad Core |
| Espaço em Disco | 500 MB | 2 GB |
| Python | 3.10+ | 3.13+ |

## Dependências Necessárias

O MediaPlayout utiliza as seguintes tecnologias:

- **VLC Media Player** - Motor de reprodução de áudio
- **PyQt6** - Interface gráfica
- **Piper TTS** - Síntese de voz offline

## Iniciando o MediaPlayout

1. Navegue até a pasta do programa
2. Execute: `python main_qml.py`
3. Aguarde a tela de splash carregar
4. A interface principal será exibida

---

# Interface Principal

## Visão Geral

A interface do MediaPlayout é dividida em áreas funcionais:

```
┌─────────────────────────────────────────────────────┐
│  📋 Menu Bar (Arquivo, Visualizar, Ajuda)          │
├─────────────────────────────────────────────────────┤
│  🎵 Header (Player Principal)                       │
│  ├── Controles de reprodução (Play/Pause/Stop)     │
│  ├── Barra de progresso                            │
│  ├── Informações da faixa atual                    │
│  └── Controle de volume                            │
├─────────────────────────────────────────────────────┤
│  📋 Playlist │ 📰 Notícias      │  🎛️ SidePanel   │
│              │                   │  ├── Explorer   │
│  Lista de    │  Boletins de     │  ├── Cartridge  │
│  músicas     │  notícias        │  ├── Eventos    │
│              │                   │  └── Biblioteca │
├─────────────────────────────────────────────────────┤
│  📊 Status Bar (Status do sistema)                  │
└─────────────────────────────────────────────────────┘
```

## Componentes Principais

### 1. Header (Cabeçalho)

O Header exibe informações da faixa atual e controles principais:

| Elemento | Função |
|----------|--------|
| ▶️ Play | Inicia reprodução |
| ⏸️ Pause | Pausa reprodução |
| ⏹️ Stop | Para completamente |
| ⏮️ Anterior | Faixa anterior |
| ⏭️ Próxima | Próxima faixa |
| 🔊 Volume | Ajusta volume master |
| 📊 VU Meter | Mostra níveis de áudio |

### 2. Tabs de Navegação

- **📋 Playlist** - Lista de músicas para reprodução
- **📰 Notícias** - Painel de notícias automatizadas

### 3. SidePanel (Painel Lateral)

Contém abas auxiliares:

| Aba | Descrição |
|-----|-----------|
| 📁 Explorer | Navegação de arquivos do disco |
| 🎹 Cartridge | 8 slots para vinhetas rápidas |
| 📅 Eventos | Agendamento de programação |
| 📚 Biblioteca | Acesso rápido à pasta master |

---

# Player de Áudio

## Formatos Suportados

O MediaPlayout reproduz diversos formatos:

- **Áudio**: MP3, WAV, FLAC, OGG, AAC, M4A, WMA
- **Vídeo**: MP4, AVI, MKV, MOV (apenas áudio ou com vídeo)

## Controles de Reprodução

### Play/Pause/Stop

```
▶️ Play   → Inicia ou retoma reprodução
⏸️ Pause  → Pausa mantendo posição atual
⏹️ Stop   → Para e volta ao início
```

### Navegação

```
⏮️ Anterior  → Volta para faixa anterior
⏭️ Próxima   → Avança para próxima faixa
🔀 Shuffle   → Ativa modo aleatório
🔁 Repeat    → Ativa repetição
```

### Barra de Progresso

- **Clique simples**: Pula para posição específica
- **Arrasta**: Navega na timeline
- **Exibe**: Tempo atual / Tempo total

## Modos de Transição

### Fade In/Out

O sistema suporta transições suaves entre faixas:

| Configuração | Descrição |
|--------------|-----------|
| Fade In | Volume aumenta gradualmente no início |
| Fade Out | Volume diminui gradualmente no final |
| Duração | Configurável de 0 a 5000ms |

**Como configurar:**
1. Acesse Configurações → Áudio
2. Ajuste "Fade In" e "Fade Out" em milissegundos
3. Valores típicos: 500-2000ms

## Overlay (Carimbo)

O sistema de Overlay permite tocar áudio sobre a música principal:

**Uso típico:**
- Vinhetas da rádio
- Hora certa
- Anúncios rápidos

**Como usar:**
1. Clique no botão de Overlay no Header
2. Selecione o arquivo de áudio
3. O áudio tocará sobre a música atual

## Trilha de Fundo (Bed)

Ideal para locuções e notícias:

- Música de fundo em volume baixo
- Mantém enquanto locução toca
- Pode ser ativada automaticamente durante notícias

---

# Playlist e Biblioteca

## Gerenciando a Playlist

### Adicionar Músicas

**Método 1 - Arrastar e Soltar:**
1. Abra o Windows Explorer
2. Selecione os arquivos de áudio
3. Arraste para a área da Playlist

**Método 2 - Menu Arquivo:**
1. Clique em Arquivo → Abrir Pasta
2. Selecione a pasta com músicas
3. Todos os arquivos da pasta serão adicionados

**Método 3 - Explorer Lateral:**
1. Navegue pelo SidePanel → Explorer
2. Clique duplo em arquivos para adicionar

### Organizar Playlist

| Ação | Como Fazer |
|------|------------|
| Mover item | Arraste para nova posição |
| Remover item | Clique direito → Remover |
| Limpar tudo | Menu → Limpar Playlist |

### Salvar/Carregar Playlist

**Salvar:**
1. Arquivo → Salvar Playlist
2. Escolha nome e local
3. Formato: `.json`

**Carregar:**
1. Arquivo → Carregar Playlist
2. Selecione arquivo `.json`

## Pasta Master (Biblioteca)

A pasta Master é o diretório principal de mídia:

**Configurar:**
1. Configurações → Explorador
2. Defina "Pasta Master"
3. Esta pasta aparecerá na aba Biblioteca do SidePanel

---

# Locução Automática (IA)

## Visão Geral

O MediaPlayout possui um sistema de locução automática usando:

- **Piper TTS** - Síntese de voz offline de alta qualidade
- **Templates dinâmicos** - Variações naturais nas frases
- **Múltiplas vozes** - Diferentes locutores disponíveis

## Anunciador de Músicas

### O que faz?

Gera locuções automáticas antes das músicas:

> "E agora, Roberto Carlos cantando Detalhes!"

### Configuração

1. Vá em Configurações → Rádio IA
2. Ative "Anunciador de Músicas"
3. Configure:

| Opção | Descrição |
|-------|-----------|
| Frequência | A cada X músicas (1-10) |
| Estilo | natural, formal, energetic, romantic, flashback |
| Voz | Voz do locutor virtual |

### Estilos Disponíveis

| Estilo | Exemplo |
|--------|---------|
| **Natural** | "Vem aí Roberto Carlos com Detalhes" |
| **Formal** | "A seguir, Roberto Carlos interpretando Detalhes" |
| **Energetic** | "Aumenta o som! Roberto Carlos chegando!" |
| **Romantic** | "Pra quem está apaixonado, Roberto Carlos..." |
| **Flashback** | "Direto do túnel do tempo, Roberto Carlos!" |

## Vozes Disponíveis

O sistema vem com vozes em português brasileiro:

- **locutor1** - Voz masculina padrão
- **locutora1** - Voz feminina padrão
- Mais vozes podem ser adicionadas via Piper

---

# Notícias Automatizadas

## Fontes de Notícias

O MediaPlayout busca notícias automaticamente de:

| Fonte | Categorias |
|-------|------------|
| **G1** | Geral, Política, Economia, Tecnologia, Esportes |
| **UOL** | Últimas notícias |
| **Folha** | Cotidiano, Poder, Mercado |
| **Brasil 61** | Notícias em áudio |
| **Google News** | Agregador |

## Painel de Notícias

### Acessando

1. Clique na aba **📰 Notícias** na interface principal
2. O painel exibirá notícias categorizadas

### Funcionalidades

| Recurso | Descrição |
|---------|-----------|
| 🔄 Atualizar | Busca novas notícias |
| 📋 Categorias | Filtra por categoria |
| 🎙️ Locução | Gera texto para leitura |
| 📤 Adicionar | Adiciona notícia na playlist |

## Boletim de Notícias

### O que é?

Um resumo das principais notícias formatado para leitura no ar:

```
"São 10 horas e estas são as principais notícias:
Economia brasileira cresce 2% no trimestre...
Confira mais informações ao longo do dia!"
```

### Configuração

1. Configurações → Notícias
2. Opções:

| Opção | Descrição |
|-------|-----------|
| Fontes ativas | Quais portais buscar |
| Máximo de notícias | Quantas incluir no boletim |
| Categorias | Quais categorias priorizar |
| Voz | Voz da leitura |

### Modos de Leitura

- **Títulos apenas** - Lê só os títulos
- **Completo** - Lê título + resumo
- **Deep Scrape** - Busca conteúdo completo do site

---

# Previsão do Tempo

## Configuração

1. Configurações → Notícias
2. Seção "Previsão do Tempo"
3. Configure:

| Opção | Descrição |
|-------|-----------|
| Cidade | Cidade para previsão |
| Intervalo | Frequência de atualização |

### Cidades Suportadas

O sistema tem cache de 30 cidades brasileiras:
- São Paulo, Rio de Janeiro, Brasília
- Belo Horizonte, Salvador, Fortaleza
- Curitiba, Recife, Porto Alegre, Manaus
- E muitas outras...

## API de Clima

O MediaPlayout usa o **Open-Meteo**:

- ✅ Gratuito (10.000 requisições/dia)
- ✅ Não requer API key
- ✅ Dados precisos e atualizados

## Formato da Locução

Exemplo de previsão gerada:

> "Previsão do tempo para São Paulo! 
> Agora são 25 graus, com céu parcialmente nublado.
> Máxima de 28 e mínima de 18 graus hoje.
> Umidade em 65%. Vento leve do Nordeste."

---

# Processamento de Áudio

## Equalizador

### O que é?

Ajusta frequências do áudio para melhorar a qualidade:

```
Bass ◀━━━━━●━━━━━▶ Treble
 60Hz                16kHz
```

### Bandas do Equalizador

O equalizador possui 10 bandas:

| Banda | Frequência | Função |
|-------|-----------|--------|
| 1 | 60 Hz | Graves profundos (sub-bass) |
| 2 | 170 Hz | Graves (bass) |
| 3 | 310 Hz | Médios-graves |
| 4 | 600 Hz | Médios |
| 5 | 1 kHz | Médios vocais |
| 6 | 3 kHz | Médios-agudos |
| 7 | 6 kHz | Presença |
| 8 | 12 kHz | Brilho |
| 9 | 14 kHz | Ar |
| 10 | 16 kHz | Ultra-agudos |

### Presets de EQ

O sistema vem com 15 presets prontos:

| Preset | Uso Recomendado |
|--------|-----------------|
| **Flat** | Neutro, sem alteração |
| **Rock** | Músicas de rock e pop |
| **Pop** | Músicas pop atuais |
| **Jazz** | Jazz e blues |
| **Classical** | Música clássica |
| **Bass Boost** | Realçar graves |
| **Treble Boost** | Realçar agudos |
| **Vocal** | Podcasts e locuções |
| **Loudness** | Compensação de volume baixo |
| **Radio** | Otimizado para transmissão |
| **Speech** | Fala clara |
| **Dance** | Música eletrônica |
| **R&B** | R&B e hip-hop |
| **Electronic** | Música eletrônica |
| **Heavy Metal** | Rock pesado |

### Modo Manual vs Automático

**Modo Automático:**
- Seleciona preset e aplica
- Ideal para uso rápido

**Modo Manual:**
- Ajusta cada banda individualmente
- Controle total sobre o som

## Compressor

### O que é?

Controla a dinâmica do áudio, reduzindo a diferença entre partes altas e baixas:

```
Sem compressão:    ▁▂▃█▇▁▂▃█
Com compressão:    ▃▄▅▆▆▃▄▅▆
```

### Parâmetros

| Parâmetro | Descrição | Faixa |
|-----------|-----------|-------|
| **Threshold** | Nível onde a compressão começa | -50 a 0 dB |
| **Ratio** | Intensidade da compressão | 1:1 a 20:1 |
| **Attack** | Velocidade de resposta | 1-500 ms |
| **Release** | Tempo de recuperação | 10-2000 ms |
| **Makeup Gain** | Ganho de compensação | -20 a +20 dB |

### Presets de Compressão

| Preset | Descrição |
|--------|-----------|
| **Off** | Desativado |
| **Gentle** | Compressão suave |
| **Broadcast** | Padrão para rádio |
| **Aggressive** | Compressão forte |
| **Limiter** | Limitação de picos |

## Spatial (Efeitos Espaciais)

### O que é?

Adiciona profundidade e ambiente ao áudio:

### Parâmetros

| Parâmetro | Descrição |
|-----------|-----------|
| **Width** | Largura estéreo (0 = mono, 2 = expandido) |
| **Room Size** | Tamanho da "sala" do reverb |
| **Wet Mix** | Quantidade de efeito |

### Quando usar?

- **Width > 1.0**: Para músicas que precisam de mais espaço
- **Room**: Para dar sensação de ambiente
- **Cuidado**: Muito efeito pode "sujar" o áudio

---

# Agendamento de Eventos

## O que é?

O sistema de agendamento permite programar ações automáticas:

- Trocar de playlist
- Tocar vinheta em horário específico
- Iniciar boletim de notícias
- Executar arquivo de áudio

## Tipos de Evento

### Hard Start

Interrompe o que estiver tocando e executa imediatamente.

**Uso:**
- Hora certa
- Boletins obrigatórios
- Início de programas

### Soft Start

Aguarda a faixa atual terminar antes de executar.

**Uso:**
- Transições suaves
- Vinhetas de identificação
- Mudanças de bloco

## Criando um Evento

1. SidePanel → **📅 Eventos**
2. Clique em **➕ Novo Evento**
3. Preencha:

| Campo | Descrição |
|-------|-----------|
| Nome | Identificação do evento |
| Horários | Lista de horários (HH:MM:SS) |
| Dias da Semana | Quais dias executar |
| Tipo | Hard Start ou Soft Start |
| Ação | Arquivo ou comando a executar |

## Exemplo Prático

**Evento: Hora Certa**
```
Nome: Hora Certa
Horários: 10:00:00, 11:00:00, 12:00:00, ...
Dias: Segunda a Sexta
Tipo: Hard Start
Ação: audio/vinhetas/hora_certa.mp3
```

---

# Configurações

## Acessando

Menu → Configurações ou atalho no Header

## Abas de Configuração

### 📁 Explorador

| Opção | Descrição |
|-------|-----------|
| Pasta Master | Diretório principal de mídia |
| Logo da Rádio | Imagem de logo (exibida no Header) |

### 📰 Notícias

| Opção | Descrição |
|-------|-----------|
| Fontes | G1, UOL, Folha, etc |
| Máximo | Quantas notícias por boletim |
| Cidade (Tempo) | Cidade para previsão |

### 🎛️ Áudio

| Opção | Descrição |
|-------|-----------|
| Modo | Automático ou Manual |
| Preset EQ | Preset de equalização |
| Fade In/Out | Duração das transições |

### ⏰ Scheduler

| Opção | Descrição |
|-------|-----------|
| Ativar | Liga/desliga agendador |
| Lista | Gerencia eventos |

### 🤖 Rádio IA

| Opção | Descrição |
|-------|-----------|
| Anunciador | Ativa/desativa locuções |
| Frequência | A cada X músicas |
| Estilo | Tipo de locução |
| Vozes | Configura vozes TTS |

### 🖥️ Geral

| Opção | Descrição |
|-------|-----------|
| Modo Startup | O que fazer ao iniciar |
| Delay | Atraso antes de iniciar |

### 🔌 Saídas

| Opção | Descrição |
|-------|-----------|
| Dispositivo Principal | Saída de áudio principal |
| Pré-escuta | Dispositivo para preview |

---

# FAQ - Perguntas Frequentes

## Instalação e Configuração

### ❓ O programa não abre, o que fazer?

**Verifique:**
1. Python 3.10+ está instalado
2. VLC Media Player está instalado
3. Execute no terminal para ver erros: `python main_qml.py`

### ❓ Como instalo as dependências?

```bash
pip install PyQt6 aiohttp feedparser
```

### ❓ A interface está muito pequena/grande

O MediaPlayout se adapta automaticamente. Para forçar um tamanho:
- Redimensione a janela arrastando as bordas

---

## Uso Diário

### ❓ Como faço para a rádio tocar 24 horas?

1. Configure uma playlist grande
2. Ative modo **Repeat All**
3. (Opcional) Configure eventos para variar a programação

### ❓ As locuções estão repetitivas

O sistema usa templates dinâmicos, mas você pode:
1. Adicionar mais templates em `data/templates/announcer/styles.json`
2. Alternar entre estilos diferentes ao longo do dia

### ❓ Como adiciono uma nova voz?

1. Baixe um modelo Piper para português
2. Coloque na pasta `data/voices/`
3. A voz aparecerá automaticamente nas opções

---

## Áudio e Qualidade

### ❓ O áudio está distorcendo

**Soluções:**
1. Reduza o Preamp do equalizador
2. Diminua o Makeup Gain do compressor
3. Use preset "Flat" para resetar

### ❓ Qual preset de EQ usar para rádio?

Recomendamos o preset **Radio**:
- Otimizado para transmissão FM/Web
- Realça presença vocal
- Mantém clareza

### ❓ O volume entre músicas é muito diferente

Ative o compressor com preset **Broadcast**:
- Normaliza volumes automaticamente
- Padrão profissional de rádio

---

## Notícias e Previsão do Tempo

### ❓ As notícias não estão carregando

**Verifique:**
1. Conexão com internet
2. Fontes ativas nas configurações
3. Clique em 🔄 Atualizar no painel de notícias

### ❓ A previsão do tempo está errada

1. Verifique se a cidade está correta nas configurações
2. O cache atualiza a cada 5 minutos
3. Clique em atualizar para forçar nova busca

### ❓ Como mudo a cidade do tempo?

Configurações → Notícias → Cidade

---

## Agendamento

### ❓ Meu evento não executou

**Verifique:**
1. O Scheduler está ativado (Configurações → Scheduler)
2. O evento está habilitado (toggle verde)
3. O dia da semana está marcado
4. O arquivo/caminho existe

### ❓ Qual a diferença entre Hard e Soft Start?

| Tipo | Comportamento |
|------|---------------|
| Hard Start | Interrompe imediatamente |
| Soft Start | Espera música acabar |

---

## Dicas e Truques

### 💡 Atalhos úteis

| Atalho | Ação |
|--------|------|
| Espaço | Play/Pause |
| Ctrl+O | Abrir pasta |
| Ctrl+S | Salvar playlist |
| Esc | Fechar popup |

### 💡 Performance

- Mantenha playlists com menos de 1000 itens para melhor performance
- Use arquivos MP3 ao invés de FLAC para economia de memória
- Feche o painel de news quando não estiver usando

### 💡 Backup

Faça backup regular de:
- `data/settings.json` - Suas configurações
- `data/events.json` - Eventos agendados
- Suas playlists salvas (`.json`)

---

# Suporte

## Logs do Sistema

Os logs são exibidos no console durante execução. Para diagnóstico:

```bash
python main_qml.py 2>&1 | tee log.txt
```

## Versão

MediaPlayout v2.0 (QML Version)

---

*Manual criado em 03/02/2026*
