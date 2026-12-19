"""
Testes de Integração — AppContext (src/backend/context.py)

Cobre:
    - Registro e recuperação de módulos
    - Registro e chamada de serviços
    - Ciclo de vida initialize_all()
    - Resiliência a erros de inicialização de módulos
"""

import pytest
from unittest.mock import MagicMock, patch


@pytest.mark.integration
class TestAppContextModuleRegistry:
    """Testa o registro e recuperação de módulos no AppContext."""

    def test_register_and_get_module(self, app_context):
        """Módulo registrado deve ser recuperável por nome."""
        mock_module = MagicMock()
        mock_module.name = "test_module"
        mock_module.version = "1.0.0"

        app_context.register_module(mock_module)

        assert app_context.get_module("test_module") is mock_module

    def test_get_nonexistent_module_returns_none(self, app_context):
        """Módulo não registrado deve retornar None sem lançar exceção."""
        result = app_context.get_module("inexistente")
        assert result is None

    def test_multiple_modules_can_be_registered(self, app_context):
        """Múltiplos módulos podem ser registrados simultaneamente."""
        modules = []
        for name in ["core", "news", "ai_voice", "scheduler"]:
            m = MagicMock()
            m.name = name
            m.version = "1.0.0"
            modules.append(m)
            app_context.register_module(m)

        for name in ["core", "news", "ai_voice", "scheduler"]:
            assert app_context.get_module(name) is not None

    def test_last_registration_wins_for_same_name(self, app_context):
        """Registrar dois módulos com o mesmo nome substitui o anterior."""
        m1 = MagicMock()
        m1.name = "core"
        m1.version = "1.0.0"
        m2 = MagicMock()
        m2.name = "core"
        m2.version = "2.0.0"

        app_context.register_module(m1)
        app_context.register_module(m2)

        assert app_context.get_module("core") is m2


@pytest.mark.integration
class TestAppContextServiceRegistry:
    """Testa o registro e chamada de serviços."""

    def test_register_and_get_service(self, app_context):
        """Serviço registrado deve ser recuperável."""
        fn = MagicMock(return_value="resultado")
        app_context.register_service("test.func", fn)

        service = app_context.get_service("test.func")
        assert service is fn

    def test_call_service_with_args(self, app_context):
        """call_service() deve passar argumentos para o callable."""
        fn = MagicMock(return_value=42)
        app_context.register_service("calc.add", fn)

        result = app_context.call_service("calc.add", 1, 2, key="val")

        fn.assert_called_once_with(1, 2, key="val")
        assert result == 42

    def test_call_nonexistent_service_returns_none(self, app_context):
        """Chamar serviço não registrado deve retornar None sem lançar."""
        result = app_context.call_service("inexistente.func")
        assert result is None

    def test_get_nonexistent_service_returns_none(self, app_context):
        """get_service() para serviço não registrado retorna None."""
        result = app_context.get_service("inexistente")
        assert result is None


@pytest.mark.integration
class TestAppContextInitializeAll:
    """Testa o ciclo de vida initialize_all()."""

    def test_initialize_all_calls_initialize_on_each_module(self, app_context):
        """initialize_all() deve chamar initialize(context) em cada módulo."""
        modules = []
        for name in ["a", "b", "c"]:
            m = MagicMock()
            m.name = name
            m.version = "1.0.0"
            m.get_services.return_value = {}
            modules.append(m)
            app_context.register_module(m)

        app_context.initialize_all()

        for m in modules:
            m.initialize.assert_called_once_with(app_context)

    def test_initialize_all_continues_on_module_error(self, app_context):
        """initialize_all() deve continuar mesmo se um módulo falhar."""
        failing_module = MagicMock()
        failing_module.name = "failing"
        failing_module.version = "1.0.0"
        failing_module.initialize.side_effect = RuntimeError("Erro simulado")
        failing_module.get_services.return_value = {}

        ok_module = MagicMock()
        ok_module.name = "ok"
        ok_module.version = "1.0.0"
        ok_module.get_services.return_value = {}

        app_context.register_module(failing_module)
        app_context.register_module(ok_module)

        # Não deve lançar exceção
        app_context.initialize_all()

        # O módulo OK deve ter sido inicializado mesmo assim
        ok_module.initialize.assert_called_once()

    def test_initialize_all_registers_module_services(self, app_context):
        """initialize_all() deve registrar os serviços de cada módulo."""
        service_fn = MagicMock(return_value="dados")

        m = MagicMock()
        m.name = "test"
        m.version = "1.0.0"
        m.get_services.return_value = {"get_data": service_fn}

        app_context.register_module(m)
        app_context.initialize_all()

        # O serviço deve estar disponível com o prefixo do módulo
        # (ou sem prefixo, dependendo da implementação atual)
        registered = app_context.get_service("get_data")
        assert registered is not None
