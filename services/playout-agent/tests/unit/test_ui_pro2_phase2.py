"""Layout Pro 2, fase UI-2: decks no ar / próximo / sobreposição e VU.

Também cobre o que o proxy não repassava e a tela nova passou a usar:
editor de cues (getCuePoints/getWaveform/saveCuePoints) e os sinais de
progresso da sobreposição.
"""

import os
import subprocess
import sys

from PyQt6.QtCore import QObject, pyqtSignal

from src.backend.mixins.decks import BackendDecksMixin, build_deck_info, empty_deck_info
from src.qml.proxy.base_proxy import BaseProxyMixin
from src.qml.proxy.media_proxy import MediaProxyMixin

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
QML = os.path.join(ROOT, "src", "qml")


# ── Dados do deck ──────────────────────────────────────────────────────────

def test_file_item_uses_tags_cues_rating_and_fixed_time():
    item = {"type": "file", "path": "C:/m/sal.mp3", "category": "musica"}
    info = build_deck_info(2, item, {"title": "O Sal da Terra", "artist": "Beto Guedes", "duration": 245.4},
                           {"cue_in_ms": 100, "intro_ms": 14000, "segue_ms": 230000, "lufs": -14.2},
                           rating=4, fixed=("hard", "14:00:00"))
    assert info["valid"] and info["index"] == 2
    assert (info["title"], info["artist"], info["typeLabel"]) == ("O Sal da Terra", "Beto Guedes", "Música")
    assert info["durationMs"] == 245400
    assert (info["cueInMs"], info["introMs"], info["segueMs"], info["lufs"]) == (100, 14000, 230000, -14.2)
    assert info["rating"] == 4
    assert (info["timingMode"], info["fixedTime"]) == ("hard", "14:00:00")
    assert info["canEditCues"] and info["canPrelisten"]


def test_unanalysed_file_shows_no_invented_cues():
    info = build_deck_info(0, {"type": "file", "path": "C:/m/x.mp3"}, {"duration": 0}, None)
    assert info["title"] == "x"
    assert (info["durationMs"], info["introMs"], info["segueMs"], info["lufs"]) == (0, 0, 0, None)


def test_ai_task_and_dynamic_items():
    ai = build_deck_info(1, {"type": "ai_task", "path": "ai_task://weather", "title": ""})
    assert (ai["title"], ai["artist"], ai["typeLabel"]) == ("Previsão do tempo", "Voz gerada", "Locução IA")
    assert not ai["canEditCues"] and not ai["canPrelisten"] and ai["durationMs"] == 0
    rnd = build_deck_info(3, {"type": "random_folder", "path": "C:/m", "title": "Pasta MPB", "category": "musica"})
    assert rnd["title"] == "Pasta MPB" and rnd["artist"] == "Escolhido na hora de tocar"
    assert not rnd["canPrelisten"]
    com = build_deck_info(4, {"type": "file", "path": "C:/c.mp3", "category": "comercial"}, {"title": "Padaria"})
    assert com["typeLabel"] == "Comercial"


def test_missing_item_is_an_empty_deck():
    assert build_deck_info(5, None) == empty_deck_info(5)
    assert empty_deck_info()["valid"] is False


class _Playlist:
    def __init__(self, items, nxt):
        self.items = items
        self._n = nxt

    def get_next_index(self):
        return self._n


class _Host(QObject, BackendDecksMixin):
    def __init__(self, items, nxt=1):
        super().__init__()
        self.playlist = _Playlist(items, nxt)
        self.played = []

    def getRating(self, path):
        return 3

    def playOverlayFile(self, path, as_run_category=None):
        self.played.append(path)


def test_backend_deck_slots(tmp_path):
    host = _Host([{"type": "ai_task", "path": "ai_task://news", "title": "Giro"}], nxt=0)
    assert host.getNextIndex() == 0
    assert host.getDeckInfo(0)["title"] == "Giro"
    assert host.getDeckInfo(7)["valid"] is False
    assert host.getDeckInfo(-1)["valid"] is False


def test_overlay_deck_only_accepts_existing_audio(tmp_path):
    host = _Host([])
    changed = []
    host.overlayDeckChanged.connect(lambda: changed.append(True))
    audio = tmp_path / "chamada.mp3"
    audio.write_bytes(b"ID3")
    text = tmp_path / "nota.txt"
    text.write_text("x")

    assert host.playOverlayDeck() is False            # nada carregado
    assert host.setOverlayDeckPath(str(text)) is False
    assert host.setOverlayDeckPath(str(tmp_path / "sumiu.mp3")) is False
    assert host.overlayDeckPath == ""
    assert host.setOverlayDeckPath(str(audio)) is True
    assert host.overlayDeckPath == str(audio) and changed == [True]
    assert host.playOverlayDeck() is True and host.played == [str(audio)]
    audio.unlink()                                     # arquivo apagado depois de carregar
    assert host.playOverlayDeck() is False and host.played == [str(audio)]


