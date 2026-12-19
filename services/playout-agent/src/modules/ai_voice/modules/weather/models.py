from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class WeatherData:
    """Dados meteorológicos"""
    city: str
    country: str
    temp: float
    temp_min: float
    temp_max: float
    feels_like: float
    humidity: int
    pressure: int
    wind_speed: float
    wind_direction: str
    description: str
    icon: str  # Código do ícone (para UI)
    weather_code: int = 0  # WMO weather code
    is_day: bool = True
    precipitation: float = 0.0
    uv_index: float = 0.0
    sunrise: Optional[str] = None
    sunset: Optional[str] = None
    condition: str = ""  # clear/partly/cloudy/fog/drizzle/rain/snow/storm (ver weather/display.py)

@dataclass
class WeatherConfig:
    """Configuração do Weather Forecast"""
    enabled: bool = True
    voice_id: str = "locutor1"
    city: str = "São Paulo"
    country_code: str = "BR"
    latitude: float = -23.5505
    longitude: float = -46.6333
    api_provider: str = "open-meteo"  # open-meteo ou openweathermap
    openweathermap_key: str = ""
    units: str = "metric"
    update_interval_peak: int = 5  # minutos (horário de pico: 6h-22h)
    update_interval_night: int = 30  # minutos (madrugada: 22h-6h)
    schedule: List[str] = field(default_factory=lambda: ["06:00", "12:00", "18:00"])
