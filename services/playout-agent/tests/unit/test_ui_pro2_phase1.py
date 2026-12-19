"""Layout Pro 2, fase 1: barra de operação, modo no proxy e atalhos.

Cobre os três erros achados na auditoria da interface:
- o QML lia ``Backend.playoutMode`` pelo proxy, que não repassava a propriedade;
- F11 estava em dois atalhos (tela cheia e cartucho 11) e nenhum disparava;
- o menu da playlist chamava ``addAiTask`` com 2 argumentos e o proxy exige 3;
e o clique no relógio que inseria a previsão sem avisar.
"""

import os
import re
import subprocess
import sys

from PyQt6.QtCore import QObject, pyqtProperty, pyqtSignal, pyqtSlot

from src.qml.proxy.base_proxy import BaseProxyMixin
from src.qml.proxy.media_proxy import MediaProxyMixin

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
QML = os.path.join(ROOT, "src", "qml")


def _read(*parts):
    with open(os.path.join(QML, *parts), encoding="utf-8") as f:
        return f.read()


class _Inst(QObject):
    playoutModeChanged = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self._m = "AUTO"
        self.fixed = {3}

    @property
    def playoutMode(self):
        return self._m

    def setPlayoutMode(self, m):
        if m not in ("AUTO", "ASSIST", "MANUAL"):
            return False
        self._m = m
        self.playoutModeChanged.emit(m)
        return True

    def isItemFixedTime(self, i):
        return i in self.fixed


class _Proxy(QObject, BaseProxyMixin, MediaProxyMixin):
    def __init__(self, inst):
        super().__init__()
        self._mode = "local"
        self._active_inst = inst
        self._connect_signals(inst)


def test_proxy_exposes_playout_mode_and_bridges_the_signal():
    inst = _Inst()
    proxy = _Proxy(inst)
    seen = []
    proxy.playoutModeChanged.connect(seen.append)

    assert proxy.playoutMode == "AUTO"
    assert proxy.setPlayoutMode("MANUAL") is True
    assert proxy.playoutMode == "MANUAL"
    assert seen == ["MANUAL"]
    assert proxy.setPlayoutMode("TURBO") is False
    assert proxy.isItemFixedTime(3) is True
    assert proxy.isItemFixedTime(4) is False
    # Qt enxerga a propriedade (é isso que o QML usa)
    mo = proxy.metaObject()
    assert mo.indexOfProperty("playoutMode") >= 0
    assert mo.indexOfMethod("setPlayoutMode(QString)") >= 0


def test_proxy_without_backend_keeps_safe_defaults():
    proxy = _Proxy(None)
    assert proxy.playoutMode == "AUTO"
    assert proxy.setPlayoutMode("ASSIST") is False
    assert proxy.isItemFixedTime(0) is False


def test_no_keyboard_shortcut_is_bound_twice():
    main = _read("Main.qml")
    fixed = re.findall(r'sequence:\s*"([^"]+)"', main)
    assert "F11" not in fixed, "F11 é do cartucho 11"
    assert len(fixed) == len(set(fixed))
    assert "Alt+Return" in fixed
    assert re.search(r'sequence:\s*"F"\s*\+\s*\(model\.index \+ 1\)', main), "F1–F12 da cartucheira"


def test_every_add_ai_task_call_passes_type_origin_position():
    calls = []
    for dirpath, _, files in os.walk(QML):
        for name in files:
            if name.endswith(".qml"):
                with open(os.path.join(dirpath, name), encoding="utf-8") as f:
                    calls += [(name, m) for m in re.findall(r"addAiTask\(([^)]*)\)", f.read())]
    assert calls
    for name, args in calls:
        parts = [a.strip() for a in args.split(",")]
        assert len(parts) == 3 and (parts[0].startswith('"') or parts[1].startswith('"')), f"{name}: addAiTask({args})"


def test_clock_no_longer_inserts_weather_by_itself():
    header = _read("components", "Header.qml")
    assert "addAiTask" not in header
    toolbar = _read("components", "OperatorToolbar.qml")
    assert "Inserir previsão" in toolbar
    assert "OperatorToolbar" in _read("MainContent.qml")
    assert "playoutMode" not in _read("components", "StatusBar.qml")


