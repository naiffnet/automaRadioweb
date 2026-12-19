"""
Regras reutilizáveis para processamento de notícias.

- html_cleaner: Limpeza de HTML e normalização de texto
- category_detector: Detecção automática de categoria
- region_detector: Detecção de região geográfica
"""

from .category_detector import CATEGORY_KEYWORDS, detect_category
from .html_cleaner import (
    BOILERPLATE_PATTERNS,
    BREAKING_KEYWORDS,
    CLICKBAIT_PATTERNS,
    clean_content,
    clean_html,
    is_breaking_news,
    is_clickbait,
    reconstruct_radio_text,
)
from .region_detector import REGION_KEYWORDS, detect_region

__all__ = [
    'clean_html',
    'clean_content',
    'is_clickbait',
    'is_breaking_news',
    'reconstruct_radio_text',
    'detect_category',
    'detect_region',
    'CATEGORY_KEYWORDS',
    'REGION_KEYWORDS',
    'CLICKBAIT_PATTERNS',
    'BOILERPLATE_PATTERNS',
    'BREAKING_KEYWORDS',
]

