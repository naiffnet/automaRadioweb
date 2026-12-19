---
name: modular-refactoring
description: Guia para modularização do MediaPlayout em módulos de negócio (Core, Notícias, Locução IA). Define estrutura, interfaces e ciclo de vida de módulos.
allowed-tools: Read, Write, Edit, Glob, Grep, Bash
---

# Modular Refactoring - Arquitetura de Módulos MediaPlayout

> "Cada módulo deve poder existir como um produto independente."

## 🎯 Regra de Leitura Seletiva

**Leia APENAS os arquivos relevantes à sua tarefa!**

| Arquivo | Descrição | Quando Ler |
|---------|-----------|------------|
| `module-structure.md` | Anatomia de um módulo, arquivos obrigatórios | Criando novo módulo |
| `core-module.md` | Especificação do módulo Core (Players, EQ) | Refatorando player/áudio |
| `news-module.md` | Especificação do módulo Notícias | Modificando news/cache |
| `ai-voice-module.md` | Especificação do módulo Locução IA | Modificando TTS/anúncios |
| `interfaces.md` | Contratos entre módulos (Protocols) | Integrando módulos |
| `migration-guide.md` | Como migrar código existente | Executando refatoração |

---
## 📏 Regras de Ouro (Golden Rules)

1. **Limite de 600 Linhas**: NENHUM arquivo deve ultrapassar 600 linhas. Refatorar imediatamente se atingir este limite.
2. **Código Limpo (Clean Code)**: Nomes autoexplicativos, funções curtas e responsabilidade única.
3. **Padrão Mixin**: Usar Mixins para decompor classes monolíticas gigantes (como Backend e AudioEngine).
4. **Independência**: Módulos devem ser independentes e plugáveis.

## 🏗️ Princípios de Arquitetura

### 1. Módulos de Negócio (Feature Modules)

Cada módulo representa uma **funcionalidade de negócio completa**:

```
módulos/
├── core/           # Essencial: Players, EQ, Processamento
├── news/           # Notícias: Scraping, Cache, TTS News
├── ai_voice/       # Locução: Voice Engine, Anúncios, Weather
└── scheduler/      # Agendamento: Eventos, Tarefas Programadas
```

### 2. Regras de Dependência

```
         ┌──────────────┐
         │     core     │ ← TODOS dependem
         └──────┬───────┘
                │
    ┌───────────┼───────────┐
    │           │           │
    ▼           ▼           ▼
┌───────┐  ┌─────────┐  ┌──────────┐
│ news  │  │ai_voice │  │scheduler │
└───────┘  └─────────┘  └──────────┘
```

- **Core não depende de nenhum outro módulo**
- Módulos podem depender de Core
- Módulos NÃO dependem diretamente uns dos outros
- Comunicação via **Signals/Slots** ou **Event Bus**

### 3. Interface de Módulo (Protocol)

Todo módulo DEVE implementar:

```python
from typing import Protocol

class ModuleProtocol(Protocol):
    """Contrato base para todos os módulos."""
    
    @property
    def name(self) -> str:
        """Nome único do módulo."""
        ...
    
    @property
    def version(self) -> str:
        """Versão do módulo (semver)."""
        ...
    
    def initialize(self, context: "AppContext") -> None:
        """Inicialização com contexto da aplicação."""
        ...
    
    def shutdown(self) -> None:
        """Liberação de recursos."""
        ...
    
    def get_services(self) -> dict:
        """Serviços expostos para outros módulos."""
        ...
```

---

## 📦 Estrutura de um Módulo

```
módulos/news/
├── __init__.py         # Exports públicos + metadata
├── module.py           # Implementação do ModuleProtocol
├── services/           # Serviços internos
│   ├── __init__.py
│   ├── cache_service.py
│   └── scraper_service.py
├── models/             # Modelos de dados
│   └── news_item.py
├── ui/                 # Componentes QML específicos
│   ├── NewsTab.qml
│   └── NewsCard.qml
└── tests/              # Testes do módulo
    └── test_cache.py
```

### Arquivo `__init__.py` Obrigatório

```python
"""
Módulo: News
Versão: 1.0.0
Descrição: Gerenciamento de notícias para rádio.
"""

from .module import NewsModule

__all__ = ["NewsModule"]
__version__ = "1.0.0"
```

---

## 🔗 Skills Relacionadas

| Skill | Uso |
|-------|-----|
| `@[skills/architecture]` | Decisões arquiteturais |
| `@[skills/clean-code]` | Padrões de código |
| `@[skills/python-patterns]` | Padrões Python |
| `@[skills/testing-patterns]` | Testes de módulos |

---

## ✅ Checklist de Validação

Antes de criar/refatorar um módulo:

- [ ] Nome do módulo é descritivo e único
- [ ] Implementa `ModuleProtocol`
- [ ] Possui `__init__.py` com metadata
- [ ] Não importa diretamente de outros módulos (exceto Core)
- [ ] Comunica via signals/events, não chamadas diretas
- [ ] Possui testes unitários básicos
- [ ] Documentação em docstrings

---

## 🚀 Fluxo de Refatoração

1. **Auditoria**: Identificar código a ser movido
2. **Criar Estrutura**: Pasta do módulo + arquivos base
3. **Migrar Código**: Mover classes/funções relevantes
4. **Definir Interfaces**: Criar Protocols/ABCs
5. **Ajustar Imports**: Corrigir dependências
6. **Testar Isoladamente**: Rodar testes do módulo
7. **Integrar**: Conectar via Backend/EventBus