def test_backend_class_has_the_deck_mixin():
    import ast
    src = open(os.path.join(ROOT, "src", "backend", "backend.py"), encoding="utf-8").read()
    cls = next(n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.ClassDef) and n.name == "Backend")
    assert "BackendDecksMixin" in [getattr(b, "id", "") for b in cls.bases]


# ── Proxy ──────────────────────────────────────────────────────────────────

class _Inst(QObject):
    overlayElapsed = pyqtSignal(int)
    overlayTrackFinished = pyqtSignal()
    overlayDeckChanged = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.saved = None
        self.overlayDeckPath = "C:/v.mp3"

    def getNextIndex(self):
        return 4

    def getDeckInfo(self, i):
        return {"valid": True, "index": i}

    def getCuePoints(self, p):
        return {"intro_ms": 9000}

    def getWaveform(self, p, n):
        return [0.1] * n

    def saveCuePoints(self, p, a, b, c):
        self.saved = (p, a, b, c)
        return True


class _Proxy(QObject, BaseProxyMixin, MediaProxyMixin):
    def __init__(self, inst):
        super().__init__()
        self._mode = "local"
        self._active_inst = inst
        if inst is not None:
            self._connect_signals(inst)


def test_proxy_forwards_decks_cues_and_overlay_signals():
    inst = _Inst()
    proxy = _Proxy(inst)
    assert proxy.getNextIndex() == 4
    assert proxy.getDeckInfo(2) == {"valid": True, "index": 2}
    assert proxy.getCuePoints("a") == {"intro_ms": 9000}
    assert proxy.getWaveform("a", 3) == [0.1, 0.1, 0.1]
    assert proxy.saveCuePoints("a", 0, 9000, 200000) is True and inst.saved == ("a", 0, 9000, 200000)
    assert proxy.overlayDeckPath == "C:/v.mp3"

    got = []
    proxy.overlayElapsed.connect(got.append)
    proxy.overlayTrackFinished.connect(lambda: got.append("fim"))
    inst.overlayElapsed.emit(1500)
    inst.overlayTrackFinished.emit()
    assert got == [1500, "fim"]

    mo = proxy.metaObject()
    for sig in ("getDeckInfo(int)", "getNextIndex()", "getCuePoints(QString)", "getWaveform(QString,int)",
                "saveCuePoints(QString,int,int,int)", "playOverlayDeck()", "openOverlayDeckDialog()"):
        assert mo.indexOfMethod(sig) >= 0, sig
    assert mo.indexOfProperty("overlayDeckPath") >= 0


def test_proxy_without_backend_is_safe():
    proxy = _Proxy(None)
    assert proxy.getNextIndex() == -1
    assert proxy.getDeckInfo(0)["valid"] is False
    assert proxy.getCuePoints("a") == {} and proxy.getWaveform("a", 5) == []
    assert proxy.saveCuePoints("a", 0, 1, 2) is False and proxy.playOverlayDeck() is False


