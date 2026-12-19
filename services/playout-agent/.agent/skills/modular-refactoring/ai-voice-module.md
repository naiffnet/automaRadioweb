# Módulo AI Voice

> Locução por inteligência artificial: TTS, anúncios, previsão do tempo.

## Responsabilidades

- Síntese de voz (TTS) - Piper/Kokoro
- Anúncio de músicas
- Previsão do tempo
- Fatos históricos
- Blocos de música
- Cache de áudios TTS

## Código a Migrar

| Arquivo Original | Destino no Módulo |
|------------------|-------------------|
| `src/ai/voice_engine.py` | `modules/ai_voice/engine.py` |
| `src/ai/piper_*.py` | `modules/ai_voice/backends/piper.py` |
| `src/ai/kokoro_*.py` | `modules/ai_voice/backends/kokoro.py` |
| `src/ai/cache_manager.py` | `modules/ai_voice/cache.py` |
| `src/ai/modules/song_announcer.py` | `modules/ai_voice/announcers/song.py` |
| `src/ai/modules/weather_forecast.py` | `modules/ai_voice/announcers/weather.py` |
| `src/ai/modules/history_narrator.py` | `modules/ai_voice/announcers/history.py` |
| `src/ai/modules/news_hour.py` | `modules/ai_voice/announcers/news.py` |
| `src/ai/modules/music_block.py` | `modules/ai_voice/announcers/music_block.py` |

## Estrutura Proposta

```
modules/ai_voice/
├── __init__.py
├── module.py
├── engine.py               # Motor TTS principal
├── cache.py                # Cache de áudios
├── backends/
│   ├── __init__.py
│   ├── base_backend.py     # Interface TTS
│   ├── piper.py            # Backend Piper
│   └── kokoro.py           # Backend Kokoro
├── announcers/
│   ├── __init__.py
│   ├── base_announcer.py   # Interface Announcer
│   ├── song.py             # Anúncio de músicas
│   ├── weather.py          # Previsão do tempo
│   ├── history.py          # Fatos históricos
│   ├── news.py             # Boletim de notícias
│   └── music_block.py      # Bloco musical
├── filters/
│   └── text_normalizer.py
└── tests/
    ├── test_engine.py
    └── test_announcers.py
```

## Signals Expostos

```python
class AIVoiceModule(QObject):
    synthesisComplete = pyqtSignal(str, str)  # path, category
    synthesisStarted = pyqtSignal(str)        # category
    synthesisError = pyqtSignal(str)          # error message
```

## Serviços Expostos

```python
def get_services(self):
    return {
        "synthesize": self._engine.synthesize,
        "announce_song": self._announcers["song"].generate,
        "announce_weather": self._announcers["weather"].generate,
        "announce_history": self._announcers["history"].generate,
        "generate_news_bulletin": self._announcers["news"].generate,
        "get_cached_audio": self._cache.get,
    }
```

## Dependências

- **Piper TTS** (modelo local)
- **Kokoro TTS** (modelo alternativo)
- **PyQt6** (signals)
- **Google Gemini API** (geração de texto)

## Não Pertence ao AI Voice

- Reprodução de áudio → Core Module
- Conteúdo das notícias → News Module
- Agendamento de locuções → Scheduler Module
