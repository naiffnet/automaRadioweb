# MediaPlayout v2.0 - Referência Técnica e de Replicação

> **Última atualização:** 2026-02-02
> **Versão:** 2.0 QML Edition (AI Radio)
> **Objetivo:** Guia completo de arquitetura, tecnologias e implementação para replicação 1:1.

---

## 📋 Sumário

1. [Pilha de Tecnologias](#1-pilha-de-tecnologias)
2. [Arquitetura do Sistema](#2-arquitetura-do-sistema)
3. [Guia de Replicação (Setup)](#3-guia-de-replicação-setup)
4. [Estrutura de Diretórios](#4-estrutura-de-diretórios)
5. [Backend: O "Coração" (Python)](#5-backend-o-coração-python)
6. [Interface: O "Corpo" (QML)](#6-interface-o-corpo-qml)
7. [Módulos de IA e Automação](#7-módulos-de-ia-e-automação)
8. [Engine de Áudio (VLC & DSP)](#8-engine-de-áudio-vlc--dsp)
9. [Propriedades, Slots e Sinais](#9-propriedades-slots-e-sinais)

---

## 1. Pilha de Tecnologias

Para replicar este app, as seguintes tecnologias devem ser utilizadas exatamente:

| Componente | Tecnologia | Versão | Observação |
|------------|------------|---------|------------|
| **Linguagem** | Python | 3.13+ | Base de toda a lógica. |
| **Framework GUI** | PyQt6 | 6.6.0 | Gerencia a janela e a ponte QML. |
| **Interface** | Qt Quick / QML | 2.15+ | Renderização fluida e moderna. |
| **Motor Áudio** | libVLC | 3.0+ | Requer VLC 64-bit instalado no SO. |
| **TTS (Voz)** | Piper TTS | 1.3.0 | Síntese de voz neural offline. |
| **Processamento** | FFmpeg | - | Opcional para normalização avançada. |

---

## 2. Arquitetura do Sistema

O app segue o padrão **MVVM (Model-View-ViewModel)** adaptado para Python/QML:

- **VIEW (QML)**: Interface puramente declarativa. Não contém lógica de negócio, apenas chama slots do Python e reage a sinais.
- **VIEWMODEL (Backend.py)**: A ponte. Expõe propriedades (`pyqtProperty`), métodos (`pyqtSlot`) e gerencia os dados para a UI.
- **MODEL (Controllers/Services)**: Lógica pura. `AudioEngine`, `SchedulerService`, `NewsCacheService`.

---

## 3. Guia de Replicação (Setup)

### Passo 1: Ambiente Python
```powershell
python -m venv venv
.\venv\Scripts\activate
pip install PyQt6==6.6.0 python-vlc==3.0.21203 piper-tts==1.3.0 pydub mutagen
```

### Passo 2: Dependências Externas
1. Instale o **VLC Media Player 64-bit**. Sem ele, o sistema de áudio não inicializa.
2. Certifique-se de que o diretório `data/` existe (criado automaticamente no startup).

### Passo 3: Inicialização (`main_qml.py`)
O arquivo de entrada deve:
1. Instanciar `Backend()`.
2. Registrar o backend no contexto QML: `engine.rootContext().setContextProperty("Backend", backend)`.
3. Adicionar caminhos de importação: `engine.addImportPath("src/qml")`.

---

## 4. Estrutura de Diretórios

```
PLAYOUT IA/
├── main_qml.py            # Orquestrador de inicialização
├── src/
│   ├── backend/           # Lógica PyQt6
│   │   ├── controllers/   # PlaylistManager, PlayerController
│   │   └── services/      # Scheduler, NewsCache (Cuidado: usar RLock)
│   ├── ai/                # Módulos de Síntese
│   │   ├── voice_engine.py # Core do Piper TTS
│   │   └── modules/       # Narradores (News, Weather, etc)
│   ├── player/            # Audio Engine (VLC wrapper)
│   │   └── engine.py      # DSP, EQ de 16 bandas, Compressor
│   └── qml/               # Interface Declarativa
│       ├── Main.qml       # Janela e Loader
│       ├── Theme.qml      # Singleton de cores (Obsidian/Cyber/Nuclear)
│       └── components/    # Header, Playlist, NewsTab, SidePanel
```

---

## 5. Backend: O "Coração" (Python)

### Gerenciamento de Concorrência
O componente crítico é o `NewsCacheService`. Para evitar deadlocks durante a síntese assíncrona, utilize:
```python
import threading
self.lock = threading.RLock() # Reentrante para evitar travamentos em buscas encadeadas
```

### Roteamento de Áudio Inteligente
O sistema utiliza categorias para decidir onde o áudio deve tocar:
- `news_manual`: Roteado para o **OverlayPlayer** (mantém a música de fundo).
- `announcement`: Roteado para o **MainPlayer** (usa crossfade ou pausa a música).

---

## 6. Interface: O "Corpo" (QML)

### Sincronização de Dados
A UI utiliza `Connections` e `ListModel` para se manter atualizada:
```qml
Connections {
    target: Backend
    function onPlaylistChanged() { refreshPlaylist() }
}
```

### Layout Responsivo
Utiliza `SplitView` para permitir que o usuário redimensione o explorador e a playlist, e `StackLayout` para alternar entre Playlist e aba de Notícias.

---

## 7. Módulos de IA e Automação

### News Hour (Scraping Profissional)
O sistema busca notícias via `BeautifulSoup` ou APIs regionais (Brasil 61).
- **Processamento**: O texto é limpo, abreviações são expandidas para o TTS, e o conteúdo é limitado a 1500 caracteres para manter a agilidade.

### Voice Engine (Piper)
A síntese ocorre em um **subprocesso separado** (`piper_subprocess.py`). Isso é vital para que um erro no driver de áudio ou na ONNX Runtime não derrube a interface gráfica.

---

## 8. Engine de Áudio (VLC & DSP)

O app não apenas toca arquivos, ele processa o som:
- **EQ 16 Bandas**: Implementado via `audio-filter=equalizer` do VLC.
- **Compressor Dinâmico**: Mantém o volume constante entre uma música alta e uma locução baixa.
- **Normalização**: Calculada via `pydub` (RMS) e aplicada via ganho de hardware no VLC.

---

## 9. Propriedades, Slots e Sinais

Para uma replicação funcional, estas interfaces são obrigatórias:

### Propriedades (Reactive Binding)
- `isPlaying`: Reflete o estado do motor VLC.
- `newsProgress`: (`0.0 - 1.0`) Vinculado ao player de overlay.

### Slots (Comandos UI → Python)
- `playOverlayFile(path)`: Dispara áudio paralelo + News Bed automática.
- `setVolume(int)`: Ajusta logaritmicamente o volume da libVLC.

### Sinais (Eventos Python → UI)
- `overlayTTSReady(path, category)`: Notifica que o arquivo de voz está pronto para ser reproduzido.

---
*Este documento contém todo o conhecimento técnico acumulado para a reconstrução integral do MediaPlayout v2.0.*
