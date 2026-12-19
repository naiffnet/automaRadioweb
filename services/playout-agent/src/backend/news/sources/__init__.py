"""
Fontes de Notícias - MediaPlayout

Cada arquivo neste diretório representa uma fonte individual.
Adicionar nova fonte: criar arquivo e implementar NewsSource.
"""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ..registry import NewsSourceRegistry


def register_all_sources():
    """Registra todas as fontes disponíveis"""
    from ..registry import NewsSourceRegistry
    from .brasil61 import Brasil61Source
    from .folha import FolhaSource

    # Importa e registra cada fonte
    from .g1 import G1Source
    from .google_news import GoogleNewsSource
    from .uol import UOLSource

    NewsSourceRegistry.register(G1Source())
    NewsSourceRegistry.register(UOLSource())
    NewsSourceRegistry.register(FolhaSource())
    NewsSourceRegistry.register(Brasil61Source())
    NewsSourceRegistry.register(GoogleNewsSource())

    print(f"[NewsRegistry] {NewsSourceRegistry.count()} fontes registradas")


__all__ = ['register_all_sources']
