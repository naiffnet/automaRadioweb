"""
═══════════════════════════════════════════════════════════════════════════════
               MEDIAPLAYOUT — Configuração Global de Testes (v2.0)
═══════════════════════════════════════════════════════════════════════════════

Fixtures globais disponíveis em todos os testes:
    mock_backend     — Backend mockado, sem hardware. Use em unit tests.
    app_context      — AppContext limpo, sem módulos registrados.
    sample_playlist  — Lista de faixas de exemplo para testes de playlist.
    mock_vlc         — Mock do python-vlc para testes sem VLC instalado.

Scripts manuais (não coletados pelo pytest):
    Estão em tests/hardware/ ou scripts/ e devem ser executados manualmente.
"""

import os
import sys

import pytest

# Adiciona o diretório raiz ao path para imports relativos funcionarem
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT_DIR)


# ──────────────────────────────────────────────────────────────────────────────
# FIXTURES GLOBAIS
# ──────────────────────────────────────────────────────────────────────────────

@pytest.fixture
def mock_vlc(mocker):
    """
    Mock do VLC para testes sem dependência do runtime.

    Uso:
        def test_algo(mock_vlc):
            # VLC está mockado — nenhum arquivo de áudio é necessário
    """
    mock = mocker.MagicMock()
    mocker.patch("vlc.Instance", return_value=mock)
    mocker.patch("vlc.MediaPlayer", return_value=mocker.MagicMock())
    return mock


@pytest.fixture
def sample_playlist():
    """
    Playlist de exemplo para testes de PlaylistManager.

    Retorna uma lista de dicts com estrutura idêntica ao formato .mpl.
    """
    return [
        {"path": "/music/song1.mp3", "type": "file", "title": "Song 1", "artist": "Artist A"},
        {"path": "/music/song2.mp3", "type": "file", "title": "Song 2", "artist": "Artist B"},
        {"path": "/music/song3.mp3", "type": "file", "title": "Song 3", "artist": "Artist C"},
    ]


@pytest.fixture
def app_context():
    """
    AppContext limpo para testes de integração de módulos.

    Não possui módulos registrados nem backend_ref real.
    Use para testar o ciclo de vida de módulos isoladamente.

    Uso:
        def test_module_registration(app_context):
            from src.modules.news.module import NewsModule
            module = NewsModule()
            app_context.register_module(module)
            assert app_context.get_module("news") is module
    """
    from src.backend.context import AppContext
    # Passa None como backend_ref para evitar dependência circular em testes
    return AppContext(backend_ref=None)


@pytest.fixture
def mock_backend(mocker):
    """
    Backend mockado — NÃO exige VLC, PyQt ou qualquer hardware.

    Substitui o fixture `backend()` legado que tentava instanciar o Backend
    real (exigindo VLC instalado).

    Uso:
        def test_settings(mock_backend):
            mock_backend.settings_service.get.return_value = "valor"
            result = mock_backend.settings_service.get("chave")
            assert result == "valor"
    """
    mock = mocker.MagicMock()
    # Configurações padrão simuladas
    mock.settings_service.get.return_value = None
    mock.settings_service.all_settings = {}
    # Player mockado
    mock.player.is_playing = False
    mock.player.is_paused = False
    mock.player.position = 0
    mock.player.duration = 0
    mock.player.volume = 80
    # Playlist mockada
    mock.playlist.items = []
    mock.playlist.current_index = 0
    return mock


@pytest.fixture
def mock_news_module(mocker):
    """
    NewsModule mockado para testes que dependem do módulo de notícias.

    Uso:
        def test_news_controller(mock_news_module):
            assert mock_news_module.name == "news"
    """
    mock = mocker.MagicMock()
    mock.name = "news"
    mock.version = "5.0.0"
    mock.get_services.return_value = {
        "get_news": mocker.MagicMock(return_value=[]),
        "get_all_news": mocker.MagicMock(return_value=[]),
        "update_cache": mocker.MagicMock(),
        "delete_news": mocker.MagicMock(),
    }
    return mock


@pytest.fixture
def mock_voice_engine(mocker):
    """
    VoiceEngine mockado para testes de TTS sem síntese real.

    Uso:
        def test_ai_controller(mock_voice_engine):
            mock_voice_engine.synthesizeSync.return_value = "/tmp/tts.wav"
    """
    mock = mocker.MagicMock()
    mock.synthesizeSync.return_value = ""
    mock.getVoices.return_value = [{"id": "pt_BR", "name": "Luciana"}]
    return mock
