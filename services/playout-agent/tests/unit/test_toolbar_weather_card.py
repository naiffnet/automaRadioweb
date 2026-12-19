"""Barra de operação, versão 7 aprovada pelo dono (15/12/2026).

Relógio | previsão do tempo clicável | botões. O ícone segue o céu de agora
(dia/noite), clicar no bloco insere a previsão depois do item no ar, e sem
dados não aparece número inventado.
"""

import os
import subprocess
import sys
from datetime import datetime

from src.modules.ai_voice.modules.weather.display import condition_from_text, condition_from_wmo, wind_short
from src.modules.ai_voice.modules.weather.models import WeatherData

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def test_condition_from_wmo():
    assert [condition_from_wmo(c) for c in (0, 1, 2, 3, 45, 53, 63, 81, 73, 95, 999, None)] == [
        "clear", "clear", "partly", "cloudy", "fog", "drizzle", "rain", "rain", "snow", "storm", "unknown", "unknown"]


def test_condition_from_text_for_wttr():
    assert condition_from_text("Chuva fraca") == "rain"
    assert condition_from_text("Parcialmente nublado") == "partly"
    assert condition_from_text("Nublado") == "cloudy"
    assert condition_from_text("Trovoada com chuva") == "storm"
    assert condition_from_text("Céu limpo") == "clear"
    assert condition_from_text("Neblina") == "fog"
    assert condition_from_text("") == "unknown"


def test_wind_short():
    assert wind_short("Nordeste") == "NE"
    assert wind_short("Oeste") == "O"
    assert wind_short("NNE") == "NNE"
    assert wind_short("variável") == ""
    assert wind_short(None) == ""


def _data(**kw):
    base = dict(city="Eldorado do Sul", country="BR", temp=22, temp_min=18, temp_max=29, feels_like=24,
                humidity=78, pressure=1012, wind_speed=12, wind_direction="Nordeste",
                description="Chuva fraca", icon="🌧️", weather_code=61, is_day=True)
    base.update(kw)
    return WeatherData(**base)


def test_forecast_exposes_what_the_toolbar_needs():
    from src.modules.ai_voice.modules.weather_forecast import WeatherForecast
    wf = WeatherForecast.__new__(WeatherForecast)
    wf._weather_cache = None
    wf._last_fetch = None
    assert wf.currentCondition == "unknown" and wf.lastUpdated == "" and wf.currentWindDirection == ""
    wf._weather_cache = _data(condition="rain", is_day=False)
    wf._last_fetch = datetime(2026, 12, 15, 8, 50)
    assert wf.currentCondition == "rain"
    assert wf.currentIsDay is False
    assert wf.currentWindSpeed == 12.0 and wf.currentWindDirection == "NE"
    assert wf.lastUpdated == "08:50"
    wf._weather_cache = _data(condition="", description="Parcialmente nublado")   # cache antigo, sem condição
    assert wf.currentCondition == "partly"


def test_both_fetchers_fill_the_condition():
    src = open(os.path.join(ROOT, "src", "modules", "ai_voice", "modules", "weather", "mixins", "fetch_mixin.py"),
               encoding="utf-8").read()
    assert "condition=condition_from_wmo(weather_code)" in src
    assert "condition=condition_from_text(desc)" in src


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

class Weather(QObject):
    weatherUpdated = pyqtSignal()
    def __init__(self):
        super().__init__(); self.has = False
    def _p(t):
        return lambda f: pyqtProperty(t, notify=Weather.weatherUpdated)(f)
    hasData = pyqtProperty(bool, lambda s: s.has, notify=weatherUpdated)
    currentTemp = pyqtProperty(float, lambda s: 21.6, notify=weatherUpdated)
    currentTempMax = pyqtProperty(float, lambda s: 29.0, notify=weatherUpdated)
    currentTempMin = pyqtProperty(float, lambda s: 18.0, notify=weatherUpdated)
    currentHumidity = pyqtProperty(int, lambda s: 92, notify=weatherUpdated)
    currentWindSpeed = pyqtProperty(float, lambda s: 35.0, notify=weatherUpdated)
    currentWindDirection = pyqtProperty(str, lambda s: "O", notify=weatherUpdated)
    currentDescription = pyqtProperty(str, lambda s: "Tempestade", notify=weatherUpdated)
    currentCondition = pyqtProperty(str, lambda s: "storm", notify=weatherUpdated)
    currentIsDay = pyqtProperty(bool, lambda s: True, notify=weatherUpdated)
    city = pyqtProperty(str, lambda s: "Eldorado do Sul", notify=weatherUpdated)
    lastUpdated = pyqtProperty(str, lambda s: "08:50", notify=weatherUpdated)

