"""
═══════════════════════════════════════════════════════════════════════════════
                    Open-Meteo Provider
═══════════════════════════════════════════════════════════════════════════════

Provider gratuito Open-Meteo (10.000 req/dia, sem API key).
"""

from typing import Optional, Tuple

import aiohttp

from ..base import WeatherData, WeatherProvider


class OpenMeteoProvider(WeatherProvider):
    """
    Provider Open-Meteo - API gratuita e sem necessidade de API key.
    
    Docs: https://open-meteo.com/en/docs
    """

    URL = "https://api.open-meteo.com/v1/forecast"

    # Mapeamento WMO Weather Code → (descrição, emoji_dia, icon_name)
    WMO_CODES = {
        0: ("Céu limpo", "☀️", "clear"),
        1: ("Predominantemente limpo", "🌤️", "partly_cloudy"),
        2: ("Parcialmente nublado", "⛅", "cloudy"),
        3: ("Nublado", "☁️", "overcast"),
        45: ("Névoa", "🌫️", "fog"),
        48: ("Névoa com geada", "🌫️", "fog"),
        51: ("Chuvisco leve", "🌦️", "drizzle"),
        53: ("Chuvisco moderado", "🌦️", "drizzle"),
        55: ("Chuvisco forte", "🌧️", "drizzle"),
        56: ("Chuvisco congelante leve", "🌧️", "freezing_drizzle"),
        57: ("Chuvisco congelante forte", "🌧️", "freezing_drizzle"),
        61: ("Chuva leve", "🌧️", "rain"),
        63: ("Chuva moderada", "🌧️", "rain"),
        65: ("Chuva forte", "🌧️", "heavy_rain"),
        66: ("Chuva congelante leve", "🌧️", "freezing_rain"),
        67: ("Chuva congelante forte", "🌧️", "freezing_rain"),
        71: ("Neve leve", "🌨️", "snow"),
        73: ("Neve moderada", "🌨️", "snow"),
        75: ("Neve forte", "❄️", "heavy_snow"),
        77: ("Granizo", "🌨️", "sleet"),
        80: ("Pancadas de chuva leves", "🌦️", "showers"),
        81: ("Pancadas de chuva moderadas", "🌧️", "showers"),
        82: ("Pancadas de chuva fortes", "⛈️", "heavy_showers"),
        85: ("Pancadas de neve leves", "🌨️", "snow_showers"),
        86: ("Pancadas de neve fortes", "❄️", "heavy_snow_showers"),
        95: ("Tempestade", "⛈️", "thunderstorm"),
        96: ("Tempestade com granizo leve", "⛈️", "thunderstorm_hail"),
        99: ("Tempestade com granizo forte", "⛈️", "thunderstorm_hail"),
    }

    # Emojis para noite (se diferentes do dia)
    NIGHT_EMOJIS = {
        0: "🌙",   # Céu limpo
        1: "🌙",   # Predominantemente limpo
        2: "☁️",   # Parcialmente nublado
        51: "🌧️",  # Chuvisco (remove sol)
        80: "🌧️",  # Pancadas de chuva (remove sol)
    }

    @property
    def name(self) -> str:
        return "Open-Meteo"

    @property
    def requires_api_key(self) -> bool:
        return False

    @property
    def daily_limit(self) -> int:
        return 10000

    def _parse_wmo_code(self, code: int, is_day: bool = True) -> Tuple[str, str, str]:
        """Retorna (descrição, emoji, icon_name) para código WMO"""
        desc, emoji, icon = self.WMO_CODES.get(code, ("Indisponível", "❓", "unknown"))

        # Ajusta emoji se for noite
        if not is_day and code in self.NIGHT_EMOJIS:
            emoji = self.NIGHT_EMOJIS[code]

        return desc, emoji, icon

    async def fetch(self, lat: float, lon: float, city: str = "") -> Optional[WeatherData]:
        """Busca dados do Open-Meteo"""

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
                async with session.get(self.URL, params=params, timeout=10) as resp:
                    if resp.status == 200:
                        data = await resp.json()

                        current = data.get("current", {})
                        daily = data.get("daily", {})

                        weather_code = current.get("weather_code", 0)
                        is_day = current.get("is_day", 1) == 1
                        description, icon_emoji, icon_name = self._parse_wmo_code(weather_code, is_day)

                        wind_deg = current.get("wind_direction_10m", 0)

                        return WeatherData(
                            city=city or "Desconhecida",
                            country="BR",
                            temp=round(current.get("temperature_2m", 0)),
                            temp_min=round(daily.get("temperature_2m_min", [0])[0]),
                            temp_max=round(daily.get("temperature_2m_max", [0])[0]),
                            feels_like=round(current.get("apparent_temperature", 0)),
                            humidity=current.get("relative_humidity_2m", 0),
                            pressure=round(current.get("pressure_msl", 0)),
                            wind_speed=round(current.get("wind_speed_10m", 0)),
                            wind_direction=self.get_wind_direction(wind_deg),
                            description=description,
                            icon=icon_emoji,
                            weather_code=weather_code,
                            is_day=current.get("is_day", 1) == 1,
                            precipitation=current.get("precipitation", 0),
                            uv_index=daily.get("uv_index_max", [0])[0],
                            sunrise=daily.get("sunrise", [""])[0],
                            sunset=daily.get("sunset", [""])[0],
                        )
                    else:
                        print(f"[OpenMeteoProvider] Erro: {resp.status}")
                        return None

        except Exception as e:
            print(f"[OpenMeteoProvider] Erro: {e}")
            return None
