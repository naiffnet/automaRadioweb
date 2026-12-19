"""
Testes Unitários — Protocolos Formais (src/spec/protocols.py)

Cobre:
    - Verificação de que todos os módulos de negócio satisfazem ModuleProtocol
    - Verificação de runtime_checkable (isinstance)
    - Verificação de que Protocols têm os métodos corretos
"""

import pytest
from unittest.mock import MagicMock


class TestModuleProtocolContract:
    """Verifica o contrato formal do ModuleProtocol."""

    def test_protocol_is_runtime_checkable(self):
        """ModuleProtocol deve suportar isinstance() em runtime."""
        from src.spec.protocols import ModuleProtocol
        mock = MagicMock()
        mock.name = "test"
        mock.version = "1.0.0"
        mock.initialize = MagicMock()
        mock.shutdown = MagicMock()
        mock.get_services = MagicMock(return_value={})
        # Verifica que a checagem não lança TypeError
        result = isinstance(mock, ModuleProtocol)
        # Com MagicMock, pode ser True ou False dependendo da impl. Não deve levantar.
        assert isinstance(result, bool)

    def test_news_module_satisfies_protocol(self):
        """NewsModule deve implementar ModuleProtocol."""
        from src.modules.news.module import NewsModule
        from src.spec.protocols import ModuleProtocol
        module = NewsModule()
        assert isinstance(module, ModuleProtocol)

    def test_core_module_satisfies_protocol(self):
        """CoreModule deve implementar ModuleProtocol."""
        from src.modules.core.module import CoreModule
        from src.spec.protocols import ModuleProtocol
        module = CoreModule()
        assert isinstance(module, ModuleProtocol)

    def test_scheduler_module_satisfies_protocol(self):
        """SchedulerModule deve implementar ModuleProtocol."""
        from src.modules.scheduler.module import SchedulerModule
        from src.spec.protocols import ModuleProtocol
        module = SchedulerModule()
        assert isinstance(module, ModuleProtocol)

    def test_streaming_module_satisfies_protocol(self):
        """StreamingModule deve implementar ModuleProtocol."""
        from src.modules.streaming.module import StreamingModule
        from src.spec.protocols import ModuleProtocol
        module = StreamingModule()
        assert isinstance(module, ModuleProtocol)


class TestProtocolAttributes:
    """Verifica que todos os Protocols têm os atributos corretos."""

    def test_audio_provider_methods(self):
        """AudioProvider deve ter get_audio_path e get_duration_ms."""
        from src.spec.protocols import AudioProvider
        assert hasattr(AudioProvider, "get_audio_path")
        assert hasattr(AudioProvider, "get_duration_ms")

    def test_content_provider_methods(self):
        """ContentProvider deve ter get_content e get_title."""
        from src.spec.protocols import ContentProvider
        assert hasattr(ContentProvider, "get_content")
        assert hasattr(ContentProvider, "get_title")

    def test_tts_engine_methods(self):
        """TTSEngine deve ter synthesize e get_available_voices."""
        from src.spec.protocols import TTSEngine
        assert hasattr(TTSEngine, "synthesize")
        assert hasattr(TTSEngine, "get_available_voices")

    def test_player_interface_methods(self):
        """PlayerInterface deve ter play, pause, stop, load, seek, get_position, get_duration."""
        from src.spec.protocols import PlayerInterface
        required = {"play", "pause", "stop", "load", "seek", "get_position", "get_duration"}
        for method in required:
            assert hasattr(PlayerInterface, method), f"PlayerInterface não tem '{method}'"

    def test_streaming_provider_methods(self):
        """StreamingProvider deve ter connect, disconnect, is_connected, send_metadata."""
        from src.spec.protocols import StreamingProvider
        required = {"connect", "disconnect", "is_connected", "send_metadata"}
        for method in required:
            assert hasattr(StreamingProvider, method), f"StreamingProvider não tem '{method}'"


class TestEventsModule:
    """Verifica o catálogo de eventos."""

    def test_catalog_has_backend_events(self):
        """O catálogo deve ter a seção backend."""
        from src.spec.events import EVENTS_CATALOG
        assert "backend" in EVENTS_CATALOG

    def test_catalog_has_all_modules(self):
        """O catálogo deve ter uma seção para cada módulo de negócio."""
        from src.spec.events import EVENTS_CATALOG
        expected_modules = {"backend", "news", "core", "ai_voice", "scheduler", "streaming"}
        assert expected_modules.issubset(set(EVENTS_CATALOG.keys()))

    def test_websocket_map_exists(self):
        """O mapa WebSocket deve existir e ter entradas."""
        from src.spec.events import WEBSOCKET_EVENT_MAP
        assert isinstance(WEBSOCKET_EVENT_MAP, dict)
        assert len(WEBSOCKET_EVENT_MAP) > 0

    def test_all_event_entries_have_signature(self):
        """Todas as entradas do catálogo devem ter 'signature'."""
        from src.spec.events import EVENTS_CATALOG
        for module, events in EVENTS_CATALOG.items():
            for event_name, event_data in events.items():
                assert "signature" in event_data, \
                    f"Evento '{module}.{event_name}' não tem 'signature'"