class Fake(QObject):
    changed = pyqtSignal()
    def __init__(self):
        super().__init__(); self.calls = []; self._wf = Weather()
    @pyqtProperty(QObject, constant=True)
    def weather_forecast(self): return self._wf
    @pyqtProperty(int, notify=changed)
    def currentIndex(self): return 4
    @pyqtProperty(int, notify=changed)
    def volume(self): return 80
    @pyqtSlot(str, str, int)
    def addAiTask(self, t, s, i): self.calls.append((t, s, i))

app = QApplication([])
engine = QQmlEngine()
fake = Fake()
engine.rootContext().setContextProperty("Backend", fake)
comp = QQmlComponent(engine, QUrl.fromLocalFile(os.path.join(root, "src", "qml", "components", "OperatorToolbar.qml")))
obj = comp.create()
print("STATUS", comp.status() == QQmlComponent.Status.Ready, obj is not None)
if obj is None:
    print("ERR", comp.errorString().replace("\n", " | ")); sys.exit(0)
obj.setProperty("width", 1900); obj.setProperty("height", 78)

def value(name, *args):
    v = QMetaObject.invokeMethod(obj, name, Qt.ConnectionType.DirectConnection, Q_RETURN_ARG("QVariant"),
                                    *[Q_ARG("QVariant", a) for a in args])
    return v.toVariant() if hasattr(v, "toVariant") else v

temp = obj.findChild(QObject, "weatherTemp")
icon = obj.findChild(QObject, "skyIcon")
print("NODATA", temp.property("text"), icon.property("visible"), value("weatherDetails"))
fake._wf.has = True; fake._wf.weatherUpdated.emit()
print("DATA", temp.property("text"), icon.property("visible"), icon.property("name"))
print("DETAILS", value("weatherDetails"))
print("ICONS", [value("skyIcon", c, d) for c, d in (("clear", True), ("clear", False), ("partly", False), ("rain", True), ("unknown", True), ("", True))])
QMetaObject.invokeMethod(obj, "insertWeather", Qt.ConnectionType.DirectConnection)
print("AI", fake.calls, obj.property("weatherJustInserted"))
slider = obj.findChild(QObject, "volumeSlider")
print("VOL", slider is not None and slider.property("value"))
print("FOUND", all(obj.findChild(QObject, n) is not None for n in ("clockCard", "toolbarClock", "weatherButton", "modeSelector", "syncButton", "volumeControl")))
print("WARN", [m for m in msgs if "OperatorToolbar" in m][:5])
'''


def test_toolbar_weather_card_on_screen():
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    out = subprocess.run([sys.executable, "-c", _SCRIPT, ROOT], capture_output=True, text=True,
                         encoding="utf-8", errors="replace", env=env, timeout=120, cwd=ROOT)
    lines = {l.split(" ", 1)[0]: l.split(" ", 1)[1] for l in out.stdout.splitlines() if " " in l}
    assert lines.get("STATUS") == "True True", out.stdout[-3000:] + out.stderr[-3000:]
    assert lines["NODATA"] == "— False ['', '', '']"          # sem dado, sem número inventado
    assert lines["DATA"] == "22° True storm"
    assert lines["DETAILS"] == "['máx 29° · mín 18°', 'umidade 92% · vento 35 km/h O', 'Eldorado do Sul · 08:50']"
    assert lines["ICONS"] == "['sun', 'moon', 'moon-cloud', 'rain', 'cloudy', 'cloudy']"
    assert lines["AI"] == "[('weather', 'manual', 5)] True"
    assert lines["VOL"] == "80.0"                               # volume continua num slider
    assert lines["FOUND"] == "True"
    assert lines["WARN"] == "[]", lines["WARN"]
