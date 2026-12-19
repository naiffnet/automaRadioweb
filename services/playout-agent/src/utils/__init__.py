"""
Utils - Módulo de utilitários compartilhados
"""

from .media import (
    MUTAGEN_AVAILABLE,
    extract_album_art,
    extract_album_art_bytes,
    extract_cover_to_file,
    format_duration,
    get_metadata,
    get_tag_value,
)
from .storage import Storage, storage
from .template_manager import TemplateManager, get_template_manager

__all__ = [
    "MUTAGEN_AVAILABLE",
    "extract_album_art",
    "extract_album_art_bytes",
    "extract_cover_to_file",
    "get_metadata",
    "get_tag_value",
    "format_duration",
    "storage",
    "Storage",
    "TemplateManager",
    "get_template_manager",
]

