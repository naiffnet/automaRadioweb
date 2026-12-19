"""Decks com dois decks, onda clicável e aviso de carimbo (pedido do dono, 15/12/2026).

- Deck 1: clicar/arrastar na onda leva a música para aquele ponto (antecipar).
- Deck 2: clicar na onda escolhe onde a próxima música começa; vale só para
  a próxima execução e passa por cima do cue-in.
- Carimbo no ar abre um aviso por cima do Deck 1 e some quando termina.
- A onda é calculada fora da thread da tela, com cache.
"""

import os
import subprocess
import sys
import threading

from PyQt6.QtCore import QObject, pyqtSignal

from src.backend.mixins import decks as decks_mod
from src.backend.mixins.decks import BackendDecksMixin, build_deck_info, carimbo_title, valid_start_ms
from src.backend.mixins.navigation import BackendNavigationMixin
from src.qml.proxy.base_proxy import BaseProxyMixin
from src.qml.proxy.media_proxy import MediaProxyMixin

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


# ── Início escolhido ───────────────────────────────────────────────────────

def test_valid_start_ms():
    assert valid_start_ms(0, 200000) == 0
    assert valid_start_ms(23000, 200000) == 23000
    assert valid_start_ms(199500, 200000) is None     # colado no fim
    assert valid_start_ms(-5, 200000) is None
    assert valid_start_ms("x", 200000) is None
    assert valid_start_ms(50000, 0) == 50000           # duração desconhecida


def test_deck_info_shows_the_chosen_start():
    info = build_deck_info(1, {"type": "file", "path": "C:/m/a.mp3", "startOffsetMs": 23000}, {"duration": 200})
    assert info["startMs"] == 23000
    assert build_deck_info(1, {"type": "file", "path": "C:/m/a.mp3"})["startMs"] == 0


class _Playlist:
    def __init__(self, items):
        self.items = items
        self.current_index = -1

    def get_next_index(self):
        return 1

    def resolve_path(self, i):
        return self.items[i]["path"]


class _Host(QObject, BackendDecksMixin):
    def __init__(self, items):
        super().__init__()
        self.playlist = _Playlist(items)
        self.pending = []

    def run_on_gui_thread(self, fn):
        self.pending.append(fn)


def test_set_item_start_ms(tmp_path):
    host = _Host([{"type": "file", "path": "C:/nao/existe.mp3"}, {"type": "ai_task", "path": "ai_task://news"}])
    assert host.setItemStartMs(0, 23000) is True
    assert host.playlist.items[0]["startOffsetMs"] == 23000
    assert host.setItemStartMs(0, 0) is True and "startOffsetMs" not in host.playlist.items[0]
    assert host.setItemStartMs(1, 5000) is False        # locução de IA não tem onda
    assert host.setItemStartMs(9, 5000) is False
    assert host.setItemStartMs(0, -1) is False


class _NavHost(BackendNavigationMixin):
    """Só o que playIndex usa, para ver o início escolhido chegar ao player."""

    def __init__(self, items):
        self.playlist = _Playlist(items)
        self.started = []
        self.settings_service = {"carimbosEnabled": False}
        self._carimbo_timer = None

    def _start_item(self, path, category, apply_fade=True, start_override_ms=None):
        self.started.append((path, start_override_ms))
        return "cut"

    def _fetch_elite_markers(self, path):
        pass

    def _update_info(self, path):
        pass


def test_chosen_start_is_used_once_then_forgotten():
    host = _NavHost([{"type": "file", "path": "C:/m/a.mp3", "startOffsetMs": 23000}])
    host.playIndex(0)
    host.playIndex(0)
    assert host.started == [("C:/m/a.mp3", 23000), ("C:/m/a.mp3", None)]


