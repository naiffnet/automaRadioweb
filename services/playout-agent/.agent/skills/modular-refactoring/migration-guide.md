# Guia de Migração

## Fluxo de Refatoração em 7 Passos

### 1. Auditoria do Código Existente

- Identificar arquivo(s) a migrar
- Listar funções/classes a mover
- Mapear dependências (imports)
- Documentar em checklist

### 2. Criar Estrutura do Módulo

```bash
# Exemplo para módulo "news"
mkdir -p src/modules/news/services
mkdir -p src/modules/news/models
mkdir -p src/modules/news/ui
mkdir -p src/modules/news/tests
touch src/modules/news/__init__.py
touch src/modules/news/module.py
```

### 3. Migrar Código

1. Copiar classes/funções relevantes
2. Remover dependências externas não-core
3. Substituir imports absolutos por relativos
4. Testar imports isoladamente

### 4. Implementar ModuleProtocol

Garantir que `module.py` implemente:
- `name` property
- `version` property
- `initialize(context)`
- `shutdown()`
- `get_services()`

### 5. Ajustar Imports no Backend

```python
# ANTES (direto)
from src.ai.services.news_cache_service import NewsCacheService

# DEPOIS (via módulo)
news_module = context.get_module("news")
news_service = news_module.get_services()["cache"]
```

### 6. Testar Módulo Isoladamente

```bash
python -m pytest src/modules/news/tests/ -v
```

### 7. Integrar no Main

```python
# main_qml.py ou backend.py
from src.modules.news import NewsModule
from src.modules.core import CoreModule

context = AppContext()
context.register_module(CoreModule())
context.register_module(NewsModule())

for module in context._modules.values():
    module.initialize(context)
```

---

## Checklist de Migração por Módulo

### Módulo Core
- [ ] `AudioEngine` (player principal)
- [ ] `AudioEngineer` (processamento DSP)
- [ ] `PlaylistManager` (controle de fila)
- [ ] Signals base (track_ended, etc.)

### Módulo News
- [ ] `NewsCacheService`
- [ ] Scrapers (G1, EBC, etc.)
- [ ] Normalização TTS de notícias
- [ ] UI: NewsTab.qml

### Módulo AI Voice
- [ ] `VoiceEngine`
- [ ] `SongAnnouncer`
- [ ] `WeatherForecast`
- [ ] `NewsHour`
- [ ] `HistoryNarrator`
- [ ] Piper/Kokoro backends

### Módulo Scheduler
- [ ] `SchedulerService`
- [ ] Modelo de eventos
- [ ] UI: EventsTab.qml

---

## Erros Comuns a Evitar

| Erro | Solução |
|------|---------|
| Circular imports | Usar TYPE_CHECKING + forward references |
| Módulo depende de UI | Inverter: UI depende de módulo |
| Import direto entre módulos | Usar AppContext |
| Código morto após migração | Remover do local original |
