"""End-to-end Qt Quick mouse drag-and-drop test on the real MainContent.qml.

Dispatches real QMouseEvent (Press -> Move -> Release) across a live offscreen
QQuickWindow to verify:
- Dragging a folder from Arquivos into Playlist invokes dropItemToPlaylist(..., True, idx)
- Dragging a song from Arquivos into Playlist invokes dropItemToPlaylist(..., False, idx)
- Dragging a song from Biblioteca into Playlist invokes dropItemToPlaylist(..., False, idx)
- Releasing outside Playlist cancels cleanly without inserting anything.
"""

import os
from pathlib import Path

import pytest
from PyQt6.QtCore import QEvent, QObject, QPointF, Qt, QUrl, pyqtProperty, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QGuiApplication, QMouseEvent
from PyQt6.QtQml import QQmlApplicationEngine
from PyQt6.QtQuick import QQuickItem
from PyQt6.QtTest import QTest

from src.backend.models import PlaylistModel


class _StubWeather(QObject):
    changed = pyqtSignal()

    @pyqtProperty(bool, notify=changed)
    def hasData(self):
        return False

    @pyqtProperty(str, notify=changed)
    def currentIcon(self):
        return ""

    @pyqtProperty(int, notify=changed)
    def currentTemp(self):
        return 22


class _StubStation(QObject):
    profileChanged = pyqtSignal()

    @pyqtProperty("QVariant", notify=profileChanged)
    def profile(self):
        return {"identidade": {"logo_principal": ""}, "empresa": {"nome_fantasia": "Teste"}}

    @pyqtSlot(result="QVariant")
    def getProfile(self):
        return self.profile


