---
description: Executa a bateria completa de testes e verificações de qualidade.
---

Este workflow unifica todas as ferramentas de QA do projeto (Ruff, Code Guard e Pytest).

1. **Executar Verificação Total**
// turbo
`python scripts/verify_all.py`

2. **Relatório**
O script exibirá um resumo de cada etapa. Se qualquer uma falhar, corrija antes de prosseguir com o commit ou implantação.
