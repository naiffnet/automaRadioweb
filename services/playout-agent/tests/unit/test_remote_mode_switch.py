"""Regression tests for LOCAL <-> SYNC (RemoteBackendClient) mode switching.

Covers:
- Thread-safe marshaling of Socket.IO callbacks onto the Qt GUI thread (_guiInvoke).
- No catch-all __getattr__ breaking getattr(..., default) / PyQt6 property type conversions.
- Complete Pro 2 property & slot coverage on RemoteBackendClient + BackendProxy.
- Clean signal disconnection when toggling local <-> remote and clean close().
"""

import os
import sys
import threading
import types

import pytest
from PyQt6.QtCore import QObject, QThread, pyqtSignal
from PyQt6.QtGui import QGuiApplication


def _install_fake_socketio(monkeypatch):
    """Install a lightweight socketio stub so tests run even when _ssl.pyd is policy-blocked."""

    class FakeClient:
        def __init__(self, **kwargs):
            self.connected = False
            self.handlers = {}
            self.emitted = []
            self.connect_urls = []
            self.disconnect_calls = 0

        def on(self, event):
            def decorator(fn):
                self.handlers[event] = fn
                return fn
            return decorator

        def connect(self, url, wait_timeout=5):
            self.connect_urls.append(url)
            self.connected = True
            if "connect" in self.handlers:
                self.handlers["connect"]()

        def disconnect(self):
            self.disconnect_calls += 1
            was = self.connected
            self.connected = False
            if was and "disconnect" in self.handlers:
                self.handlers["disconnect"]()

        def emit(self, event, data=None):
            if not self.connected:
                raise RuntimeError("not connected")
            self.emitted.append((event, data))

    fake_mod = types.ModuleType("socketio")
    fake_mod.Client = FakeClient
    monkeypatch.setitem(sys.modules, "socketio", fake_mod)
    sys.modules.pop("src.network.SocketClient", None)
    return FakeClient


@pytest.fixture
def qt_app():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QGuiApplication.instance()
    if app is None:
        app = QGuiApplication([])
    app.setQuitOnLastWindowClosed(False)
    return app


def test_remote_client_has_no_catchall_getattr_and_all_pro2_props_are_typed(monkeypatch, qt_app):
    _install_fake_socketio(monkeypatch)
    from src.network.SocketClient import RemoteBackendClient
    from main_qml import BackendProxy

    proxy = BackendProxy.__new__(BackendProxy)
    QObject.__init__(proxy)
    proxy._mode = "remote"
    proxy._local_backend = None
    proxy._remote_client = RemoteBackendClient()
    proxy._active_inst = proxy._remote_client
    proxy._remote_url = "http://localhost:5000"
    proxy._connect_signals(proxy._active_inst)

    # Missing attributes must raise AttributeError, not return mock functions.
    assert not hasattr(proxy._remote_client, "nonExistentPro2Field")
    assert getattr(proxy._remote_client, "nonExistentPro2Field", "fallback") == "fallback"

    # Every Pro 2 proxy property must return a concrete Qt-compatible type.
    assert isinstance(proxy.playoutMode, str) and proxy.playoutMode == "AUTO"
    assert isinstance(proxy.stopAfterCurrent, bool) and proxy.stopAfterCurrent is False
    assert isinstance(proxy.overlayDeckPath, str)
    assert isinstance(proxy.explorerPath, str)
    assert isinstance(proxy.songAnnouncerEnabled, bool)
    assert isinstance(proxy.vinhetasEnabled, bool)
    assert isinstance(proxy.vinhetasPath, str)
    assert isinstance(proxy.carimbosEnabled, bool)
    assert isinstance(proxy.carimbosPath, str)
    assert isinstance(proxy.carimbosOffset, int)
    assert isinstance(proxy.currentTrack, str)
    assert isinstance(proxy.nextTrackName, str)
    assert isinstance(proxy.cartridgeActiveIndex, int)
    assert isinstance(proxy.cartridgeProgress, float)
    assert proxy.userService is None
    assert proxy.syncService is None
    assert proxy.audioEngineer is None
    assert proxy.weather_forecast is not None
    assert proxy.stationService is not None

    # Every Pro 2 proxy slot must succeed even while disconnected (no BadNamespaceError / TypeError).
    assert proxy.getNextIndex() == -1
    deck = proxy.getDeckInfo(0)
    assert isinstance(deck, dict) and deck["valid"] is False
    assert proxy.getCartridgePage() == 0
    assert proxy.getCartridgePageCount() == 5
    assert proxy.getCartridgeHookMode() is False
    assert len(proxy.getCartridgePageNames()) == 5
    assert proxy.getLibraryCategories() == ["Todas"]
    assert proxy.searchLibraryByCategory("Todas", "") == []
    status = proxy.getSystemStatus()
    assert isinstance(status, dict) and "linkActive" in status and status["linkActive"] is False
    assert proxy.dropItemToPlaylist("C:/music/song.mp3", False, 0) is False  # disconnected -> False, no crash
    assert proxy.isItemFixedTime(0) is False
    assert proxy.getWaveform("a.mp3", 32) == []
    assert proxy.getCuePoints("a.mp3") == {}
    proxy.play()
    proxy.stopSlot(0)
    proxy.loadSlot(0, "a.mp3")
    proxy.discardThemePreview()


