"""
Geocoding - exports
"""

from .service import BRAZILIAN_CITIES, GeocodingService, get_geocoding_service

__all__ = ['GeocodingService', 'get_geocoding_service', 'BRAZILIAN_CITIES']
