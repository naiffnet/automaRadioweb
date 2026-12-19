"""Layout Pro 2, fase UI-3: playlist em colunas, barra "Inserir" e menu de botão direito.

Cobre também o que a tela nova precisou no Backend: inserir arquivo numa
posição com tipo (comercial, vinheta...) e "Falar texto", que só entra na
lista se a voz for gerada de verdade.
"""

import os
import subprocess
import sys
import threading

from PyQt6.QtCore import QObject, pyqtSignal

from src.backend.mixins.playlist_insert import (BackendPlaylistInsertMixin, MAX_SPOKEN_TEXT,
                                                clamp_insert_index, spoken_title)
from src.backend.models.playlist_model import PlaylistModel
from src.qml.proxy.base_proxy import BaseProxyMixin
from src.qml.proxy.media_proxy import MediaProxyMixin

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
QML = os.path.join(ROOT, "src", "qml")


# ── Regras de inserção ─────────────────────────────────────────────────────

def test_insert_position_is_clamped_to_the_list():
    assert clamp_insert_index(2, 5) == 2
    assert clamp_insert_index(5, 5) == 5          # fim da lista
    assert clamp_insert_index(9, 5) == 5
    assert clamp_insert_index(-1, 5) == 5
    assert clamp_insert_index("x", 3) == 3


def test_spoken_title_is_short_and_single_line():
    assert spoken_title("Reunião  hoje\nàs 19 h") == "Texto falado: Reunião hoje às 19 h"
    long = spoken_title("a" * 100)
    assert long.endswith("…") and len(long) == len("Texto falado: ") + 41


class _Playlist:
    def __init__(self, n=3):
        self.items = [{}] * n
        self.added = []

    def add(self, path, item_type="file", title=None, index=None, category="musica"):
        self.added.append((path, title, index, category))


class _Voice:
    def __init__(self, result):
        self.result = result
        self.texts = []

    def synthesizeSync(self, text, *args):
        self.texts.append(text)
        return self.result


class _Host(QObject, BackendPlaylistInsertMixin):
    def __init__(self, voice_result=""):
        super().__init__()
        self.playlist = _Playlist()
        self.voice_engine = _Voice(voice_result)
        self.pending = []
        self.finished = []
        self.spokenTextFinished.connect(lambda ok, msg: self.finished.append((ok, msg)))

    def run_on_gui_thread(self, fn):
        self.pending.append(fn)

    def drain(self):
        for t in [t for t in threading.enumerate() if t.name == "insert-spoken-text"]:
            t.join(5)
        while self.pending:
            self.pending.pop(0)()


def test_insert_file_only_accepts_existing_audio(tmp_path):
    host = _Host()
    spot = tmp_path / "padaria.mp3"
    spot.write_bytes(b"ID3")
    note = tmp_path / "nota.txt"
    note.write_text("x")
    assert host.insertFileAt(str(note), "comercial", 1) is False
    assert host.insertFileAt(str(tmp_path / "sumiu.mp3"), "comercial", 1) is False
    assert host.insertFileAt(str(spot), "comercial", 1) is True
    assert host.insertFileAt(str(spot), "inventado", 99) is True      # tipo e posição inválidos
    assert host.playlist.added == [(str(spot), None, 1, "comercial"), (str(spot), None, 3, "musica")]


def test_drop_item_folder_becomes_random_and_audio_becomes_music(tmp_path):
    folder = tmp_path / "Bandinhas"
    folder.mkdir()
    song = folder / "hit.mp3"
    song.write_bytes(b"ID3")

    class _DropPlaylist:
        def __init__(self):
            self.items = [{}, {}]
            self.calls = []
        def add(self, path, item_type="file", title=None, index=None, category="musica"):
            self.calls.append((path, item_type, index, category))

    host = _Host()
    host.playlist = _DropPlaylist()

    assert host.dropItemToPlaylist(str(folder), True, 1) is True
    assert host.dropItemToPlaylist(str(song), False, 2) is True
    assert host.dropItemToPlaylist("file:///" + str(song).replace("\\", "/"), False, -1) is True
    assert host.dropItemToPlaylist(str(tmp_path / "nao_existe.mp3"), False, 0) is False

    assert host.playlist.calls[0][1] == "random_folder"
    assert host.playlist.calls[0][2] == 1
    assert host.playlist.calls[0][3] == "musica"
    assert host.playlist.calls[1][1] == "file"
    assert host.playlist.calls[1][2] == 2
    assert host.playlist.calls[1][3] == "musica"
    assert host.playlist.calls[2][1] == "file"
    assert host.playlist.calls[2][2] is None