def test_remote_client_marshals_socket_callbacks_to_gui_thread(monkeypatch, qt_app):
    _install_fake_socketio(monkeypatch)
    from src.network.SocketClient import RemoteBackendClient

    client = RemoteBackendClient()
    gui_thread = QThread.currentThread()
    observed_threads = []

    client.playlistChanged.connect(lambda: observed_threads.append(QThread.currentThread()))

    payload = {
        "isPlaying": True,
        "isPaused": False,
        "volume": 85,
        "currentTrack": "O Sal da Terra",
        "currentArtist": "Beto Guedes",
        "nextTrack": "Maria, Maria",
        "currentIndex": 0,
        "playlist": [
            {"title": "O Sal da Terra", "artist": "Beto Guedes", "path": "a.mp3", "category": "musica", "type": "file"},
            {"title": "Maria, Maria", "artist": "Milton Nascimento", "path": "b.mp3", "category": "musica", "type": "file"},
        ],
    }

    worker_error = []

    def bg_emit():
        try:
            client.sio.handlers["state_update"](payload)
        except Exception as exc:
            worker_error.append(exc)

    t = threading.Thread(target=bg_emit)
    t.start()
    t.join(timeout=5)
    assert not worker_error

    # Process queued Qt signals on GUI thread.
    for _ in range(5):
        qt_app.processEvents()

    assert observed_threads == [gui_thread]
    assert client.currentTrack == "O Sal da Terra"
    assert client.nextTrackName == "Maria, Maria"
    assert client.getNextIndex() == 1
    deck1 = client.getDeckInfo(0)
    assert deck1["valid"] is True and deck1["title"] == "O Sal da Terra"
    deck2 = client.getDeckInfo(1)
    assert deck2["valid"] is True and deck2["title"] == "Maria, Maria"


def test_proxy_mode_switch_disconnects_old_signals_and_closes_both(monkeypatch, qt_app):
    _install_fake_socketio(monkeypatch)
    from src.network.SocketClient import RemoteBackendClient
    from main_qml import BackendProxy

    class StubLocalBackend(QObject):
        playerStateChanged = pyqtSignal()
        currentTrackChanged = pyqtSignal()
        playlistChanged = pyqtSignal()
        cartridgeChanged = pyqtSignal()
        eventsChanged = pyqtSignal()
        historyChanged = pyqtSignal()
        settingsChanged = pyqtSignal()
        playoutModeChanged = pyqtSignal(str)
        stopAfterCurrentChanged = pyqtSignal(bool)

        def __init__(self):
            super().__init__()
            self.stopped = 0
            self.closed = 0
            self.playoutMode = "AUTO"
            self.stopAfterCurrent = False

        def stop(self):
            self.stopped += 1

        def close(self):
            self.closed += 1

    local = StubLocalBackend()
    remote = RemoteBackendClient()

    proxy = BackendProxy.__new__(BackendProxy)
    QObject.__init__(proxy)
    proxy._mode = "local"
    proxy._local_backend = local
    proxy._remote_client = remote
    proxy._active_inst = local
    proxy._remote_url = None
    proxy._connect_signals(local)

    # Track proxy playerStateChanged emissions.
    hits = []
    proxy.playerStateChanged.connect(lambda: hits.append(proxy.currentMode))

    # Switch to remote -> local signal must no longer forward through proxy.
    proxy.switchToRemote("http://127.0.0.1:5000")
    hits.clear()
    local.playerStateChanged.emit()
    assert hits == []
    assert local.stopped == 1

    # Switch back to local -> local signal forwards exactly ONCE (not duplicated).
    proxy.switchToLocal()
    hits.clear()
    local.playerStateChanged.emit()
    assert hits == ["local"]

    # Close must close both remote and local cleanly.
    proxy.close()
    assert local.closed == 1


def test_pro2_qml_views_survive_switch_to_remote(monkeypatch, qt_app):
    """Load real Pro 2 QML views against BackendProxy in remote mode (no crash or warnings)."""
    _install_fake_socketio(monkeypatch)
    from pathlib import Path
    from PyQt6.QtCore import QUrl
    from PyQt6.QtGui import QGuiApplication
    from PyQt6.QtQml import QQmlComponent, QQmlEngine
    from src.network.SocketClient import RemoteBackendClient
    from main_qml import BackendProxy

    gui_app = QGuiApplication.instance()
    if not isinstance(gui_app, QGuiApplication):
        pytest.skip("QGuiApplication required for QML rendering test")

    proxy = BackendProxy.__new__(BackendProxy)
    QObject.__init__(proxy)
    proxy._mode = "remote"
    proxy._local_backend = None
    proxy._remote_client = RemoteBackendClient()
    proxy._active_inst = proxy._remote_client
    proxy._remote_url = "http://127.0.0.1:5000"
    proxy._connect_signals(proxy._active_inst)

    engine = QQmlEngine()
    warnings = []
    engine.warnings.connect(lambda ws: warnings.extend(w.toString() for w in ws))
    engine.rootContext().setContextProperty("Backend", proxy)
    qml_root = Path(__file__).resolve().parents[2] / "src" / "qml"

    for rel in [
        "components/OperatorToolbar.qml",
        "components/DeckArea.qml",
        "components/CartridgeBar.qml",
        "components/StatusBar.qml",
        "components/PlaylistView.qml",
        "components/sidepanel/LibraryTab.qml",
    ]:
        comp = QQmlComponent(engine, QUrl.fromLocalFile(str(qml_root / rel)))
        assert comp.status() == QQmlComponent.Status.Ready, f"{rel}: {comp.errorString()}"
        obj = comp.create()
        assert obj is not None, f"Failed to instantiate {rel} in remote mode"
        gui_app.processEvents()
        obj.deleteLater()
    gui_app.processEvents()
    assert not warnings, f"QML warnings in remote mode: {warnings}"

