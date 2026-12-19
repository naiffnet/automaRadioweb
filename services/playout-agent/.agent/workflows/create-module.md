---
description: Como criar um novo módulo seguindo a arquitetura modular
---

# Criar Novo Módulo

// turbo-all

## 1. Ler a Skill
Leia `.agent/skills/modular-refactoring/SKILL.md` e `module-structure.md`

## 2. Criar Estrutura
```bash
mkdir -p src/modules/<nome>/services
mkdir -p src/modules/<nome>/models
mkdir -p src/modules/<nome>/ui
mkdir -p src/modules/<nome>/tests
```

## 3. Criar __init__.py
```python
"""
Módulo: <Nome>
Versão: 1.0.0
Descrição: <Descrição>
"""
from .module import <Nome>Module
__all__ = ["<Nome>Module"]
__version__ = "1.0.0"
```

## 4. Criar module.py
Implementar `ModuleProtocol` com:
- `name` property
- `version` property
- `initialize(context)`
- `shutdown()`
- `get_services()`

## 5. Testar Import
```bash
python -c "from src.modules.<nome> import <Nome>Module; print('OK!')"
```
