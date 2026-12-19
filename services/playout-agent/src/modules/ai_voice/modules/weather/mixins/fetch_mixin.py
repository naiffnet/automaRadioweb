from typing import Optional, Tuple

import aiohttp

from ..display import condition_from_text, condition_from_wmo
from ..constants import BRAZILIAN_CITIES, NIGHT_EMOJIS, OPEN_METEO_GEOCODING, OPEN_METEO_URL, WIND_DIRECTIONS, WMO_CODES
from ..models import WeatherData


class WeatherFetchMixin:
    """Mixin para busca de dados e geocodificação."""

    async def _geocode_city(self, city: str) -> Tuple[float, float]:
        """Obtém coordenadas de uma cidade."""
        city_lower = city.lower()
        if city_lower in BRAZILIAN_CITIES:
            return BRAZILIAN_CITIES[city_lower]

        try:
            async with aiohttp.ClientSession() as session:
                params = {"name": city, "count": 1, "language": "pt"}
                async with session.get(OPEN_METEO_GEOCODING, params=params, timeout=10) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        if "results" in data and data["results"]:
                            result = data["results"][0]
                            return result["latitude"], result["longitude"]
        except Exception as e:
            print(f"[WeatherForecast] Erro geocoding: {e}")

        return -23.5505, -46.6333 # Fallback SP

    async def _fetch_open_meteo(self, lat: float, lon: float) -> Optional[WeatherData]:
        """Busca dados do Open-Meteo."""
        params = {
            "latitude": lat,
            "longitude": lon,
            "current": "temperature_2m,relative_humidity_2m,apparent_temperature,is_day,precipitation,weather_code,wind_speed_10m,wind_direction_10m,pressure_msl",
            "daily": "temperature_2m_max,temperature_2m_min,sunrise,sunset,uv_index_max",
            "timezone": "America/Sao_Paulo",
            "forecast_days": 1,
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(OPEN_METEO_URL, params=params, timeout=10) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        current = data.get("current", {})
                        daily = data.get("daily", {})

                        weather_code = current.get("weather_code", 0)
                        is_day = current.get("is_day", 1) == 1
                        description, icon_emoji, _ = self._parse_wmo_code(weather_code, is_day)

                        return WeatherData(
                            city=self._config.city,
                            country="BR",
                            temp=round(current.get("temperature_2m", 0)),
                            temp_min=round(daily.get("temperature_2m_min", [0])[0]),
                            temp_max=round(daily.get("temperature_2m_max", [0])[0]),
                            feels_like=round(current.get("apparent_temperature", 0)),
                            humidity=current.get("relative_humidity_2m", 0),
                            pressure=round(current.get("pressure_msl", 0)),
                            wind_speed=round(current.get("wind_speed_10m", 0)),
                            wind_direction=self._get_wind_direction(current.get("wind_direction_10m", 0)),
                            description=description,
                            icon=icon_emoji,
                            weather_code=weather_code,
                            is_day=is_day,
                            precipitation=current.get("precipitation", 0),
                            uv_index=daily.get("uv_index_max", [0])[0],
                            sunrise=daily.get("sunrise", [""])[0],
                            sunset=daily.get("sunset", [""])[0],
                            condition=condition_from_wmo(weather_code),
                        )
        except Exception as e:
            print(f"[WeatherForecast] Erro ao buscar clima: {e}")
        return None

    def _get_wind_direction(self, degrees: float) -> str:
        for (min_deg, max_deg), direction in WIND_DIRECTIONS.items():
            if min_deg <= degrees < max_deg:
                return direction
        return "variável"

    def _parse_wmo_code(self, code: int, is_day: bool = True) -> Tuple[str, str, str]:
        desc, emoji, icon = WMO_CODES.get(code, ("Indisponível", "❓", "unknown"))
        if not is_day and code in NIGHT_EMOJIS:
            emoji = NIGHT_EMOJIS[code]
        return desc, emoji, icon

    async def _fetch_wttr_in(self, city: str) -> Optional[WeatherData]:
        """Busca dados de wttr.in como fallback."""
        from urllib.parse import quote
        import ssl
        city_encoded = quote(city)
        url = f"https://wttr.in/{city_encoded}?format=j1"
        try:
            # wttr.in às vezes tem problemas com SSL se o Python não estiver com certificados atualizados no Windows,
            # então criamos um ClientSession que ignora a verificação SSL para máxima robustez (fallback de emergência).
            connector = aiohttp.TCPConnector(ssl=False)
            async with aiohttp.ClientSession(connector=connector) as session:
                async with session.get(url, timeout=10) as resp:
                    if resp.status == 200:
                        text = await resp.text()
                        import json
                        data = json.loads(text)
                        current = data.get("current_condition", [{}])[0]
                        weather = data.get("weather", [{}])[0]
                        astronomy = weather.get("astronomy", [{}])[0]

                        # Traduz ou obtém descrição em português
                        desc = ""
                        for desc_pt in current.get("lang_pt", []):
                            desc = desc_pt.get("value", "")
                        if not desc:
                            desc = current.get("weatherDesc", [{}])[0].get("value", "Nublado")

                        temp = float(current.get("temp_C", 0))
                        feels_like = float(current.get("FeelsLikeC", temp))
                        humidity = int(current.get("humidity", 0))
                        pressure = int(current.get("pressure", 1013))
                        wind_speed = float(current.get("windspeedKmph", 0))
                        wind_dir = current.get("winddir16Point", "Variável")

                        temp_min = float(weather.get("mintempC", temp))
                        temp_max = float(weather.get("maxtempC", temp))
                        uv_index = float(weather.get("uvIndex", 0))

                        sunrise = astronomy.get("sunrise")
                        sunset = astronomy.get("sunset")
                        precipitation = float(current.get("precipMM", 0.0))

                        # Mapeia o weatherCode do wttr.in para o WMO code ou mantém padrão
                        wttr_code = int(current.get("weatherCode", 0))
                        is_day = current.get("is_day", "yes") == "yes" or current.get("is_day") == 1

                        # Alguns ícones simples com base na descrição
                        desc_lower = desc.lower()
                        if "clear" in desc_lower or "sol" in desc_lower or "limpo" in desc_lower:
                            icon = "☀️" if is_day else "🌙"
                        elif "rain" in desc_lower or "chuva" in desc_lower or "chuvisco" in desc_lower:
                            icon = "🌧️"
                        elif "thunder" in desc_lower or "tempestade" in desc_lower:
                            icon = "⛈️"
                        elif "snow" in desc_lower or "neve" in desc_lower:
                            icon = "🌨️"
                        else:
                            icon = "☁️"

                        print(f"[WeatherForecast] Fallback wttr.in bem-sucedido para {city}: {temp}C, {desc}")
                        return WeatherData(
                            city=city,
                            country="BR",
                            temp=round(temp),
                            temp_min=round(temp_min),
                            temp_max=round(temp_max),
                            feels_like=round(feels_like),
                            humidity=humidity,
                            pressure=pressure,
                            wind_speed=round(wind_speed),
                            wind_direction=wind_dir,
                            description=desc,
                            icon=icon,
                            weather_code=wttr_code,
                            is_day=is_day,
                            precipitation=precipitation,
                            uv_index=uv_index,
                            sunrise=sunrise,
                            sunset=sunset,
                            condition=condition_from_text(desc),
                        )
        except Exception as e:
            print(f"[WeatherForecast] Erro no fallback wttr.in para {city}: {e}")
        return None