class _DragTestBackend(QObject):
    playlistChanged = pyqtSignal()
    playerStateChanged = pyqtSignal()
    currentTrackChanged = pyqtSignal()
    playPositionChanged = pyqtSignal()
    historyChanged = pyqtSignal()
    cartridgeChanged = pyqtSignal()
    settingsChanged = pyqtSignal()
    rankingChanged = pyqtSignal()
    explorerPathChanged = pyqtSignal()
    prelistenStarted = pyqtSignal(str)
    prelistenEnded = pyqtSignal()
    eventsChanged = pyqtSignal()
    controlsLockedChanged = pyqtSignal(bool)
    newsUpdatingChanged = pyqtSignal(bool)
    initProgressChanged = pyqtSignal()
    locutorModeChanged = pyqtSignal(bool)
    weatherCityChanged = pyqtSignal(str)
    newsUpdated = pyqtSignal()
    streamingErrorChanged = pyqtSignal(str)
    modeChanged = pyqtSignal(str)
    playoutModeChanged = pyqtSignal(str)
    stopAfterCurrentChanged = pyqtSignal(bool)
    overlayDeckChanged = pyqtSignal()
    overlayProgress = pyqtSignal(float)
    overlayElapsed = pyqtSignal(int)
    overlayDuration = pyqtSignal(int)
    overlayTrackFinished = pyqtSignal()
    spokenTextFinished = pyqtSignal(bool, str)
    cartridgeActiveIndexChanged = pyqtSignal(int)
    cartridgeProgressChanged = pyqtSignal(float)
    categoryRequested = pyqtSignal(str, str, str)
    explorerDataChanged = pyqtSignal(list)

    def __init__(self, explorer_items, library_items):
        super().__init__()
        self._explorer_items = explorer_items
        self._library_items = library_items
        self._playlist_model = PlaylistModel()
        self._weather = _StubWeather(self)
        self._station = _StubStation(self)
        self.dropped = []

    @pyqtProperty(str, notify=modeChanged)
    def currentMode(self): return "local"
    @pyqtProperty(bool, notify=playerStateChanged)
    def isPlaying(self): return False
    @pyqtProperty(bool, notify=playerStateChanged)
    def isPaused(self): return False
    @pyqtProperty(int, notify=playerStateChanged)
    def volume(self): return 100
    @pyqtProperty(bool, notify=locutorModeChanged)
    def isLocutorMode(self): return False
    @pyqtProperty(str, notify=currentTrackChanged)
    def currentTrack(self): return ""
    @pyqtProperty(str, notify=currentTrackChanged)
    def currentTrackPath(self): return ""
    @pyqtProperty(str, notify=currentTrackChanged)
    def currentArtist(self): return ""
    @pyqtProperty(str, notify=currentTrackChanged)
    def nextTrackName(self): return ""
    @pyqtProperty(int, notify=currentTrackChanged)
    def currentIndex(self): return -1
    @pyqtProperty(int, notify=playPositionChanged)
    def playPosition(self): return 0
    @pyqtProperty(int, notify=playPositionChanged)
    def duration(self): return 0
    @pyqtProperty(bool, notify=controlsLockedChanged)
    def controlsLocked(self): return False
    @pyqtProperty(str, notify=playoutModeChanged)
    def playoutMode(self): return "AUTO"
    @pyqtProperty(bool, notify=stopAfterCurrentChanged)
    def stopAfterCurrent(self): return False
    @pyqtProperty(str, notify=overlayDeckChanged)
    def overlayDeckPath(self): return ""
    @pyqtProperty(int, notify=cartridgeActiveIndexChanged)
    def cartridgeActiveIndex(self): return -1
    @pyqtProperty(float, notify=cartridgeProgressChanged)
    def cartridgeProgress(self): return 0.0
    @pyqtProperty("QVariant", notify=playlistChanged)
    def playlistModel(self): return self._playlist_model
    @pyqtProperty("QVariant", notify=settingsChanged)
    def settings(self): return {"masterFolder": "D:/MUSICAS"}
    @pyqtProperty(str, notify=settingsChanged)
    def themeName(self): return "obsidian"
    @pyqtProperty(str, notify=settingsChanged)
    def stationName(self): return "Teste"
    @pyqtProperty(int, notify=initProgressChanged)
    def initProgress(self): return 100
    @pyqtProperty(bool, notify=newsUpdatingChanged)
    def newsUpdating(self): return False
    @pyqtProperty(bool, notify=settingsChanged)
    def songAnnouncerEnabled(self): return False
    @pyqtProperty(bool, notify=settingsChanged)
    def vinhetasEnabled(self): return False
    @pyqtProperty(str, notify=settingsChanged)
    def vinhetasPath(self): return ""
    @pyqtProperty(bool, notify=settingsChanged)
    def carimbosEnabled(self): return False
    @pyqtProperty(str, notify=settingsChanged)
    def carimbosPath(self): return ""
    @pyqtProperty(int, notify=settingsChanged)
    def carimbosOffset(self): return 5
    @pyqtProperty(str, notify=explorerPathChanged)
    def explorerPath(self): return "D:/MUSICAS"
    @pyqtProperty(str, notify=streamingErrorChanged)
    def streamingError(self): return ""
    @pyqtProperty(QObject, constant=True)
    def weather_forecast(self): return self._weather
    @pyqtProperty(QObject, constant=True)
    def stationService(self): return self._station
    @pyqtProperty(QObject, constant=True)
    def audioEngineer(self): return None
    @pyqtProperty(QObject, constant=True)
    def streamingService(self): return None
    @pyqtProperty(QObject, constant=True)
    def networkService(self): return None
    @pyqtProperty(QObject, constant=True)
    def player(self): return None
    @pyqtProperty(QObject, constant=True)
    def userService(self): return None
    @pyqtProperty(QObject, constant=True)
    def syncService(self): return None
    @pyqtProperty("QVariant", constant=True)
    def inputDevices(self): return []

    @pyqtSlot(str, str, str, result=list)
    def listDir(self, path, search="", mode="all"):
        return list(self._explorer_items)

    @pyqtSlot(result=list)
    def getLibraryCategories(self):
        return ["Todas", "Axé"]

    @pyqtSlot(str, str, result=list)
    def searchLibraryByCategory(self, cat, q):
        return list(self._library_items)

    @pyqtSlot(str, bool, int, result=bool)
    def dropItemToPlaylist(self, path, is_folder, index=-1):
        self.dropped.append((path, bool(is_folder), int(index)))
        return True

    @pyqtSlot(result=int)
    def getNextIndex(self): return -1
    @pyqtSlot(int, result="QVariant")
    def getDeckInfo(self, idx): return {"valid": False, "index": idx}
    @pyqtSlot(result=list)
    def getHistory(self): return []
    @pyqtSlot(result=list)
    def getCartridges(self): return []
    @pyqtSlot(result=list)
    def getEvents(self): return []
    @pyqtSlot(result=list)
    def getDailyQueue(self): return []
    @pyqtSlot(result=list)
    def getDailyQueueFull(self): return []
    @pyqtSlot(result=list)
    def getNewsCategories(self): return []
    @pyqtSlot(str, str, list, str, result=list)
    def getFilteredNews(self, c, k, p, r): return []
    @pyqtSlot(result=list)
    def getTopRanking(self): return []
    @pyqtSlot(result=int)
    def getCartridgePage(self): return 0
    @pyqtSlot(result=int)
    def getCartridgePageCount(self): return 5
    @pyqtSlot(result=bool)
    def getCartridgeHookMode(self): return False
    @pyqtSlot(result=list)
    def getCartridgePageNames(self): return ["Efeitos", "Vinhetas", "Programa", "P4", "P5"]
    @pyqtSlot(result="QVariant")
    def getSystemStatus(self): return {"emergencyOk": True}
    @pyqtSlot(result=list)
    def getLiveLevels(self): return [0.0, 0.0]
    @pyqtSlot(str, int, result=list)
    def getWaveform(self, p, n): return []
    @pyqtSlot(result=bool)
    def isPrelistenPlaying(self): return False
    @pyqtSlot(result=int)
    def getPrelistenPosition(self): return 0
    @pyqtSlot(result=int)
    def getPrelistenDuration(self): return 1
    @pyqtSlot(result=str)
    def getPrelistenFile(self): return ""
    @pyqtSlot(result=list)
    def getAudioDevices(self): return []
    @pyqtSlot(result=str)
    def getPlaylistOutputDevice(self): return ""
    @pyqtSlot(result=list)
    def getPrelistenDevices(self): return []
    @pyqtSlot(result=int)
    def getPrelistenDeviceId(self): return 0
    @pyqtSlot(result=str)
    def getMicrophoneDevice(self): return ""
    @pyqtSlot(result=list)
    def getAiVoices(self): return []
    @pyqtSlot(str, result=int)
    def getRating(self, p): return 0


