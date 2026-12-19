"""
═══════════════════════════════════════════════════════════════════════════════
                    Geocoding - Serviço de Coordenadas
═══════════════════════════════════════════════════════════════════════════════

Serviço de geocoding para obter coordenadas de cidades.
"""

from typing import Dict, Optional, Tuple

import aiohttp

# Cidades brasileiras comuns (lat, lon) - Cache local
BRAZILIAN_CITIES: Dict[str, Tuple[float, float]] = {
    "são paulo": (-23.5505, -46.6333),
    "rio de janeiro": (-22.9068, -43.1729),
    "brasília": (-15.7801, -47.9292),
    "belo horizonte": (-19.9167, -43.9345),
    "salvador": (-12.9714, -38.5014),
    "fortaleza": (-3.7172, -38.5433),
    "curitiba": (-25.4284, -49.2733),
    "recife": (-8.0476, -34.8770),
    "porto alegre": (-30.0346, -51.2177),
    "manaus": (-3.1190, -60.0217),
    "goiânia": (-16.6869, -49.2648),
    "campinas": (-22.9099, -47.0626),
    "belém": (-1.4558, -48.4902),
    "guarulhos": (-23.4538, -46.5333),
    "vitória": (-20.3155, -40.3128),
    "natal": (-5.7793, -35.2009),
    "maceió": (-9.6498, -35.7089),
    "florianópolis": (-27.5954, -48.5480),
    "joão pessoa": (-7.1195, -34.8450),
    "são luís": (-2.5387, -44.2829),
    "teresina": (-5.0892, -42.8019),
    "campo grande": (-20.4697, -54.6201),
    "cuiabá": (-15.6014, -56.0979),
    "porto velho": (-8.7612, -63.9004),
    "ribeirão preto": (-21.1767, -47.8208),
    "santos": (-23.9608, -46.3336),
    "londrina": (-23.3045, -51.1696),
    "joinville": (-26.3045, -48.8487),
    "uberlândia": (-18.9186, -48.2772),
    "sorocaba": (-23.5015, -47.4526),
}


class GeocodingService:
    """
    Serviço de geocoding usando cache local + Open-Meteo API.
    """

    GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"

    def __init__(self):
        self._cache: Dict[str, Tuple[float, float]] = BRAZILIAN_CITIES.copy()

    def get_cached(self, city: str) -> Optional[Tuple[float, float]]:
        """Retorna coordenadas do cache local se disponível"""
        city_lower = city.lower().strip()
        return self._cache.get(city_lower)

    async def geocode(self, city: str) -> Tuple[float, float]:
        """
        Obtém coordenadas de uma cidade.
        
        Primeiro verifica cache local, depois usa API.
        
        Args:
            city: Nome da cidade
            
        Returns:
            Tupla (latitude, longitude)
        """
        city_lower = city.lower().strip()

        # Verifica cache
        if city_lower in self._cache:
            return self._cache[city_lower]

        # Usa API de geocoding
        try:
            async with aiohttp.ClientSession() as session:
                params = {"name": city, "count": 1, "language": "pt"}
                async with session.get(self.GEOCODING_URL, params=params, timeout=10) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        if "results" in data and data["results"]:
                            result = data["results"][0]
                            coords = (result["latitude"], result["longitude"])
                            # Adiciona ao cache
                            self._cache[city_lower] = coords
                            return coords
        except Exception as e:
            print(f"[GeocodingService] Erro: {e}")

        # Fallback: São Paulo
        print(f"[GeocodingService] Cidade não encontrada: {city}, usando São Paulo")
        return -23.5505, -46.6333

    def add_to_cache(self, city: str, lat: float, lon: float) -> None:
        """Adiciona cidade ao cache local"""
        self._cache[city.lower().strip()] = (lat, lon)


# Instância global
_geocoding_service: Optional[GeocodingService] = None


def get_geocoding_service() -> GeocodingService:
    """Retorna instância global do serviço de geocoding"""
    global _geocoding_service
    if _geocoding_service is None:
        _geocoding_service = GeocodingService()
    return _geocoding_service
