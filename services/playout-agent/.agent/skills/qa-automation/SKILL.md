---
name: qa-automation
description: Instruções para automação de testes, análise estática e verificação de saúde do código (Code Guard).
---

# QA Automation - Guia de Qualidade MediaPlayout

Como um Agente de QA, você deve garantir que cada mudança no código seja acompanhada de verificação automática.

## 🛠️ Ferramentas
- **Pytest**: `pytest` para execução de testes.
- **Ruff**: `ruff check .` para linting.
- **Code Guard**: `python scripts/code_guard.py` para validar limites de arquitetura.

## 🧪 Estratégia de Teste

### 1. Criando Novos Testes
Sempre que criar uma funcionalidade, adicione um teste em `tests/` ou no diretório `tests/` do módulo correspondente.
Exemplo de teste de sinal PyQt:
```python
def test_backend_signal(qtbot, backend):
    with qtbot.waitSignal(backend.weatherUpdated, timeout=5000):
        backend.fetchWeather()
```

### 2. Rodando Verificações
Antes de finalizar qualquer tarefa complexa:
1. Rode o **Code Guard** para garantir que não estourou as 600 linhas.
2. Rode os **Testes Unitários** relevantes.
3. Use o **Ruff** para limpar imports não utilizados e erros de sintaxe.

## 📏 Regras de Aceitação (QA)
- Nenhum arquivo > 600 linhas.
- Cobertura de testes em lógica de negócio (services).
- Mocks para hardware e rede.
- Zero erros de linting (Ruff).