def test_state_colors_do_not_depend_on_the_theme():
    theme = _read("Theme.qml")
    for token, value in (("onAir", "#C8262D"), ("nextUp", "#1F4E8C"), ("warn", "#F5B85C")):
        assert re.search(rf'property color {token}:\s*"{value}"', theme), token


_SCRIPT = r'''
import os, sys
os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PyQt6.QtCore import QObject, QTimer, QUrl, QMetaObject, Qt, pyqtProperty, pyqtSignal, pyqtSlot, qInstallMessageHandler
from PyQt6.QtQml import QQmlComponent, QQmlEngine
from PyQt6.QtWidgets import QApplication
msgs = []
qInstallMessageHandler(lambda t, c, m: msgs.append(m))
root = sys.argv[1]

class Fake(QObject):
    changed = pyqtSignal()
    def __init__(self):
        super().__init__(); self._mode = "AUTO"; self.calls = []; self.settings_calls = []
    @pyqtProperty(str, notify=changed)
    def playoutMode(self): return self._mode
    @pyqtProperty(int, notify=changed)
    def currentIndex(self): return 4
    @pyqtProperty(bool, notify=changed)
    def vinhetasEnabled(self): return True
    @pyqtSlot(str, result=bool)
    def setPlayoutMode(self, m): self._mode = m; self.changed.emit(); return True
    @pyqtSlot(str, str, int)
    def addAiTask(self, t, s, i): self.calls.append((t, s, i))
    @pyqtSlot("QVariant")
    def updateSettings(self, d): self.settings_calls.append(dict(d.toVariant() if hasattr(d, "toVariant") else d))

app = QApplication([])
engine = QQmlEngine()
fake = Fake()
engine.rootContext().setContextProperty("Backend", fake)
comp = QQmlComponent(engine, QUrl.fromLocalFile(os.path.join(root, "src", "qml", "components", "OperatorToolbar.qml")))
obj = comp.create()
print("STATUS", comp.status() == QQmlComponent.Status.Ready, obj is not None)
if obj is None:
    print("ERR", comp.errorString()); sys.exit(0)
obj.setProperty("width", 1440)
QMetaObject.invokeMethod(obj, "chooseMode", Qt.ConnectionType.DirectConnection, __import__("PyQt6.QtCore", fromlist=["Q_ARG"]).Q_ARG("QVariant", "MANUAL"))
QMetaObject.invokeMethod(obj, "insertWeather", Qt.ConnectionType.DirectConnection)
QMetaObject.invokeMethod(obj, "toggleSetting", Qt.ConnectionType.DirectConnection,
    __import__("PyQt6.QtCore", fromlist=["Q_ARG"]).Q_ARG("QVariant", "vinhetasEnabled"),
    __import__("PyQt6.QtCore", fromlist=["Q_ARG"]).Q_ARG("QVariant", True))
print("MODE", fake._mode, obj.property("mode"))
print("AI", fake.calls)
print("SET", fake.settings_calls)
print("FOUND", obj.findChild(QObject, "modeSelector") is not None, obj.findChild(QObject, "weatherButton") is not None,
      obj.findChild(QObject, "toolbarClock") is not None)
print("WARN", [m for m in msgs if "OperatorToolbar" in m][:5])
'''


def test_toolbar_loads_and_drives_the_backend():
    out = subprocess.run([sys.executable, "-c", _SCRIPT, ROOT], capture_output=True, text=True,
                         timeout=120, cwd=ROOT)
    lines = {l.split(" ", 1)[0]: l.split(" ", 1)[1] for l in out.stdout.splitlines() if " " in l}
    assert lines.get("STATUS") == "True True", out.stdout[-2000:] + out.stderr[-2000:]
    assert lines["MODE"] == "MANUAL MANUAL"
    assert lines["AI"] == "[('weather', 'manual', 5)]"
    assert lines["SET"] == "[{'vinhetasEnabled': False}]"
    assert lines["FOUND"] == "True True True"
    assert lines["WARN"] == "[]", lines["WARN"]
