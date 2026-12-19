"""
Testes unitários das fases UI-4, UI-5, UI-6 (layout Pro 2 completo) e P3-3 (modos ASSIST/MANUAL).
"""

import os
import subprocess
import sys
from unittest.mock import MagicMock

from PyQt6.QtCore import QObject

from src.backend.backend import Backend
from src.backend.services.media_index_service import MediaIndexService

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
QML = os.path.join(ROOT, "src", "qml")


def _read(*parts):
    with open(os.path.join(QML, *parts), encoding="utf-8") as f:
        return f.read()


def test_p33_assist_manual_and_stop_after_current_halt_auto_advance():
    b = Backend.__new__(Backend)
    QObject.__init__(b)
    b._controls_locked = False
    b._playout_mode = "ASSIST"
    b._stop_after_current = False
    b.next = MagicMock()
    b.ai_service = MagicMock()
    b.ai_service.handle_track_ended.return_value = False
    b.settings_service = MagicMock()
    b.settings_service.get.return_value = False

    # ASSIST: para no fim do item, não chama next()
    b._on_track_ended()
    b.next.assert_not_called()

    # MANUAL: também não avança sozinho
    b._playout_mode = "MANUAL"
    b._on_track_ended()
    b.next.assert_not_called()

    # AUTO com stopAfterCurrent: para uma vez e desarma o botão
    b._playout_mode = "AUTO"
    b._stop_after_current = True
    b._on_track_ended()
    b.next.assert_not_called()
    assert b._stop_after_current is False

    # AUTO normal: avança para a próxima
    b._on_track_ended()
    b.next.assert_called_once()


def test_ui4_library_search_by_category(tmp_path):
    idx = MediaIndexService(db_path=str(tmp_path / "lib.db"))
    idx.update_track_metadata(str(tmp_path / "elis.mp3"), {"title": "Romaria", "artist": "Elis Regina", "genre": "MPB", "category": "MUSIC"})
    idx.update_track_metadata(str(tmp_path / "spot.mp3"), {"title": "Spot Padaria", "artist": "Padaria", "genre": "Comerciais", "category": "COMERCIAL"})

    b = Backend.__new__(Backend)
    QObject.__init__(b)
    b.indexer = idx

    all_res = b.searchLibraryByCategory("Todas", "")
    assert len(all_res) == 2

    mpb_res = b.searchLibraryByCategory("MPB", "")
    assert len(mpb_res) == 1
    assert mpb_res[0]["artist"] == "Elis Regina"

    q_res = b.searchLibraryByCategory("Todas", "padaria")
    assert len(q_res) == 1
    assert q_res[0]["title"] == "Spot Padaria"


def test_ui4_5_6_layout_structure_matches_pro2():
    main_content = _read("MainContent.qml")
    # Painel esquerdo (SidePanel) vem ANTES da PlaylistView no RowLayout
    assert main_content.index("SidePanel {") < main_content.index("PlaylistView {")
    # Cartucheira horizontal fixa inferior (UI-5) presente no MainContent
    assert "CartridgeBar {" in main_content
    # SidePanel tem as 6 abas do Pro 2 (sem Cartucheira)
    side = _read("components", "SidePanel.qml")
    for tab in ("Biblioteca", "Arquivos", "Agenda", "Notícias", "Histórico", "Ranking"):
        assert tab in side
    assert "CartridgeTab" not in side
    # Toolbar tem os 4 novos LEDs do Pro 2
    toolbar = _read("components", "OperatorToolbar.qml")
    for label in ("AGENDA", "ALEATÓRIO", "PARAR APÓS ESTE", "TRAVAR"):
        assert label in toolbar
    # StatusBar Pro 2 tem indicadores de transmissão/gravação/LINK/IA e aviso de emergência
    status = _read("components", "StatusBar.qml")
    assert "Transmissão web" in status and "pasta de emergência" in status
    assert "playoutMode" not in status  # regra UI-1 preservada


