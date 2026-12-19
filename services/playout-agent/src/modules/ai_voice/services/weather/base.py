"""
═══════════════════════════════════════════════════════════════════════════════
                    Weather Provider - Classe Base
═══════════════════════════════════════════════════════════════════════════════

Interface abstrata para providers de previsão do tempo.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional


@dataclass
class WeatherData:
    """Dados meteorológicos padronizados"""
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
    icon: str  # Emoji ou código do ícone
    weather_code: int = 0
    is_day: bool = True
    precipitation: float = 0.0
    uv_index: float = 0.0
    sunrise: Optional[str] = None
    sunset: Optional[str] = None


class WeatherProvider(ABC):
    """
    Classe base abstrata para providers de clima.
    
    Cada provider implementa fetch() para buscar dados de sua API.
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Nome do provider (ex: 'Open-Meteo', 'OpenWeatherMap')"""
        pass

    @property
    @abstractmethod
    def requires_api_key(self) -> bool:
        """Se o provider requer API key"""
        pass

    @property
    def daily_limit(self) -> int:
        """Limite de requisições por dia (default: ilimitado)"""
        return 0  # 0 = sem limite

    @abstractmethod
    async def fetch(self, lat: float, lon: float, city: str = "") -> Optional[WeatherData]:
        """
        Busca dados meteorológicos.
        
        Args:
            lat: Latitude
            lon: Longitude
            city: Nome da cidade (para exibição)
            
        Returns:
            WeatherData com os dados ou None se falhar
        """
        pass

    def get_wind_direction(self, degrees: float) -> str:
        """Converte graus em direção cardinal"""
        directions = [
            (0, 22.5, "Norte"),
            (22.5, 67.5, "Nordeste"),
            (67.5, 112.5, "Leste"),
            (112.5, 157.5, "Sudeste"),
            (157.5, 202.5, "Sul"),
            (202.5, 247.5, "Sudoeste"),
            (247.5, 292.5, "Oeste"),
            (292.5, 337.5, "Noroeste"),
            (337.5, 360, "Norte"),
        ]
        for min_deg, max_deg, direction in directions:
            if min_deg <= degrees < max_deg:
                return direction
        return "variável"
