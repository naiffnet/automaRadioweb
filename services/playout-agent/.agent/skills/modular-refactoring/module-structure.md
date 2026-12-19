# Estrutura de Módulo

## Anatomia Completa

```
módulos/<nome_modulo>/
├── __init__.py           # OBRIGATÓRIO: Exports + metadata
├── module.py             # OBRIGATÓRIO: Implementa ModuleProtocol
├── services/             # Serviços internos (não expostos)
│   ├── __init__.py
│   └── *.py
├── models/               # Modelos de dados (dataclasses/Pydantic)
│   ├── __init__.py
│   └── *.py
├── ui/                   # Componentes QML (opcional)
│   └── *.qml
├── resources/            # Assets (ícones, sons) - opcional
│   └── *.png
└── tests/                # Testes do módulo
    └── test_*.py
```

## Arquivo `module.py` Template

```python
from typing import TYPE_CHECKING
from PyQt6.QtCore import QObject, pyqtSignal

if TYPE_CHECKING:
    from core.context import AppContext

class NewsModule(QObject):
    """Módulo de Notícias para MediaPlayout."""
    
    # Signals para comunicação com outros módulos
    newsUpdated = pyqtSignal()
    cacheCleared = pyqtSignal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._context = None
        self._services = {}
    
    @property
    def name(self) -> str:
        return "news"
    
    @property
    def version(self) -> str:
        return "1.0.0"
    
    def initialize(self, context: "AppContext") -> None:
        """Inicialização com contexto da aplicação."""
        self._context = context
        # Inicializa serviços internos
        from .services import CacheService, ScraperService
        self._services["cache"] = CacheService()
        self._services["scraper"] = ScraperService()
    
    def shutdown(self) -> None:
        """Liberação de recursos."""
        for service in self._services.values():
            if hasattr(service, "stop"):
                service.stop()
    
    def get_services(self) -> dict:
        """Serviços expostos para outros módulos."""
        return {
            "get_news": self._services["cache"].get_news,
            "update_cache": self._services["cache"].update,
        }
```

## Regras de `__init__.py`

```python
"""
Módulo: <Nome>
Versão: X.Y.Z
Descrição: <Descrição curta>
Dependências: core (obrigatório)
"""

from .module import <NomeModule>

__all__ = ["<NomeModule>"]
__version__ = "X.Y.Z"
__author__ = "MediaPlayout Team"
```

## Convenções de Nomenclatura

| Tipo | Convenção | Exemplo |
|------|-----------|---------|
| Pasta módulo | snake_case | `ai_voice`, `news` |
| Classe Module | PascalCase + "Module" | `NewsModule` |
| Serviços | PascalCase + "Service" | `CacheService` |
| Arquivos QML | PascalCase | `NewsCard.qml` |
| Testes | test_<arquivo>.py | `test_cache.py` |