_QML_LOAD_SCRIPT = r'''
import os, sys
os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PyQt6.QtCore import QObject, QUrl, pyqtProperty, pyqtSignal, pyqtSlot, qInstallMessageHandler
from PyQt6.QtWidgets import QApplication
from PyQt6.QtQml import QQmlApplicationEngine

root = sys.argv[1]
sys.path.insert(0, root)

msgs = []
qInstallMessageHandler(lambda mode, ctx, msg: msgs.append(msg))

class FakeBackend(QObject):
    settingsChanged = pyqtSignal()
    cartridgeChanged = pyqtSignal()
    cartridgeActiveIndexChanged = pyqtSignal(int)
    cartridgeProgressChanged = pyqtSignal(float)
    controlsLockedChanged = pyqtSignal(bool)

    @pyqtProperty(bool, notify=controlsLockedChanged)
    def controlsLocked(self): return False
    @pyqtProperty(int, notify=cartridgeActiveIndexChanged)
    def cartridgeActiveIndex(self): return -1
    @pyqtProperty(float, notify=cartridgeProgressChanged)
    def cartridgeProgress(self): return 0.0
    @pyqtSlot(result=int)
    def getCartridgePage(self): return 0
    @pyqtSlot(result=bool)
    def getCartridgeHookMode(self): return False
    @pyqtSlot(result=list)
    def getLibraryCategories(self): return ["Todas", "MPB"]
    @pyqtSlot(str, str, result=list)
    def searchLibraryByCategory(self, c, q): return [{"path": "/a.mp3", "artist": "Elis", "title": "Romaria", "duration": "4:31", "lastPlayed": "—"}]
    @pyqtSlot(result="QVariant")
    def getSystemStatus(self): return {"streamingActive": True, "streamingBitrate": 128, "recordingActive": True, "linkActive": False, "aiReady": True, "emergencyOk": False, "emergencyMessage": "Aviso: pasta de emergência não configurada"}

app = QApplication([sys.argv[0]])
eng = QQmlApplicationEngine()
eng.rootContext().setContextProperty("Backend", FakeBackend())
for rel in ("components/CartridgeBar.qml", "components/StatusBar.qml", "components/sidepanel/LibraryTab.qml"):
    eng.load(QUrl.fromLocalFile(os.path.join(root, "src", "qml", rel)))
print("LOADED", len(eng.rootObjects()))
errs = [m for m in msgs if ("Error" in m or "Cannot" in m or "ReferenceError" in m) and "QFontDatabase" not in m]
print("ERRORS", errs[:5])
'''


def test_ui4_5_6_qml_components_compile_cleanly():
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    out = subprocess.run([sys.executable, "-c", _QML_LOAD_SCRIPT, ROOT], capture_output=True, text=True,
                         encoding="utf-8", errors="replace", env=env, timeout=60, cwd=ROOT)
    lines = {l.split(" ", 1)[0]: l.split(" ", 1)[1] for l in out.stdout.splitlines() if " " in l}
    assert lines.get("LOADED") == "3", out.stdout + out.stderr
    assert lines.get("ERRORS") == "[]", lines.get("ERRORS")


def test_played_ago_formatting_and_playlist_played_timestamp():
    from datetime import datetime, timedelta, timezone
    from src.backend.controllers.playlist_manager import PlaylistManager

    now = datetime.now(timezone.utc)
    assert Backend._format_played_ago((now - timedelta(seconds=20)).isoformat()) == "agora"
    assert Backend._format_played_ago((now - timedelta(minutes=15)).isoformat()) == "15 min"
    assert Backend._format_played_ago((now - timedelta(hours=5)).isoformat()) == "5 h"
    assert Backend._format_played_ago((now - timedelta(days=1)).isoformat()) == "1 dia"
    assert Backend._format_played_ago((now - timedelta(days=3)).isoformat()) == "3 dias"
    assert Backend._format_played_ago("") == "—"

    pm = PlaylistManager()
    pm._playlist = [
        {"path": "ai_task://weather", "type": "ai_task", "title": "Previsão", "played_at_str": "13:46:55"},
        {"path": "ai_task://news", "type": "ai_task", "title": "Notícias"},
    ]
    pm._current_index = 1
    fake_player = MagicMock(is_playing=True, duration=30000, position=0)
    rows = pm.get_playlist_formatted(fake_player)
    assert rows[0]["startTime"] == "13:46:55"


def test_voice_engine_uses_queued_signal_not_qtimer_in_thread():
    voice_src = open(
        os.path.join(ROOT, "src", "modules", "ai_voice", "services", "voice_service.py"),
        encoding="utf-8",
    ).read()
    assert "_mainThreadCall.emit" in voice_src
    assert "QTimer.singleShot(0" not in voice_src


def test_weather_narrator_never_mentions_sun_at_night():
    from src.modules.ai_voice.modules.weather.mixins.narrator_mixin import WeatherNarratorMixin

    narrator = WeatherNarratorMixin()
    for desc in ("céu limpo", "parcialmente nublado", "nublado"):
        for _ in range(30):
            text = narrator._get_natural_description(desc, 22.0, is_night=True).lower()
            assert "sol" not in text and "ensolarado" not in text, f"Menção ao sol à noite: {text}"


