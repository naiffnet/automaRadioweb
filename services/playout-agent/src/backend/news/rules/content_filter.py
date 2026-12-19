"""Barra itens que não são notícia para ler no ar (playlist de vídeos, galerias, podcasts).

A coleta traz, junto com as matérias, páginas que só reúnem vídeos de um
telejornal ("VÍDEOS: Bom Dia Rio de terça..."), cujo texto é apenas "Assista aos
vídeos...". Lidas no ar viram uma chamada vazia, então ficam de fora.

Matéria de verdade que apenas traz um vídeo junto ("...; VÍDEO") continua; só a
marca "VÍDEO" sai do título, porque no rádio ela não faz sentido.
"""

import re
from typing import Optional
from urllib.parse import urlparse

# Trechos do caminho da URL que indicam página de vídeo/galeria/áudio, não matéria
_MEDIA_PATH_SEGMENTS = {"playlist", "playlists", "video", "videos", "edicao", "fotos", "galeria", "podcast", "podcasts"}
_MEDIA_SEGMENT_PREFIXES = ("videos-", "playlist-", "galeria-", "fotos-")

# Título que é compilação de mídia, não notícia
_MEDIA_TITLE = re.compile(r"^\s*(v[ií]deos|fotos|galeria|podcast|ao vivo|assista)\s*[:\-–]", re.IGNORECASE)

# Texto que só convida a assistir/ouvir
_MEDIA_SUMMARY = re.compile(
    r"^\s*(assista|veja os v[ií]deos|v[ií]deos d[oa]s?|confira os v[ií]deos|ou[cç]a o (podcast|epis[oó]dio)|veja as fotos)\b",
    re.IGNORECASE,
)

_TITLE_PREFIX = re.compile(r"^\s*v[ií]deo\s*[:\-–]\s*", re.IGNORECASE)
_TITLE_SUFFIX = re.compile(r"\s*[;,\-–]\s*v[ií]deos?\s*$", re.IGNORECASE)


def media_reason(item: dict) -> Optional[str]:
    """Motivo para não usar o item como notícia (None = é notícia)."""
    title = str(item.get("title") or "")
    summary = str(item.get("summary") or "").strip()
    url = str(item.get("url") or "")

    if _MEDIA_TITLE.match(title):
        return "título de compilação de mídia"
    try:
        segments = [s.lower() for s in urlparse(url).path.split("/") if s]
    except ValueError:
        segments = []
    # O último trecho é o nome da página: "video-idosas-jogam..." é matéria normal
    for seg in segments[:-1]:
        if seg in _MEDIA_PATH_SEGMENTS or seg.startswith(_MEDIA_SEGMENT_PREFIXES):
            return "endereço de página de vídeo/galeria"
    if _MEDIA_SUMMARY.match(summary) and len(summary) < 200:
        return "texto só convida a assistir"
    return None


def is_radio_news(item: dict) -> bool:
    return media_reason(item) is None


def clean_media_title(title: str) -> str:
    """Tira "VÍDEO:" do começo e "; VÍDEO" do fim do título."""
    cleaned = _TITLE_SUFFIX.sub("", _TITLE_PREFIX.sub("", str(title or "")))
    cleaned = cleaned.strip()
    if cleaned and cleaned[0].islower():
        cleaned = cleaned[0].upper() + cleaned[1:]
    return cleaned or str(title or "")