def test_main_screen_uses_the_decks():
    main = open(os.path.join(QML, "MainContent.qml"), encoding="utf-8").read()
    assert "DeckArea {" in main and "Header {" not in main
    assert "cueEditorDialog.openForTrack" in main
    toolbar = open(os.path.join(QML, "components", "OperatorToolbar.qml"), encoding="utf-8").read()
    for name in ("syncButton", "linkButton", "volumeControl"):   # nada do cabeçalho antigo se perde
        assert name in toolbar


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
    overlayElapsed = pyqtSignal(int)
    overlayDuration = pyqtSignal(int)
    overlayTrackFinished = pyqtSignal()
    overlayDeckChanged = pyqtSignal()
    def __init__(self):
        super().__init__(); self.calls = []
    @pyqtProperty(bool, notify=playerStateChanged)
    def isPlaying(self): return True
    @pyqtProperty(bool, notify=playerStateChanged)
    def isPaused(self): return False
    @pyqtProperty(int, notify=playPositionChanged)
    def playPosition(self): return 9000
    @pyqtProperty(int, notify=playPositionChanged)
    def duration(self): return 245000
    @pyqtProperty(int, notify=currentTrackChanged)
    def currentIndex(self): return 2
    @pyqtProperty(str, notify=currentTrackChanged)
    def currentTrack(self): return "O Sal da Terra"
    @pyqtProperty(str, notify=overlayDeckChanged)
    def overlayDeckPath(self): return "C:/vinhetas/chamada.mp3"
    @pyqtSlot(result=int)
    def getNextIndex(self): return 3
    @pyqtSlot(int, result="QVariant")
    def getDeckInfo(self, i):
        if i == 2:
            return {"valid": True, "index": 2, "title": "O Sal da Terra", "artist": "Beto Guedes", "typeLabel": "Música",
                    "path": "C:/m/sal.mp3", "durationMs": 245000, "introMs": 14000, "segueMs": 230000, "lufs": -14.0,
                    "rating": 4, "fixedTime": "", "canEditCues": True, "canPrelisten": True}
        return {"valid": True, "index": i, "title": "Padaria do Bairro", "artist": "Anunciante", "typeLabel": "Comercial",
                "path": "C:/c/padaria.mp3", "durationMs": 30000, "introMs": 0, "segueMs": 0, "lufs": None,
                "rating": 0, "fixedTime": "", "canEditCues": True, "canPrelisten": True}
    @pyqtSlot(result=list)
    def getLiveLevels(self): return [0.5, 0.25]
    @pyqtSlot(str)
    def requestDeckWaveform(self, p): self.calls.append(("wave", p))
    @pyqtSlot(int)
    def playIndex(self, i): self.calls.append(("playIndex", i))
    @pyqtSlot(str)
    def playPrelisten(self, p): self.calls.append(("playPrelisten", p))
    @pyqtSlot()
    def stopPrelisten(self): self.calls.append(("stopPrelisten",))
    @pyqtSlot()
    def pause(self): self.calls.append(("pause",))
    @pyqtSlot()
    def play(self): self.calls.append(("play",))
    @pyqtSlot(str, int)
    def setRating(self, p, n): self.calls.append(("setRating", p, n))

app = QApplication([])
engine = QQmlEngine()
fake = Fake()
engine.rootContext().setContextProperty("Backend", fake)
comp = QQmlComponent(engine, QUrl.fromLocalFile(os.path.join(root, "src", "qml", "components", "DeckArea.qml")))
obj = comp.create()
print("STATUS", comp.status() == QQmlComponent.Status.Ready, obj is not None)
if obj is None:
    print("ERR", comp.errorString().replace("\n", " | ")); sys.exit(0)
obj.setProperty("width", 1428); obj.setProperty("height", 196)
cues = []
obj.cueEditorRequested.connect(lambda p, t, d: cues.append((p, t, d)))

def call(name, *args):
    ret = Q_RETURN_ARG("QVariant")
    QMetaObject.invokeMethod(obj, name, Qt.ConnectionType.DirectConnection, ret, *[Q_ARG("QVariant", a) for a in args])

def value(name, *args):
    return QMetaObject.invokeMethod(obj, name, Qt.ConnectionType.DirectConnection, Q_RETURN_ARG("QVariant"),
                                    *[Q_ARG("QVariant", a) for a in args])