def test_start_override_wins_over_cue_in():
    from src.backend.mixins.audio_helpers import BackendAudioHelpersMixin
    src = open(os.path.join(ROOT, "src", "backend", "mixins", "audio_helpers.py"), encoding="utf-8").read()
    assert "start_override_ms" in src
    body = src[src.index("def _start_item"):]
    assert body.index("start_ms = int(start_override_ms)") < body.index("plan_transition(")
    assert hasattr(BackendAudioHelpersMixin, "_start_item")


# ── Onda em segundo plano, com cache ───────────────────────────────────────

def test_waveform_is_computed_off_the_gui_thread_and_cached(tmp_path, monkeypatch):
    audio = tmp_path / "a.mp3"
    audio.write_bytes(b"ID3")
    calls = []
    import src.audio.analysis as analysis
    monkeypatch.setattr(analysis, "waveform_peaks", lambda p, n: calls.append((p, n, threading.current_thread().name)) or [0.5] * n)
    host = _Host([])
    got = []
    host.deckWaveformReady.connect(lambda p, peaks: got.append((p, len(peaks))))

    host.requestDeckWaveform(str(audio))
    host.requestDeckWaveform(str(audio))          # pedido repetido enquanto calcula: ignorado
    for t in [t for t in threading.enumerate() if t.name == "deck-waveform"]:
        t.join(5)
    while host.pending:
        host.pending.pop(0)()
    assert calls == [(str(audio), BackendDecksMixin.WAVE_POINTS, "deck-waveform")]
    assert got == [(str(audio), BackendDecksMixin.WAVE_POINTS)]

    host.requestDeckWaveform(str(tmp_path / "sumiu.mp3"))   # arquivo inexistente: nada
    assert len(calls) == 1


# ── Carimbo ────────────────────────────────────────────────────────────────

def test_carimbo_title():
    assert carimbo_title("C:/carimbos/Rádio Eldorado FM.mp3") == "Rádio Eldorado FM"
    assert carimbo_title("") == "Carimbo"


def test_play_carimbo_announces_itself():
    from src.backend.mixins.overlay import BackendOverlayMixin

    class _Player:
        is_playing = True
        is_overlay_playing = True

        def set_ducking(self, on):
            pass

        def play_overlay(self, p):
            return True

    class _Timer:
        def start(self, ms):
            pass

    class _CarHost(QObject, BackendOverlayMixin):
        carimboStarted = pyqtSignal(str)

        def __init__(self):
            super().__init__()
            self.player = _Player()
            self._overlay_timer = _Timer()

        def _resolve_carimbo_path(self):
            return "C:/carimbos/Rádio Eldorado FM.mp3"

    host = _CarHost()
    got = []
    host.carimboStarted.connect(got.append)
    host._play_carimbo()
    assert got == ["Rádio Eldorado FM"]


# ── Proxy ──────────────────────────────────────────────────────────────────

class _Inst(QObject):
    deckWaveformReady = pyqtSignal(str, list)
    carimboStarted = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.calls = []

    def requestDeckWaveform(self, p):
        self.calls.append(("wave", p))

    def setItemStartMs(self, i, ms):
        self.calls.append(("start", i, ms))
        return True


class _Proxy(QObject, BaseProxyMixin, MediaProxyMixin):
    def __init__(self, inst):
        super().__init__()
        self._mode = "local"
        self._active_inst = inst
        if inst is not None:
            self._connect_signals(inst)


def test_proxy_forwards_wave_start_and_carimbo():
    inst = _Inst()
    proxy = _Proxy(inst)
    proxy.requestDeckWaveform("a.mp3")
    assert proxy.setItemStartMs(2, 23000) is True
    assert inst.calls == [("wave", "a.mp3"), ("start", 2, 23000)]
    got = []
    proxy.deckWaveformReady.connect(lambda p, k: got.append((p, k)))
    proxy.carimboStarted.connect(lambda t: got.append(t))
    inst.deckWaveformReady.emit("a.mp3", [0.1, 0.2])
    inst.carimboStarted.emit("Vinheta FM")
    assert got == [("a.mp3", [0.1, 0.2]), "Vinheta FM"]
    empty = _Proxy(None)
    empty.requestDeckWaveform("a")
    assert empty.setItemStartMs(0, 1) is False