def test_spoken_text_enters_only_after_real_voice(tmp_path):
    audio = tmp_path / "voz.mp3"
    audio.write_bytes(b"ID3")
    host = _Host(str(audio))
    assert host.insertSpokenText("  Reunião hoje às 19 h  ", 2) is True
    host.drain()
    assert host.voice_engine.texts == ["Reunião hoje às 19 h"]
    assert host.playlist.added == [(str(audio), "Texto falado: Reunião hoje às 19 h", 2, "locucao")]
    assert host.finished[-1][0] is True


def test_spoken_text_failure_inserts_nothing():
    host = _Host("")                       # síntese falhou
    assert host.insertSpokenText("Recado", 0) is True
    host.drain()
    assert host.playlist.added == []
    assert host.finished == [(False, "Não foi possível gerar a voz. Nada foi inserido.")]

    host = _Host("C:/nao/existe.mp3")      # caminho devolvido, mas sem arquivo
    host.insertSpokenText("Recado", 0)
    host.drain()
    assert host.playlist.added == [] and host.finished[-1][0] is False


def test_spoken_text_rejects_empty_and_too_long():
    host = _Host("x")
    assert host.insertSpokenText("   ", 0) is False
    assert host.insertSpokenText("a" * (MAX_SPOKEN_TEXT + 1), 0) is False
    host.drain()
    assert host.voice_engine.texts == [] and host.playlist.added == []
    assert [ok for ok, _ in host.finished] == [False, False]


def test_backend_class_has_the_insert_mixin():
    import ast
    src = open(os.path.join(ROOT, "src", "backend", "backend.py"), encoding="utf-8").read()
    cls = next(n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.ClassDef) and n.name == "Backend")
    assert "BackendPlaylistInsertMixin" in [getattr(b, "id", "") for b in cls.bases]


def test_model_exposes_the_ai_script():
    model = PlaylistModel()
    model.set_items([{"title": "Previsão", "previewText": "Sol o dia todo."}])
    roles = {v: k for k, v in model.roleNames().items()}
    assert model.data(model.index(0), roles[b"previewText"]) == "Sol o dia todo."


# ── Proxy ──────────────────────────────────────────────────────────────────

class _Inst(QObject):
    spokenTextFinished = pyqtSignal(bool, str)

    def __init__(self):
        super().__init__()
        self.calls = []

    def insertFileAt(self, p, c, i):
        self.calls.append(("file", p, c, i))
        return True

    def openInsertFileDialog(self, c, i):
        self.calls.append(("dialog", c, i))

    def insertSpokenText(self, t, i):
        self.calls.append(("spoken", t, i))
        return True


class _Proxy(QObject, BaseProxyMixin, MediaProxyMixin):
    def __init__(self, inst):
        super().__init__()
        self._mode = "local"
        self._active_inst = inst
        if inst is not None:
            self._connect_signals(inst)


def test_proxy_forwards_inserts_and_bridges_the_result():
    inst = _Inst()
    proxy = _Proxy(inst)
    assert proxy.insertFileAt("a.mp3", "comercial", 2) is True
    proxy.openInsertFileDialog("vinheta", 3)
    assert proxy.insertSpokenText("oi", 1) is True
    assert inst.calls == [("file", "a.mp3", "comercial", 2), ("dialog", "vinheta", 3), ("spoken", "oi", 1)]
    got = []
    proxy.spokenTextFinished.connect(lambda ok, m: got.append((ok, m)))
    inst.spokenTextFinished.emit(False, "falhou")
    assert got == [(False, "falhou")]
    mo = proxy.metaObject()
    for sig in ("insertFileAt(QString,QString,int)", "openInsertFileDialog(QString,int)",
                "insertSpokenText(QString,int)"):
        assert mo.indexOfMethod(sig) >= 0, sig


def test_proxy_without_backend_is_safe():
    proxy = _Proxy(None)
    assert proxy.insertFileAt("a", "musica", 0) is False
    assert proxy.insertSpokenText("a", 0) is False
    proxy.openInsertFileDialog("musica", 0)


def test_main_screen_wires_the_playlist_cue_editor():
    main = open(os.path.join(QML, "MainContent.qml"), encoding="utf-8").read()
    block = main[main.index("PlaylistView {"):]
    end = block.index("CartridgeBar {") if "CartridgeBar {" in block else len(block)
    block = block[:end]
    assert "onCueEditorRequested" in block and "cueEditorDialog.openForTrack" in block


# ── Tela carregada com Backend falso ───────────────────────────────────────

