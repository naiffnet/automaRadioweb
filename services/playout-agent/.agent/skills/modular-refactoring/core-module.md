# Módulo Core

> O coração do MediaPlayout. Sem ele, nada funciona.

## Responsabilidades

- Reprodução de áudio/vídeo (Player Principal)
- Processamento DSP (Equalização, Normalização)
- Overlay Player (Carimbos, Vinhetas)
- Bed Player (Trilhas de Fundo)
- Prelisten (Pré-escuta)
- Gerenciamento de Playlist

## Código a Migrar

| Arquivo Original | Destino no Módulo |
|------------------|-------------------|
| `src/player/engine.py` | `modules/core/players/main_player.py` |
| `src/player/processing/*` | `modules/core/processing/` |
| `src/audio/engineer.py` | `modules/core/audio_engineer.py` |
| `src/backend/controllers/playlist_manager.py` | `modules/core/playlist.py` |

## Estrutura Proposta

```
modules/core/
├── __init__.py
├── module.py
├── players/
│   ├── __init__.py
│   ├── main_player.py
│   ├── overlay_player.py
│   ├── bed_player.py
│   └── prelisten_player.py
├── processing/
│   ├── __init__.py
│   ├── equalizer.py
│   ├── normalizer.py
│   └── compressor.py
├── playlist.py
├── audio_engineer.py
└── tests/
    └── test_players.py
```

## Signals Expostos

```python
class CoreModule(QObject):
    # Eventos de reprodução
    trackStarted = pyqtSignal(str)    # path
    trackEnded = pyqtSignal()
    positionChanged = pyqtSignal(int) # ms
    
    # Eventos de overlay
    overlayStarted = pyqtSignal(str)
    overlayEnded = pyqtSignal()
    
    # Eventos de bed
    bedStarted = pyqtSignal()
    bedEnded = pyqtSignal()
```

## Serviços Expostos

```python
def get_services(self):
    return {
        "play": self.player.play,
        "pause": self.player.pause,
        "stop": self.player.stop,
        "load": self.player.load,
        "seek": self.player.seek,
        "play_overlay": self.overlay.play,
        "play_bed": self.bed.play,
        "get_position": self.player.get_position,
        "get_duration": self.player.get_duration,
    }
```

## Dependências

- **VLC** (via python-vlc)
- **Miniaudio** (para overlays leves)
- **PyDub** (para análise de áudio)
- **PyQt6** (signals/slots)

## Não Pertence ao Core

- TTS/Voice Engine → AI Voice Module
- Notícias → News Module
- Agendamento → Scheduler Module
