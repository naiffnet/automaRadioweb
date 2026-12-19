"""
═══════════════════════════════════════════════════════════════════════════════
                    Weather Provider Registry
═══════════════════════════════════════════════════════════════════════════════

Registro e auto-descoberta de providers de clima.
"""

from typing import Dict, List, Optional

from .base import WeatherProvider


class WeatherProviderRegistry:
    """
    Registro centralizado de providers de clima.
    
    Permite:
    - Registrar múltiplos providers
    - Fallback automático se um falhar
    - Seleção por nome
    """

    _providers: Dict[str, WeatherProvider] = {}
    _default: Optional[str] = None

    @classmethod
    def register(cls, provider: WeatherProvider, as_default: bool = False) -> None:
        """
        Registra um provider.
        
        Args:
            provider: Instância do provider
            as_default: Se é o provider padrão
        """
        name = provider.name.lower().replace(" ", "_").replace("-", "_")
        cls._providers[name] = provider

        if as_default or cls._default is None:
            cls._default = name

        print(f"[WeatherRegistry] Registrado: {provider.name}")

    @classmethod
    def get(cls, name: str) -> Optional[WeatherProvider]:
        """Obtém provider por nome"""
        key = name.lower().replace(" ", "_").replace("-", "_")
        return cls._providers.get(key)

    @classmethod
    def get_default(cls) -> Optional[WeatherProvider]:
        """Retorna o provider padrão"""
        if cls._default:
            return cls._providers.get(cls._default)
        return None

    @classmethod
    def all(cls) -> List[WeatherProvider]:
        """Retorna todos os providers registrados"""
        return list(cls._providers.values())

    @classmethod
    def names(cls) -> List[str]:
        """Retorna nomes dos providers"""
        return [p.name for p in cls._providers.values()]

    @classmethod
    def set_default(cls, name: str) -> bool:
        """Define o provider padrão"""
        key = name.lower().replace(" ", "_").replace("-", "_")
        if key in cls._providers:
            cls._default = key
            return True
        return False


def register_all_providers() -> None:
    """Registra todos os providers disponíveis"""
    from .providers import OpenMeteoProvider

    # Open-Meteo como padrão (gratuito, sem API key)
    WeatherProviderRegistry.register(OpenMeteoProvider(), as_default=True)

    print(f"[WeatherRegistry] {len(WeatherProviderRegistry.all())} providers registrados")


# Auto-registra ao importar o módulo
register_all_providers()