_SCRIPT = r'''
import os, sys
os.environ["QT_QPA_PLATFORM"] = "offscreen"
root = sys.argv[1]
sys.path.insert(0, root)
from PyQt6.QtCore import (QObject, QMetaObject, Qt, Q_ARG, Q_RETURN_ARG, QUrl, pyqtProperty, pyqtSignal,
                          pyqtSlot, qInstallMessageHandler)
from PyQt6.QtQml import QQmlComponent, QQmlEngine
from PyQt6.QtWidgets import QApplication
from src.backend.models.playlist_model import PlaylistModel
msgs = []
qInstallMessageHandler(lambda t, c, m: msgs.append(m))

class Fake(QObject):
    currentTrackChanged = pyqtSignal()
    playlistChanged = pyqtSignal()
    spokenTextFinished = pyqtSignal(bool, str)
    def __init__(self):
        super().__init__(); self.calls = []
    @pyqtProperty(bool, constant=True)
    def controlsLocked(self): return False
    @pyqtSlot(result=int)
    def getNextIndex(self): return 2
    @pyqtSlot(int, int)
    def moveInPlaylist(self, a, b): self.calls.append(("move", a, b))
    @pyqtSlot(str, str, int)
    def addAiTask(self, t, o, p): self.calls.append(("ai", t, o, p))
    @pyqtSlot(str, int)
    def openInsertFileDialog(self, c, p): self.calls.append(("file", c, p))
    @pyqtSlot(str, int, result=bool)
    def insertSpokenText(self, t, p): self.calls.append(("spoken", t, p)); return True

app = QApplication([])
engine = QQmlEngine()
fake = Fake()
engine.rootContext().setContextProperty("Backend", fake)
model = PlaylistModel()
model.set_items([
    {"title": "Tocou antes", "artist": "A", "duration": "3:10", "type": "file", "category": "musica"},
    {"title": "O Sal da Terra", "artist": "Beto Guedes", "duration": "4:05", "type": "file", "category": "musica"},
    {"title": "Padaria", "duration": "0:30", "type": "file", "category": "comercial", "fixedTime": "14:00:00", "timingMode": "hard"},
    {"title": "Previsão", "type": "ai_task", "isAiTask": True, "previewText": "Sol."},
], 1)
comp = QQmlComponent(engine, QUrl.fromLocalFile(os.path.join(root, "src", "qml", "components", "PlaylistView.qml")))
obj = comp.create()
print("STATUS", comp.status() == QQmlComponent.Status.Ready, obj is not None)
if obj is None:
    print("ERR", comp.errorString().replace("\n", " | ")); sys.exit(0)
obj.setProperty("width", 1000); obj.setProperty("height", 500)
obj.setProperty("model", model)
obj.setProperty("currentIndex", 1)
obj.setProperty("isPlaying", True)

def value(name, *args):
    return QMetaObject.invokeMethod(obj, name, Qt.ConnectionType.DirectConnection, Q_RETURN_ARG("QVariant"),
                                    *[Q_ARG("QVariant", a) for a in args])

print("STATES", [value("rowState", i, f) for i, f in ((0, False), (1, False), (2, True), (3, False), (3, True))])
print("TYPES", [value("typeLabel", c, a) for c, a in (("comercial", False), ("vinhetas", False), ("musica", True), ("jingle", False))])
print("MS", int(value("durationToMs", "3:41")), int(value("durationToMs", "")))
print("ESC", value("htmlEscape", "<b>&"))
value("playAfterCurrent", 3); value("playAfterCurrent", 0); value("playAfterCurrent", 2)
value("insertAi", "news", obj.property("insertPos")); value("insertFile", "comercial", 4)
print("CALLS", fake.calls)
print("FOUND", all(obj.findChild(QObject, n) is not None for n in ("insertBar", "spokenPopup", "playlistContextMenu")))
print("WARN", [m for m in msgs if "PlaylistView" in m][:5])
'''


def test_playlist_view_loads_and_drives_the_backend():
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    out = subprocess.run([sys.executable, "-c", _SCRIPT, ROOT], capture_output=True, text=True,
                         encoding="utf-8", errors="replace", env=env, timeout=120, cwd=ROOT)
    lines = {l.split(" ", 1)[0]: l.split(" ", 1)[1] for l in out.stdout.splitlines() if " " in l}
    assert lines.get("STATUS") == "True True", out.stdout[-3000:] + out.stderr[-3000:]
    assert lines["STATES"] == "['done', 'air', 'next', '', 'fixed']"
    assert lines["TYPES"] == "['Comercial', 'Vinheta', 'Locução IA', 'Jingle']"
    assert lines["MS"] == "221000 0"
    assert lines["ESC"] == "&lt;b&gt;&amp;"
    # 3 vai para logo depois do no ar (2); 0 vai para o lugar do no ar (1); 2 já está lá.
    assert lines["CALLS"] == ("[('move', 3, 2), ('move', 0, 1), ('ai', 'news', 'manual', 2), "
                              "('file', 'comercial', 4)]")
    assert lines["FOUND"] == "True"
    assert lines["WARN"] == "[]", lines["WARN"]