print("REMAIN", value("fmt", value("remaining"), True))
print("INTRO", value("fmt", value("introLeft"), False))
print("MIX", value("fmt", value("mixLeft"), False))
print("DASH", value("fmt", -1, False))
call("togglePause"); call("playNextNow"); call("togglePrelisten"); call("togglePrelisten"); call("rate", 5)
air = obj.property("airInfo"); nxt = obj.property("nextInfo")
air = air.toVariant() if hasattr(air, "toVariant") else air
nxt = nxt.toVariant() if hasattr(nxt, "toVariant") else nxt
call("editCues", air)
print("AIR", air["title"], "NEXT", nxt["title"])
print("CALLS", fake.calls)
print("CUES", cues)
print("FOUND", all(obj.findChild(QObject, n) is not None for n in ("deckAir", "deckNext", "vuMeter", "airRemaining", "nextWave", "carimboPopup")))
print("WARN", [m for m in msgs if "DeckArea" in m][:5])
'''


def test_deck_area_loads_and_drives_the_backend():
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    out = subprocess.run([sys.executable, "-c", _SCRIPT, ROOT], capture_output=True, text=True,
                         encoding="utf-8", errors="replace", env=env, timeout=120, cwd=ROOT)
    lines = {l.split(" ", 1)[0]: l.split(" ", 1)[1] for l in out.stdout.splitlines() if " " in l}
    assert lines.get("STATUS") == "True True", out.stdout[-3000:] + out.stderr[-3000:]
    assert lines["REMAIN"] == "-3:56"          # 245 s - 9 s
    assert lines["INTRO"] == "0:05"             # intro 14 s - 9 s
    assert lines["MIX"] == "3:41"               # mix 230 s - 9 s
    assert lines["DASH"] == "—"
    assert lines["AIR"] == "O Sal da Terra NEXT Padaria do Bairro"
    assert lines["CALLS"] == ("[('wave', 'C:/m/sal.mp3'), ('wave', 'C:/c/padaria.mp3'), ('pause',), "
                              "('playIndex', 3), ('playPrelisten', 'C:/c/padaria.mp3'), "
                              "('stopPrelisten',), ('setRating', 'C:/m/sal.mp3', 5)]")
    assert lines["CUES"] == "[('C:/m/sal.mp3', 'O Sal da Terra', 245000)]"
    assert lines["FOUND"] == "True"
    assert lines["WARN"] == "[]", lines["WARN"]


def test_random_folder_resolved_shows_real_song_and_cover(tmp_path):
    """Pasta aleatória no ar exibe a música real sorteada + capa embutida (ID3 APIC)."""
    from PyQt6.QtGui import QColor, QImage
    from mutagen.id3 import APIC, ID3, TIT2, TPE1

    from src.backend.controllers.playlist_manager import PlaylistManager
    from src.utils.media import extract_cover_to_file

    # Cria PNG real de 32x32 em memória
    img = QImage(32, 32, QImage.Format.Format_RGB32)
    img.fill(QColor("#E03131"))
    png_file = tmp_path / "cover_src.png"
    assert img.save(str(png_file), "PNG")
    png_bytes = png_file.read_bytes()

    # Cria um MP3 mínimo com tags ID3 (TIT2, TPE1 e APIC)
    folder = tmp_path / "Bandinhas"
    folder.mkdir()
    mp3 = folder / "Banda Champion - Paixao Bandida.mp3"
    mp3.write_bytes(b"\xff\xfb\x90\x00" + b"\x00" * 512)
    tags = ID3()
    tags.add(TIT2(encoding=3, text="Paixão Bandida"))
    tags.add(TPE1(encoding=3, text="Banda Champion"))
    tags.add(APIC(encoding=3, mime="image/png", type=3, desc="Cover", data=png_bytes))
    tags.save(str(mp3))

    # 1. Extração de capa para cache funciona
    cache_dir = tmp_path / "cache"
    cached = extract_cover_to_file(str(mp3), str(cache_dir), size=160)
    assert cached and os.path.isfile(cached)

    # 2. Pasta aleatória ainda não sorteada mantém comportamento padrão
    item = {"type": "random_folder", "path": str(folder), "title": "Bandinhas", "category": "musica"}
    before = build_deck_info(0, item)
    assert before["title"] == "Bandinhas"
    assert before["artist"] == "Escolhido na hora de tocar"
    assert before["coverUrl"] == ""

    # 3. Após sorteio (resolved_path preenchido), getDeckInfo retorna música real + thumbnail
    item["resolved_path"] = str(mp3)
    pm = PlaylistManager()
    pm._playlist = [item]
    pm._current_index = 0

    host = _Host([item], nxt=-1)
    host.playlist = pm
    info = host.getDeckInfo(0)
    assert info["valid"] is True
    assert info["title"] == "Paixão Bandida"
    assert info["artist"] == "Banda Champion"
    assert info["sourceFolder"] == "Bandinhas"
    assert info["path"] == str(mp3)
    assert info["canEditCues"] is True
    assert info["coverUrl"].startswith("file:///")

    # 4. Playlist formatada também mostra a música sorteada + capa real
    rows = pm.get_playlist_formatted(player=None, ai_service=None, indexer=None)
    assert len(rows) == 1
    assert rows[0]["title"] == "Paixão Bandida"
    assert "Banda Champion" in rows[0]["artist"]
    assert "Bandinhas" in rows[0]["artist"]
    assert rows[0]["coverPath"] and os.path.isfile(rows[0]["coverPath"])

    # 5. Arquivo sem capa retorna string vazia (nunca inventa thumbnail)
    plain = folder / "SemCapa.mp3"
    plain.write_bytes(b"\xff\xfb\x90\x00" + b"\x00" * 256)
    assert extract_cover_to_file(str(plain), str(cache_dir), size=160) == ""

    # 6. Thumbnail sidecar com mesmo nome (.png) também é reconhecida
    sidecar = folder / "SemCapa.png"
    sidecar.write_bytes(png_bytes)
    cached_sidecar = extract_cover_to_file(str(plain), str(cache_dir), size=160)
    assert cached_sidecar and os.path.isfile(cached_sidecar)

