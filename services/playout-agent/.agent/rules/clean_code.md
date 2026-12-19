# Diretrizes de Código Limpo e Arquitetura 📜✨

Estas regras devem ser seguidas por todas as "funções" e intervenções do agente no projeto MediaPlayout.

## 1. 📏 Limite de Arquivos
- **Máximo de 600 linhas** por arquivo `.py`.
- Arquivos que ultrapassarem esse limite devem ser decompostos em:
    - **Mixins**: Para dividir responsabilidades de uma classe grande.
    - **Serviços**: Para extrair lógica de negócio pesada.
    - **Controladores**: Para gerenciar estados e fluxos complexos.

## 2. 💎 Código Limpo (Clean Code)
- **Nomes Significativos**: Variáveis e funções devem dizer O QUE fazem, não COMO fazem.
- **Funções Pequenas**: Uma função deve fazer apenas uma coisa e fazê-la bem.
- **Evitar Comentários Óbvios**: O código deve ser autoexplicativo através de bons nomes. Use comentários para o "PORQUÊ", não para o "O QUÊ".
- **DRY (Don't Repeat Yourself)**: Extrair lógica repetida para funções utilitárias ou mixins.
- **Responsabilidade Única (SRP)**: Cada módulo ou classe deve ter uma única razão para mudar.

## 3. 🏗️ Padrões de Módulo
- Seguir rigorosamente a estrutura de pastas proposta em `src/modules/`.
- Comunicação entre módulos estritamente via **Signals** ou **AppContext**.
- Todo módulo deve possuir um arquivo `module.py` implementando o contrato base.

## 🤖 Papel do Agente
O Agente deve:
1. Auditar arquivos antes de editar para garantir que não ultrapassam o limite.
2. Propor refatoração modular proativamente se detectar excesso de complexidade.
3. Manter a documentação (`walkthrough.md`) sempre atualizada.
