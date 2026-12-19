"""
═══════════════════════════════════════════════════════════════════════════════
                    NEWS MODULE - Sistema Modular de Notícias
═══════════════════════════════════════════════════════════════════════════════

Arquitetura modular para fontes de notícias.
Cada fonte é um arquivo isolado em sources/.
"""

from .base.source import NewsItem, NewsSource
from .registry import NewsSourceRegistry

__all__ = [
    'NewsSourceRegistry',
    'NewsSource',
    'NewsItem',
]
