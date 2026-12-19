# Módulo News

> Gerenciamento completo de notícias: scraping, cache, processamento.

## Responsabilidades

- Scraping de fontes RSS (G1, EBC, Câmara, etc.)
- Cache inteligente de notícias
- Detecção de categorias/regiões
- Normalização de texto para TTS
- Gerenciamento de thumbnails
- API para consulta de notícias

## Código a Migrar

| Arquivo Original | Destino no Módulo |
|------------------|-------------------|
| `src/ai/services/news_cache_service.py` | `modules/news/services/cache_service.py` |
| (parte de) `src/backend/news/*` | `modules/news/` |
| `NewsTab.qml` | `modules/news/ui/NewsTab.qml` |

## Estrutura Proposta

```
modules/news/
├── __init__.py
├── module.py
├── services/
│   ├── __init__.py
│   ├── cache_service.py      # Cache principal
│   ├── scraper_service.py    # Raspagem RSS
│   └── normalizer.py         # Normalização TTS
├── scrapers/                 # Um arquivo por fonte
│   ├── __init__.py
│   ├── g1_scraper.py
│   ├── ebc_scraper.py
│   ├── camara_scraper.py
│   └── base_scraper.py       # Classe base
├── models/
│   ├── __init__.py
│   └── news_item.py          # Dataclass de notícia
├── ui/
│   ├── NewsTab.qml
│   ├── NewsCard.qml
│   └── NewsFilters.qml
└── tests/
    ├── test_cache.py
    └── test_scrapers.py
```

## Signals Expostos

```python
class NewsModule(QObject):
    newsUpdated = pyqtSignal()
    updateStarted = pyqtSignal()
    updateFinished = pyqtSignal()
    cacheCleared = pyqtSignal()
```

## Serviços Expostos

```python
def get_services(self):
    return {
        "get_news": self._cache.get_news_for_bulletin,
        "get_all_news": self._cache.get_all_news,
        "update_cache": self._cache.update_cache,
        "delete_news": self._cache.delete_news,
        "get_by_category": self._cache.get_by_category,
        "mark_as_read": self._cache.mark_as_read,
    }
```

## Dependências

- **feedparser** (RSS parsing)
- **requests** (HTTP)
- **beautifulsoup4** (HTML scraping)
- **PyQt6** (signals)

## Não Pertence ao News

- Síntese de voz (TTS) → AI Voice Module
- Trilhas de fundo para notícias → Core Module
- Agendamento de boletins → Scheduler Module
