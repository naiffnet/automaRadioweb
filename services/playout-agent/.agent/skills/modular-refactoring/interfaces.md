# Interfaces entre Módulos

## Princípio: Comunicação Desacoplada

Módulos NÃO importam diretamente uns dos outros. Comunicação ocorre via:

1. **Signals/Slots** (PyQt6) - Para eventos
2. **AppContext** - Para acesso a serviços
3. **EventBus** - Para mensagens broadcast

---

## AppContext (Contexto da Aplicação)

```python
from typing import Dict, Any, Callable
from PyQt6.QtCore import QObject

class AppContext(QObject):
    """Contexto central compartilhado entre módulos."""
    
    def __init__(self):
        super().__init__()
        self._modules: Dict[str, Any] = {}
        self._services: Dict[str, Callable] = {}
    
    def register_module(self, module) -> None:
        """Registra um módulo no contexto."""
        self._modules[module.name] = module
        # Expõe serviços do módulo
        for name, func in module.get_services().items():
            self._services[f"{module.name}.{name}"] = func
    
    def get_service(self, service_path: str) -> Callable:
        """Obtém um serviço registrado.
        
        Exemplo: context.get_service("news.get_news")
        """
        return self._services.get(service_path)
    
    def invoke(self, service_path: str, *args, **kwargs):
        """Invoca um serviço com argumentos."""
        service = self.get_service(service_path)
        if service:
            return service(*args, **kwargs)
        raise ValueError(f"Serviço não encontrado: {service_path}")
```

---

## Protocols (Contratos)

```python
from typing import Protocol, runtime_checkable

@runtime_checkable
class AudioProvider(Protocol):
    """Contrato para qualquer módulo que forneça áudio."""
    
    def get_audio_path(self) -> str: ...
    def get_duration_ms(self) -> int: ...

@runtime_checkable
class ContentProvider(Protocol):
    """Contrato para módulos que fornecem conteúdo textual."""
    
    def get_content(self) -> str: ...
    def get_title(self) -> str: ...
```

---

## Comunicação via Signals

```python
# No módulo News
class NewsModule(QObject):
    newsReady = pyqtSignal(str, str)  # (title, audio_path)

# No módulo Core (que consome)
def _connect_modules(self):
    news = self.context.get_module("news")
    news.newsReady.connect(self._on_news_ready)
```

---

## EventBus (Opcional - Para Broadcast)

```python
class EventBus(QObject):
    """Bus de eventos para comunicação broadcast."""
    
    _instance = None
    event = pyqtSignal(str, object)  # (event_name, data)
    
    @classmethod
    def get(cls):
        if cls._instance is None:
            cls._instance = EventBus()
        return cls._instance
    
    def emit_event(self, name: str, data=None):
        self.event.emit(name, data)

# Uso:
# EventBus.get().emit_event("news.updated", {"count": 10})
# EventBus.get().event.connect(self._on_global_event)
```
