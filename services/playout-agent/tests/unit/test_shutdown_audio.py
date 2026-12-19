"""
Teste unitário de encerramento imediato do áudio ao fechar o programa.
Garante que Backend.close() existe, chama player.close(), e que AudioEngine.close()
muta, para (.stop()) e libera (.release()) todos os players VLC sem fade.
"""

from unittest.mock import MagicMock
from PyQt6.QtCore import QObject

from src.backend.backend import Backend
from src.player.engine import AudioEngine


def test_audio_engine_close_stops_and_releases_all_vlc_players():
    eng = AudioEngine.__new__(AudioEngine)
    QObject.__init__(eng)
    eng._player_a = MagicMock()
    eng._player_b = MagicMock()
    eng.player = eng._player_a
    eng.overlay_player = MagicMock()
    eng.bed_player = MagicMock()
    cart_players = [MagicMock(), MagicMock(), MagicMock(), MagicMock()]
    eng.cartridge_players = cart_players
    eng.cartridge_player = cart_players[0]
    eng.instance = MagicMock()
    eng.cartridge_instance = MagicMock()
    eng._fade_timer = MagicMock()
    eng.stop_prelisten = MagicMock()
    eng.stop_tts_aux = MagicMock()
    eng.stop_bed_aux = MagicMock()
    eng.stop_cartridge = MagicMock()

    all_players = [eng._player_a, eng._player_b, eng.overlay_player, eng.bed_player] + cart_players
    inst_main = eng.instance
    inst_cart = eng.cartridge_instance

    eng.close()

    eng._fade_timer.stop.assert_called_once()
    eng.stop_cartridge.assert_called_once_with(fast=True)
    for p in all_players:
        p.audio_set_mute.assert_called_once_with(True)
        p.stop.assert_called_once()
        p.release.assert_called_once()
    inst_main.release.assert_called_once()
    inst_cart.release.assert_called_once()
    assert eng._player_a is None and eng._player_b is None and eng.instance is None


def test_backend_close_is_defined_and_idempotent():
    b = Backend.__new__(Backend)
    QObject.__init__(b)
    b.player = MagicMock()
    b._resume_timer = MagicMock()
    b._dead_air_supervisor = MagicMock()
    b.scheduler = MagicMock()
    b.streaming_service = MagicMock()
    b.indexer = MagicMock()
    b.voice_engine = MagicMock()

    b.close()
    b.close()  # segunda chamada deve ser no-op (idempotente)

    b.player.close.assert_called_once()
    b._resume_timer.stop.assert_called_once()
    b._dead_air_supervisor.stop.assert_called_once()
    b.scheduler.stop.assert_called_once()
    b.streaming_service.disconnect.assert_called_once()
    b.indexer.stop_indexing.assert_called_once()
    b.voice_engine.shutdown.assert_called_once()
