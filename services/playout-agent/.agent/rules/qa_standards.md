# Padrões de Qualidade e Automação (QA) 🧪✨

Estes padrões garantem a estabilidade e a manutenibilidade do projeto.

## 1. Pirâmide de Testes 📐
- **Testes Unitários**: 70% da cobertura. Devem ser rápidos e testar funções/classes isoladas.
- **Testes de Integração**: 20% da cobertura. Testam a comunicação entre módulos.
- **Testes de UI/E2E**: 10% da cobertura. Validam fluxos críticos no QML.

## 2. Regras de Ouro de Testes 🥇
- **Independência**: Um teste não deve depender do resultado de outro.
- **Mocks**: Use mocks para APIs externas (Open-Meteo, Piper, Kokoro) e hardware (VLC, Sounddevice).
- **Limpeza**: Sempre restaure o estado original no `teardown` ou usando `fixtures`.

## 3. Verificação Automática (Linter) 🔍
- **Ruff**: Usado para checar estilo e erros comuns de Python.
- **Mypy**: Usado para garantir a integridade dos tipos em módulos core.

## 4. Cobertura Mínima
- Módulos `core` e `services` devem ter cobertura de testes significativa antes de novas PRs serem aprovadas.

## 5. Como Rodar
- Use o comando `/verify` ou execute `pytest` na raiz do projeto.
