"""
═══════════════════════════════════════════════════════════════════════════════
                    Weather Module - Previsão do Tempo Modular
═══════════════════════════════════════════════════════════════════════════════

Módulo modular de previsão do tempo com suporte a múltiplos providers.

Uso:
    from src.ai.weather import WeatherProviderRegistry, get_geocoding_service
    
    provider = WeatherProviderRegistry.get_default()
    geo = get_geocoding_service()
    
    lat, lon = await geo.geocode("São Paulo")
    data = await provider.fetch(lat, lon, "São Paulo")
"""

from .base import WeatherData, WeatherProvider
from .geocoding import BRAZILIAN_CITIES, GeocodingService, get_geocoding_service
from .registry import WeatherProviderRegistry, register_all_providers

__all__ = [
    'WeatherProvider',
    'WeatherData',
    'WeatherProviderRegistry',
    'register_all_providers',
    'GeocodingService',
    'get_geocoding_service',
    'BRAZILIAN_CITIES',
]