def _mouse_drag(app, window, start: QPointF, end: QPointF, steps: int = 8):
    press = QMouseEvent(
        QEvent.Type.MouseButtonPress,
        start,
        start,
        Qt.MouseButton.LeftButton,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    app.sendEvent(window, press)
    app.processEvents()

    for step in range(1, steps + 1):
        t = step / steps
        pt = QPointF(start.x() + (end.x() - start.x()) * t, start.y() + (end.y() - start.y()) * t)
        move = QMouseEvent(
            QEvent.Type.MouseMove,
            pt,
            pt,
            Qt.MouseButton.NoButton,
            Qt.MouseButton.LeftButton,
            Qt.KeyboardModifier.NoModifier,
        )
        app.sendEvent(window, move)
        app.processEvents()

    release = QMouseEvent(
        QEvent.Type.MouseButtonRelease,
        end,
        end,
        Qt.MouseButton.LeftButton,
        Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier,
    )
    app.sendEvent(window, release)
    app.processEvents()


def _find_visual(root, object_name):
    if root is None:
        return None
    if root.objectName() == object_name:
        return root
    if hasattr(root, "childItems"):
        for ch in root.childItems():
            found = _find_visual(ch, object_name)
            if found is not None:
                return found
    return None


def _item_center_in_window(item) -> QPointF:
    return item.mapToScene(QPointF(item.width() / 2.0, item.height() / 2.0))


def test_real_mouse_drag_folder_and_song_to_playlist():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QGuiApplication.instance() or QGuiApplication([])
    app.setQuitOnLastWindowClosed(False)

    backend = _DragTestBackend(
        explorer_items=[
            {"name": "Axe", "path": "D:/MUSICAS/Axe", "isFolder": True, "duration": ""},
            {"name": "Zaira - Solteiro.mp3", "path": "D:/MUSICAS/Axe/Zaira.mp3", "isFolder": False, "duration": "03:20"},
        ],
        library_items=[
            {"artist": "Ara Ketu", "title": "Cobertor", "path": "D:/MUSICAS/Axe/Cobertor.mp3", "duration": "03:45", "lastPlayed": "—"},
        ],
    )

    qml_dir = Path(__file__).resolve().parents[2] / "src" / "qml"
    engine = QQmlApplicationEngine()
    warnings = []
    engine.warnings.connect(lambda ws: warnings.extend(w.toString() for w in ws))
    engine.rootContext().setContextProperty("Backend", backend)

    wrapper_qml = """
    import QtQuick
    import QtQuick.Controls.Basic
    import "."

    ApplicationWindow {
        width: 1280
        height: 760
        visible: true
        MainContent {
            id: mainContent
            anchors.fill: parent
        }
    }
    """
    engine.loadData(wrapper_qml.encode("utf-8"), QUrl.fromLocalFile(str(qml_dir / "TestHost.qml")))
    assert engine.rootObjects(), f"Failed to load MainContent host: {warnings}"
    win = engine.rootObjects()[0]
    win.show()
    QTest.qWait(100)

    side_panel = win.findChild(QQuickItem, "sidePanel")
    drop_area = win.findChild(QQuickItem, "playlistDropArea")
    drag_session = win.findChild(QObject, "dragSession")
    drag_ghost = win.findChild(QQuickItem, "dragGhost")
    assert side_panel is not None
    assert drop_area is not None
    assert drag_session is not None
    assert drag_ghost is not None

    drop_center = _item_center_in_window(drop_area)

    # 1. Switch to Arquivos tab (index 1) and drag the FOLDER ("Axe") into Playlist
    side_panel.setProperty("currentTab", 1)
    QTest.qWait(100)

    folder_row = _find_visual(win.contentItem(), "explorerFolderRow")
    file_row = _find_visual(win.contentItem(), "explorerFileRow")
    assert folder_row is not None and file_row is not None, f"Missing explorer rows; warnings={warnings}"

    folder_start = _item_center_in_window(folder_row)
    # Check mid-drag ghost visibility & overPlaylist state
    press = QMouseEvent(QEvent.Type.MouseButtonPress, folder_start, folder_start, Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
    app.sendEvent(win, press)
    app.processEvents()
    move_over = QMouseEvent(QEvent.Type.MouseMove, drop_center, drop_center, Qt.MouseButton.NoButton, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
    app.sendEvent(win, move_over)
    app.processEvents()
    assert drag_session.property("active") is True
    assert drag_ghost.property("visible") is True
    assert drag_session.property("overPlaylist") is True
    assert drag_session.property("isFolder") is True

    release = QMouseEvent(QEvent.Type.MouseButtonRelease, drop_center, drop_center, Qt.MouseButton.LeftButton, Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier)
    app.sendEvent(win, release)
    app.processEvents()

    assert drag_session.property("active") is False
    assert drag_ghost.property("visible") is False
    assert backend.dropped[-1] == ("D:/MUSICAS/Axe", True, 0)

    # 2. Drag the SONG from Arquivos into Playlist
    _mouse_drag(app, win, _item_center_in_window(file_row), drop_center)
    assert backend.dropped[-1] == ("D:/MUSICAS/Axe/Zaira.mp3", False, 0)

    # 3. Drag the FOLDER and release OUTSIDE Playlist -> must NOT insert
    count_before = len(backend.dropped)
    outside_pt = QPointF(folder_start.x() + 40, folder_start.y() + 40)
    _mouse_drag(app, win, folder_start, outside_pt)
    assert len(backend.dropped) == count_before

    # 4. Switch to Biblioteca tab (index 0) and drag a SONG into Playlist
    side_panel.setProperty("currentTab", 0)
    QTest.qWait(100)
    lib_row = _find_visual(win.contentItem(), "libraryTrackRow")
    assert lib_row is not None
    _mouse_drag(app, win, _item_center_in_window(lib_row), drop_center)
    assert backend.dropped[-1] == ("D:/MUSICAS/Axe/Cobertor.mp3", False, 0)

    win.hide()
    win.deleteLater()
    engine.deleteLater()
    app.sendPostedEvents(None, int(QEvent.Type.DeferredDelete))
    app.processEvents()
    QTest.qWait(20)
    app.sendPostedEvents(None, int(QEvent.Type.DeferredDelete))
    app.processEvents()
