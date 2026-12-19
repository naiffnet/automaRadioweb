# Regras do Projeto MediaPlayout

## Modularização

1. **Novos recursos** devem ser criados como módulos em `src/modules/`
2. **Seguir a skill** `modular-refactoring` para estrutura e interfaces
3. **Cada módulo deve**:
   - Ter `__init__.py` com metadata
   - Implementar `module.py` com ModuleProtocol
   - Expor serviços via `get_services()`
   - Usar signals para comunicação

## Estrutura Obrigatória de Módulo

```
src/modules/<nome>/
├── __init__.py
├── module.py
├── services/
├── models/
├── ui/
└── tests/
```

## Comunicação Entre Módulos

- **NUNCA** importar diretamente de outro módulo
- Usar `AppContext.get_service()` para acessar serviços
- Usar signals/slots para eventos

## 📏 Limites e Código Limpo (Clean Code)

4. **Limite de Tamanho**: Nenhum arquivo deve ultrapassar **600 linhas**. Se chegar perto, deve ser decomposto usando Mixins, Serviços ou Controladores.
5. **Responsabilidade Única (SRP)**: Cada classe ou mixin deve ter apenas uma responsabilidade clara.
6. **Nomes Descritivos**: Variáveis, funções e classes devem ter nomes que expliquem sua intenção (em PT-BR ou EN conforme o padrão do arquivo).
7. **Modularidade Máxima**: Funções complexas devem ser quebradas em métodos privados menores.
8. **Documentação**: Todo novo módulo ou componente complexo deve ter um `walkthrough.md` e docstrings claras.
