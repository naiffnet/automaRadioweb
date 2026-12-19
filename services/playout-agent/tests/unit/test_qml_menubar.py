"""Regression: the Arquivo / Perfil / Configurações / Ajuda menu bar must be drawn.

With ``src/qml`` added as a QML import path, Qt Quick Controls' MenuBar lost its
content item and collapsed to height 0 in the real app.
"""

import os
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

_SCRIPT = r'''
import os, sys
os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PyQt6.QtCore import QObject, QTimer, QUrl, qInstallMessageHandler
from PyQt6.QtQml import QQmlApplicationEngine
from PyQt6.QtWidgets import QApplication, QStyleFactory
qInstallMessageHandler(lambda *a: None)
root = sys.argv[1]
sys.path.insert(0, root)
from src.utils.qml_paths import configure_qml_engine
app = QApplication([]); app.setStyle(QStyleFactory.create("Fusion"))
engine = QQmlApplicationEngine()
engine.rootContext().setContextProperty("Backend", None)
engine.load(QUrl.fromLocalFile(configure_qml_engine(engine, root)))
def check():
    bars = [o for o in engine.rootObjects()[0].findChildren(QObject)
            if o.metaObject().className().startswith("PlayoutMenuBar")]
    print("RESULT", len(bars), bars[0].property("height") if bars else -1, bars[0].property("count") if bars else -1)
    app.quit()
QTimer.singleShot(2000, check)
app.exec()
'''


def test_menu_bar_is_drawn_with_the_app_engine_setup():
    out = subprocess.run([sys.executable, "-c", _SCRIPT, ROOT], capture_output=True, text=True,
                         timeout=120, cwd=ROOT)
    line = [l for l in out.stdout.splitlines() if l.startswith("RESULT")]
    assert line, out.stdout[-2000:] + out.stderr[-2000:]
    _, found, height, count = line[0].split()
    assert int(found) == 1
    assert float(height) >= 24, "menu bar collapsed (Arquivo/Configurações hidden)"
    assert int(count) >= 4


def test_src_qml_is_not_an_import_path():
    class _Engine:
        def __init__(self):
            self.paths = []

        def addImportPath(self, p):
            self.paths.append(p)

    from src.utils.qml_paths import configure_qml_engine
    eng = _Engine()
    main = configure_qml_engine(eng, ROOT)
    assert os.path.isfile(main)
    assert all(os.path.normpath(p) != os.path.join(ROOT, "src", "qml") for p in eng.paths)
