import os
import pytest
from unittest.mock import MagicMock, patch
from PyQt6.QtCore import QCoreApplication

# Inicializa o loop de eventos do Qt para o QTimer se necessário nos testes
@pytest.fixture(scope="module")
def qt_app():
    app = QCoreApplication.instance()
    if not app:
        app = QCoreApplication([])
    return app

class DummySettingsService:
    def __init__(self):
        self.data = {
            "vinhetasEnabled": False,
            "vinhetasPath": "",
            "carimbosEnabled": False,
            "carimbosPath": "",
            "carimbosOffset": 5
        }
    def get(self, key, default=None):
        return self.data.get(key, default)
    def save(self, data):
        self.data.update(data)

class DummyPlayer:
    def __init__(self):
        self.is_playing_status = False
        self.volume = 100
        self.ducking = False
        self.overlay_path = None
        self.played_path = None
        
    @property
    def is_playing(self):
        return self.is_playing_status
        
    def play(self, path):
        self.played_path = path
        self.is_playing_status = True
        
    def play_direct(self, path):
        self.played_path = path
        self.is_playing_status = True
        
    def play_overlay(self, path):
        self.overlay_path = path
        
    def set_volume(self, vol):
        self.volume = vol
        
    def set_ducking(self, active):
        self.ducking = active
        if active:
            self.volume = 35
        else:
            self.volume = 100

def test_resolve_jingle_and_carimbo_file(qt_app):
    # Testa resolução se for um arquivo válido
    from src.backend.mixins.overlay import BackendOverlayMixin
    
    class TestBackend(BackendOverlayMixin):
        def __init__(self):
            self.settings_service = DummySettingsService()

    backend = TestBackend()
    
    # 1. Com arquivo direto
    backend.settings_service.save({"vinhetasPath": "C:/audio/vinheta.mp3", "carimbosPath": "C:/audio/carimbo.mp3"})
    with patch("os.path.isfile", return_value=True), patch("os.path.isdir", return_value=False):
        assert backend._resolve_jingle_path() == "C:/audio/vinheta.mp3"
        assert backend._resolve_carimbo_path() == "C:/audio/carimbo.mp3"

def test_resolve_jingle_and_carimbo_folder(qt_app):
    # Testa resolução se for um diretório válido (sorteio)
    from src.backend.mixins.overlay import BackendOverlayMixin
    
    class TestBackend(BackendOverlayMixin):
        def __init__(self):
            self.settings_service = DummySettingsService()

    backend = TestBackend()
    backend.settings_service.save({"vinhetasPath": "C:/vinhetas_folder"})
    
    with patch("os.path.isdir", return_value=True), \
         patch("os.path.isfile", return_value=False), \
         patch("os.walk", return_value=[("C:/vinhetas_folder", [], ["v1.mp3", "v2.wav", "v3.txt"])]):
        # P2-6: rotation - both audio files before any repeat, never the .txt
        picks = {os.path.basename(backend._resolve_jingle_path()) for _ in range(2)}
        assert picks == {"v1.mp3", "v2.wav"}

def test_play_carimbo(qt_app):
    from src.backend.mixins.overlay import BackendOverlayMixin
    
    class TestBackend(BackendOverlayMixin):
        def __init__(self):
            self.settings_service = DummySettingsService()
            self.player = DummyPlayer()
            self._overlay_timer = MagicMock()
            
        def _resolve_carimbo_path(self):
            return "C:/audio/carimbo.mp3"

    backend = TestBackend()
    backend.player.is_playing_status = True
    
    backend._play_carimbo()
    
    assert backend.player.overlay_path == "C:/audio/carimbo.mp3"
    assert backend.player.volume == 35
    assert backend.player.ducking is True
    assert backend._overlay_timer.start.called

def test_jingle_flow_on_track_ended(qt_app):
    from src.backend.mixins.handlers import BackendHandlersMixin
    from src.backend.mixins.overlay import BackendOverlayMixin
    
    class TestBackend(BackendHandlersMixin, BackendOverlayMixin):
        def __init__(self):
            self.settings_service = DummySettingsService()
            self.player = DummyPlayer()
            self.ai_service = MagicMock()
            self.playlist = MagicMock(items=[], current_index=0)
            self._controls_locked = False
            self.settings_service.save({"vinhetasEnabled": True})
            
        def _resolve_jingle_path(self):
            return "C:/audio/vinheta.mp3"

        def _start_item(self, path, category, apply_fade=True):
            self.player.play_direct(path)  # P2-3: jingles go through the transition planner
            return "cut"
            
        def next(self):
            pass

    backend = TestBackend()
    backend._playing_jingle = False
    
    # Executa quando música termina. Deve tocar a vinheta
    backend._on_track_ended()
    
    assert backend._playing_jingle is True
    assert backend.player.played_path == "C:/audio/vinheta.mp3"
    
    # Simula término da vinheta. Deve voltar ao fluxo normal
    backend._on_track_ended()
    
    assert backend._playing_jingle is False
    assert backend.ai_service.handle_track_ended.called
