"""
Testes de Hardware — Engine de Áudio (src/player/engine.py)

ATENÇÃO: Este arquivo requer VLC instalado para funcionar.
Execute com: pytest tests/hardware/ -m hardware

@pytest.mark.hardware aplicado automaticamente pelo conftest.py desta pasta.
"""

import pytest


@pytest.mark.hardware
class TestAudioEngineHardware:
    """
    Testes que inicializam o AudioEngine real com VLC.

    Estes testes verificam integração real com o hardware de áudio.
    São ignorados em CI e na execução padrão do pytest.
    """

    def test_engine_initializes(self):
        """AudioEngine deve inicializar sem lançar exceção com VLC instalado."""
        from src.player.engine import AudioEngine
        engine = AudioEngine()
        assert engine is not None
        engine.close()

    def test_engine_can_set_volume(self):
        """AudioEngine deve aceitar configuração de volume."""
        from src.player.engine import AudioEngine
        engine = AudioEngine()
        try:
            engine.set_volume(50)
        finally:
            engine.close()

    def test_engine_get_position_returns_int(self):
        """get_position() deve retornar um inteiro."""
        from src.player.engine import AudioEngine
        engine = AudioEngine()
        try:
            pos = engine.get_position()
            assert isinstance(pos, int)
        finally:
            engine.close()