# ── Tela carregada com Backend falso ───────────────────────────────────────

_SCRIPT = r'''
import os, sys
os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PyQt6.QtCore import (QObject, QMetaObject, Qt, Q_ARG, Q_RETURN_ARG, QUrl, pyqtProperty, pyqtSignal,
                          pyqtSlot, qInstallMessageHandler)
from PyQt6.QtQml import QQmlComponent, QQmlEngine
from PyQt6.QtWidgets import QApplication
msgs = []
qInstallMessageHandler(lambda t, c, m: msgs.append(m))
root = sys.argv[1]

class Fake(QObject):
    currentTrackChanged = pyqtSignal()
    playlistChanged = pyqtSignal()
    playerStateChanged = pyqtSignal()
    playPositionChanged = pyqtSignal()
    deckWaveformReady = pyqtSignal(str, list)
    carimboStarted = pyqtSignal(str)
    overlayElapsed = pyqtSignal(int)
    overlayDuration = pyqtSignal(int)
    overlayTrackFinished = pyqtSignal()
    def __init__(self):
        super().__init__(); self.calls = []; self.start = 0
    @pyqtProperty(bool, notify=playerStateChanged)
    def isPlaying(self): return True
    @pyqtProperty(bool, notify=playerStateChanged)
    def isPaused(self): return False
    @pyqtProperty(int, notify=playPositionChanged)
    def playPosition(self): return 172000
    @pyqtProperty(int, notify=playPositionChanged)
    def duration(self): return 181000
    @pyqtProperty(int, notify=currentTrackChanged)
    def currentIndex(self): return 0
    @pyqtProperty(str, notify=currentTrackChanged)
    def currentTrack(self): return "Gelada e Quente"
    @pyqtSlot(result=int)
    def getNextIndex(self): return 1
    @pyqtSlot(int, result="QVariant")
    def getDeckInfo(self, i):
        if i == 0:
            return {"valid": True, "index": 0, "title": "Gelada e Quente", "artist": "Brilha Som", "type": "musica",
                    "typeLabel": "Música", "path": "C:/m/gelada.mp3", "durationMs": 181000, "introMs": 14000,
                    "segueMs": 163000, "lufs": -14.0, "rating": 0, "fixedTime": "", "canEditCues": True,
                    "canPrelisten": True, "coverUrl": "", "startMs": 0}
        return {"valid": True, "index": 1, "title": "Mulheres Parte 1", "artist": "Corpo_Alma", "type": "musica",
                "typeLabel": "Música", "path": "C:/m/mulheres.mp3", "durationMs": 215000, "introMs": 9000,
                "segueMs": 0, "lufs": None, "rating": 0, "fixedTime": "", "canEditCues": True,
                "canPrelisten": True, "coverUrl": "", "startMs": self.start}
    @pyqtSlot(result=list)
    def getLiveLevels(self): return [0.0, 0.0]
    @pyqtSlot(str)
    def requestDeckWaveform(self, p): self.calls.append(("wave", p))
    @pyqtSlot(int)
    def requestSeek(self, ms): self.calls.append(("seek", ms))
    @pyqtSlot(int, int, result=bool)
    def setItemStartMs(self, i, ms):
        self.calls.append(("start", i, ms)); self.start = ms; return True
    @pyqtSlot()
    def stopOverlay(self): self.calls.append(("stopOverlay",))

app = QApplication([])
engine = QQmlEngine()
fake = Fake()
engine.rootContext().setContextProperty("Backend", fake)
comp = QQmlComponent(engine, QUrl.fromLocalFile(os.path.join(root, "src", "qml", "components", "DeckArea.qml")))
obj = comp.create()
print("STATUS", comp.status() == QQmlComponent.Status.Ready, obj is not None)
if obj is None:
    print("ERR", comp.errorString().replace("\n", " | ")); sys.exit(0)
obj.setProperty("width", 1428); obj.setProperty("height", 218)

def value(name, *args):
    return QMetaObject.invokeMethod(obj, name, Qt.ConnectionType.DirectConnection, Q_RETURN_ARG("QVariant"),
                                    *[Q_ARG("QVariant", a) for a in args])

fake.deckWaveformReady.emit("C:/m/gelada.mp3", [0.5] * 160)
peaks = obj.property("airPeaks"); peaks = peaks.toVariant() if hasattr(peaks, "toVariant") else peaks
print("PEAKS", len(peaks))
print("STAGES", [value("remainingStage", ms) for ms in (60000, 20000, 9000, -1)])
print("STAGE_NOW", value("remainingStage", value("remaining")))
print("CLOCK", value("clockIn", 9000, 1765800000000 - 1765800000000 % 86400000 + 3600000 * 14 + 60000 * 32))
value("seekAir", 999999); value("seekAir", 30000)
print("START", value("setNextStart", 23000))
info = obj.property("nextInfo"); info = info.toVariant() if hasattr(info, "toVariant") else info
print("NEXTSTART", info["startMs"])
value("setNextStart", 0)
pop = obj.findChild(QObject, "carimboPopup")
print("POP0", pop.property("visible"))
fake.carimboStarted.emit("Rádio Eldorado FM"); fake.overlayDuration.emit(5000); fake.overlayElapsed.emit(3000)
print("POP1", pop.property("visible"), obj.property("carimboTitle"), obj.property("carimboElapsedMs"))
fake.overlayTrackFinished.emit()
print("POP2", pop.property("visible"))
fake.carimboStarted.emit("Outro"); value("cutCarimbo")
print("POP3", pop.property("visible"))
print("CALLS", [c for c in fake.calls if c[0] != "wave"])
print("WAVES", sorted({c[1] for c in fake.calls if c[0] == "wave"}))
print("FOUND", all(obj.findChild(QObject, n) is not None for n in ("deckAir", "deckNext", "airProgress", "nextWave", "airRemaining", "stopButton")))
print("NOOVERLAY", obj.findChild(QObject, "deckOverlay") is None)
print("WARN", [m for m in msgs if "DeckArea" in m][:5])
'''


