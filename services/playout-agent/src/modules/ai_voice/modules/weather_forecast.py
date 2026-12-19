"""
WEATHER FORECAST - Módulo de Clima Modular (v5.0)
"""

import asyncio
from datetime import datetime
from typing import Optional

from PyQt6.QtCore import QObject, QTimer, pyqtProperty, pyqtSignal, pyqtSlot

from .weather.constants import BRAZILIAN_CITIES
from .weather.mixins.fetch_mixin import WeatherFetchMixin
from .weather.mixins.narrator_mixin import WeatherNarratorMixin
from .weather.models import WeatherConfig, WeatherData


class WeatherForecast(QObject, WeatherFetchMixin, WeatherNarratorMixin):
    """
    Busca e processa previsão do tempo para locução.
    Agrega lógica de busca e narração via Mixins.
    """

    # Signals
    weatherReady = pyqtSignal(dict)      # Dados do tempo
    weatherUpdated = pyqtSignal()        # Atualização automática
    scriptReady = pyqtSignal(str)        # Script de locução
    errorOccurred = pyqtSignal(str)      # Erro

    def __init__(self, settings_svc=None, parent: Optional[QObject] = None):
        super().__init__(parent)
        self.settings = settings_svc
        self._config = WeatherConfig()
        self._weather_cache: Optional[WeatherData] = None
        self._last_fetch: Optional[datetime] = None

        # Timer para atualização automática
        self._update_timer = QTimer(self)
        self._update_timer.timeout.connect(self._on_auto_update)

        if self.settings:
            self._config.enabled = self.settings.get("weatherEnabled", True)
            self._config.city = self.settings.get("weatherCity", "São Paulo")
            self._config.voice_id = self.settings.get("weatherVoice", "locutor1")

            # Sync coordinates if city matches cache
            city_lower = self._config.city.lower()
            if city_lower in BRAZILIAN_CITIES:
                self._config.latitude, self._config.longitude = BRAZILIAN_CITIES[city_lower]

        print(f"[WeatherForecast] Inicializado para: {self._config.city}")

    # PROPERTIES QML
    @pyqtProperty(bool, notify=weatherUpdated)
    def enabled(self) -> bool: return self._config.enabled

    @enabled.setter
    def enabled(self, value: bool) -> None:
        self._config.enabled = value
        if value: self.startAutoUpdate()
        else: self.stopAutoUpdate()

    @pyqtProperty(str)
    def voiceId(self) -> str: return self._config.voice_id

    @voiceId.setter
    def voiceId(self, value: str) -> None: self._config.voice_id = value

    @pyqtProperty(str, notify=weatherUpdated)
    def city(self) -> str: return self._config.city

    @city.setter
    def city(self, value: str) -> None:
        self._config.city = value
        city_lower = value.lower()
        if city_lower in BRAZILIAN_CITIES:
            self._config.latitude, self._config.longitude = BRAZILIAN_CITIES[city_lower]

    @pyqtProperty(str)
    def apiKey(self) -> str: return self._config.openweathermap_key

    @apiKey.setter
    def apiKey(self, value: str) -> None: self._config.openweathermap_key = value

    @pyqtProperty(float, notify=weatherUpdated)
    def currentTemp(self) -> float: return self._weather_cache.temp if self._weather_cache else 0.0

    @pyqtProperty(float, notify=weatherUpdated)
    def currentTempMax(self) -> float: return self._weather_cache.temp_max if self._weather_cache else 0.0

    @pyqtProperty(float, notify=weatherUpdated)
    def currentTempMin(self) -> float: return self._weather_cache.temp_min if self._weather_cache else 0.0

    @pyqtProperty(str, notify=weatherUpdated)
    def currentIcon(self) -> str: return self._weather_cache.icon if self._weather_cache else "☀️"

    @pyqtProperty(str, notify=weatherUpdated)
    def currentDescription(self) -> str: return self._weather_cache.description if self._weather_cache else ""

    @pyqtProperty(int, notify=weatherUpdated)
    def currentHumidity(self) -> int: return self._weather_cache.humidity if self._weather_cache else 0

    @pyqtProperty(float, notify=weatherUpdated)
    def currentFeelsLike(self) -> float: return self._weather_cache.feels_like if self._weather_cache else 0.0

    @pyqtProperty(float, notify=weatherUpdated)
    def currentPressure(self) -> float: return self._weather_cache.pressure if self._weather_cache else 0.0

    @pyqtProperty(float, notify=weatherUpdated)
    def currentUVIndex(self) -> float: return self._weather_cache.uv_index if self._weather_cache else 0.0

    @pyqtProperty(str, notify=weatherUpdated)
    def currentSunrise(self) -> str: 
        if not self._weather_cache or not self._weather_cache.sunrise: return "--:--"
        return self._weather_cache.sunrise.split("T")[-1][:5]

    @pyqtProperty(str, notify=weatherUpdated)
    def currentSunset(self) -> str: 
        if not self._weather_cache or not self._weather_cache.sunset: return "--:--"
        return self._weather_cache.sunset.split("T")[-1][:5]

    @pyqtProperty(float, notify=weatherUpdated)
    def currentPrecipitation(self) -> float: return self._weather_cache.precipitation if self._weather_cache else 0.0

    @pyqtProperty(bool, notify=weatherUpdated)
    def hasData(self) -> bool: return self._weather_cache is not None

    # ── Barra de operação: ícone do céu, vento e hora da busca ──
    @pyqtProperty(str, notify=weatherUpdated)
    def currentCondition(self) -> str:
        from .weather.display import condition_from_text
        d = self._weather_cache
        if not d:
            return "unknown"
        return d.condition or condition_from_text(d.description)

    @pyqtProperty(bool, notify=weatherUpdated)
    def currentIsDay(self) -> bool: return bool(self._weather_cache.is_day) if self._weather_cache else True

    @pyqtProperty(float, notify=weatherUpdated)
    def currentWindSpeed(self) -> float: return float(self._weather_cache.wind_speed) if self._weather_cache else 0.0

    @pyqtProperty(str, notify=weatherUpdated)
    def currentWindDirection(self) -> str:
        from .weather.display import wind_short
        return wind_short(self._weather_cache.wind_direction) if self._weather_cache else ""

    @pyqtProperty(str, notify=weatherUpdated)
    def lastUpdated(self) -> str:
        last = getattr(self, "_last_fetch", None)
        return last.strftime("%H:%M") if (self._weather_cache and last) else ""

    # LÓGICA DE ATUALIZAÇÃO
    def _get_update_interval(self) -> int:
        hora = datetime.now().hour
        if 6 <= hora < 22: return self._config.update_interval_peak * 60 * 1000
        return self._config.update_interval_night * 60 * 1000

    @pyqtSlot()
    def startAutoUpdate(self) -> None:
        if not self._update_timer.isActive():
            interval = self._get_update_interval()
            self._update_timer.start(interval)
            self.fetchWeather()

    @pyqtSlot()
    def stopAutoUpdate(self) -> None:
        if self._update_timer.isActive(): self._update_timer.stop()

    def _on_auto_update(self) -> None:
        new_interval = self._get_update_interval()
        if self._update_timer.interval() != new_interval:
            self._update_timer.setInterval(new_interval)
        self.fetchWeather()
    @pyqtSlot()
    def fetchWeather(self) -> None:
        """EntryPoint para busca assíncrona com fallback wttr.in."""
        async def _fetch():
            try:
                lat, lon = self._config.latitude, self._config.longitude
                if not lat or not lon:
                    lat, lon = await self._geocode_city(self._config.city)
                    self._config.latitude, self._config.longitude = lat, lon

                data = await self._fetch_open_meteo(lat, lon)
                if not data:
                    print("[WeatherForecast] Open-Meteo falhou. Tentando fallback wttr.in...")
                    data = await self._fetch_wttr_in(self._config.city)

                if data:
                    self._weather_cache = data
                    self._last_fetch = datetime.now()
                    self.weatherReady.emit(self.getConfig()) # Simplificado para QML
                    self.weatherUpdated.emit()
                else:
                    self.errorOccurred.emit("Não foi possível obter a previsão")
            except Exception as e:
                self.errorOccurred.emit(f"Erro: {str(e)}")

        try: loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        loop.run_until_complete(_fetch())

    @pyqtSlot(str, result=str)
    def getWeatherScript(self, city: str = "") -> str:
        if city: self.setCity(city)
        elif not self._weather_cache: self.fetchWeather()
        return self.generateScript()

    @pyqtSlot(str)
    def setCity(self, city: str) -> None:
        self._config.city = city
        city_lower = city.lower()
        if city_lower in BRAZILIAN_CITIES:
            self._config.latitude, self._config.longitude = BRAZILIAN_CITIES[city_lower]
        else: self._config.latitude = self._config.longitude = 0
        self.fetchWeather()

    @pyqtSlot(result=dict)
    def getConfig(self) -> dict:
        return {
            "enabled": self._config.enabled,
            "voice_id": self._config.voice_id,
            "city": self._config.city,
            "temp": self.currentTemp,
            "description": self.currentDescription,
            "icon": self.currentIcon
        }

    @pyqtSlot(result=str)
    def getFormattedFullInfo(self) -> str:
        if not self._weather_cache: return "Dados indisponíveis."
        d = self._weather_cache
        
        info = [
            f"📍 {d.city}: {d.temp}°C, {d.description} {d.icon}",
            f"🌡️ Sensação Térmica: {d.feels_like}°C",
            f"🔼 Máxima: {d.temp_max}°C | 🔽 Mínima: {d.temp_min}°C",
            f"💧 Umidade: {d.humidity}%",
            f"💨 Vento: {d.wind_speed}km/h ({d.wind_direction})",
            f"⏲️ Pressão: {d.pressure} hPa",
            f"☀️ Índice UV: {d.uv_index}",
            f"🌧️ Precipitação: {d.precipitation}mm",
            f"🌅 Nascer do Sol: {self.currentSunrise}",
            f"🌇 Pôr do Sol: {self.currentSunset}"
        ]
        return "\n".join(info)
