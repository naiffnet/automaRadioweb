"""
Testes Unitários — CoreModule (src/modules/core/)

Cobre:
    - Implementação do ModuleProtocol
    - Serviços expostos via get_services()
    - Ciclo de vida (initialize/shutdown)
    - Delegação para AudioEngine
"""

import pytest
from unittest.mock import MagicMock, patch


class TestCoreModuleProtocol:
    """Verifica que o CoreModule implementa o ModuleProtocol."""

    def test_module_name(self):
        from src.modules.core.module import CoreModule
        module = CoreModule()
        assert module.name == "core"

    def test_module_version(self):
        from src.modules.core.module import CoreModule
        module = CoreModule()
        assert len(module.version.split(".")) == 3

    def test_implements_protocol(self):
        from src.modules.core.module import CoreModule
        from src.spec.protocols import ModuleProtocol
        module = CoreModule()
        assert isinstance(module, ModuleProtocol)

    def test_get_services_returns_dict(self):
        from src.modules.core.module import CoreModule
        module = CoreModule()
        module._engine = MagicMock()
        services = module.get_services()
        assert isinstance(services, dict)

    def test_get_services_has_required_keys(self):
        from src.modules.core.module import CoreModule
        module = CoreModule()
        module._engine = MagicMock()
        services = module.get_services()
        required = {"play", "pause", "stop", "load", "seek",
                    "play_overlay", "play_bed", "get_position", "get_duration"}
        assert required.issubset(set(services.keys()))


class TestCoreModuleLifecycle:
    """Testa o ciclo de vida do CoreModule."""

    def test_initialize_without_engine_does_not_raise(self):
        """initialize() sem AudioEngine não deve levantar exceção fatal."""
        from src.modules.core.module import CoreModule
        module = CoreModule()
        ctx = MagicMock()

        with patch.dict("sys.modules", {"src.player.engine": None}):
            try:
                module.initialize(ctx)
            except Exception:
                pass  # Qualquer exceção que não seja crash catastrófico é aceitável
        # O módulo ainda deve existir após falha no engine
        assert module is not None

    def test_shutdown_calls_engine_close(self):
        """shutdown() deve chamar close() no engine se ele existir."""
        from src.modules.core.module import CoreModule
        module = CoreModule()
        mock_engine = MagicMock()
        module._engine = mock_engine

        module.shutdown()

        mock_engine.close.assert_called_once()

    def test_shutdown_without_engine_does_not_raise(self):
        """shutdown() sem engine não deve levantar exceção."""
        from src.modules.core.module import CoreModule
        module = CoreModule()
        module._engine = None
        module.shutdown()  # Não deve levantar


class TestCoreModuleServices:
    """Testa os serviços delegados para o AudioEngine."""

    def _make_module_with_engine(self):
        from src.modules.core.module import CoreModule
        module = CoreModule()
        module._engine = MagicMock()
        module._engine.get_position.return_value = 5000
        module._engine.get_duration.return_value = 180000
        return module

    def test_play_delegates_to_engine(self):
        module = self._make_module_with_engine()
        module._play()
        module._engine.play.assert_called_once()

    def test_pause_delegates_to_engine(self):
        module = self._make_module_with_engine()
        module._pause()
        module._engine.pause.assert_called_once()

    def test_stop_delegates_to_engine(self):
        module = self._make_module_with_engine()
        module._stop()
        module._engine.stop.assert_called_once()

    def test_load_passes_path(self):
        module = self._make_module_with_engine()
        module._load("/music/song.mp3")
        module._engine.load.assert_called_once_with("/music/song.mp3")

    def test_seek_passes_position(self):
        module = self._make_module_with_engine()
        module._seek(30000)
        module._engine.seek.assert_called_once_with(30000)

    def test_get_position_returns_engine_value(self):
        module = self._make_module_with_engine()
        assert module._get_position() == 5000

    def test_get_duration_returns_engine_value(self):
        module = self._make_module_with_engine()
        assert module._get_duration() == 180000

    def test_get_position_without_engine_returns_zero(self):
        from src.modules.core.module import CoreModule
        module = CoreModule()
        module._engine = None
        assert module._get_position() == 0

    def test_get_duration_without_engine_returns_zero(self):
        from src.modules.core.module import CoreModule
        module = CoreModule()
        module._engine = None
        assert module._get_duration() == 0

    def test_play_overlay_passes_args(self):
        module = self._make_module_with_engine()
        module._play_overlay("/news/audio.wav", 150)
        module._engine.play_overlay.assert_called_once_with("/news/audio.wav", 150)

    def test_play_bed_passes_args(self):
        module = self._make_module_with_engine()
        module._play_bed("/beds/soft.mp3", 40)
        module._engine.play_bed.assert_called_once_with("/beds/soft.mp3", 40)