def test_deck_area_waves_start_point_and_carimbo_popup():
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    out = subprocess.run([sys.executable, "-c", _SCRIPT, ROOT], capture_output=True, text=True,
                         encoding="utf-8", errors="replace", env=env, timeout=120, cwd=ROOT)
    lines = {l.split(" ", 1)[0]: l.split(" ", 1)[1] for l in out.stdout.splitlines() if " " in l}
    assert lines.get("STATUS") == "True True", out.stdout[-3000:] + out.stderr[-3000:]
    assert lines["PEAKS"] == "160"
    assert lines["STAGES"] == "['normal', 'warn', 'end', 'normal']"
    assert lines["STAGE_NOW"] == "end"                     # 181 s - 172 s = 9 s
    assert lines["CLOCK"].count(":") == 2 and len(lines["CLOCK"]) == 8
    assert lines["START"] == "True" and lines["NEXTSTART"] == "23000"
    assert lines["POP0"] == "False"
    assert lines["POP1"] == "True Rádio Eldorado FM 3000"
    assert lines["POP2"] == "False" and lines["POP3"] == "False"
    # seek fica meio segundo antes do fim; depois o ponto pedido; início escolhido e volta ao normal
    assert lines["CALLS"] == ("[('seek', 180500), ('seek', 30000), ('start', 1, 23000), ('start', 1, 0), "
                              "('stopOverlay',)]")
    assert lines["WAVES"] == "['C:/m/gelada.mp3', 'C:/m/mulheres.mp3']"
    assert lines["FOUND"] == "True" and lines["NOOVERLAY"] == "True"
    assert lines["WARN"] == "[]", lines["WARN"]
