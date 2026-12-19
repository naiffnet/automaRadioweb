"""Inserir notícias na playlist fechava o app (15/12/2026).

A prévia do item chamava NewsHour.generateScript(), que lia um atributo que
só existia depois de uma busca RSS (``_news_cache``). O AttributeError saía
dentro de um callback e o PyQt6 encerrava o processo.
"""

import threading

from src.backend.controllers.playlist_manager import PlaylistManager
from src.modules.ai_voice.modules.news_hour import NewsHour, NewsItem


class _Cache:
    def __init__(self, news):
        self._lock = threading.Lock()
        self._cache = {"categories": {"geral": news}}

    def _normalize_for_tts(self, text):
        return text


def test_generate_script_without_any_news_returns_empty():
    hour = NewsHour(None, news_cache=None)
    assert hour.generateScript() == ""


def test_generate_script_uses_the_news_service_without_a_previous_rss_fetch():
    long_summary = "Resumo " * 60
    hour = NewsHour(None, news_cache=_Cache([{"title": "Ponte reaberta", "summary": long_summary}]))
    script = hour.generateScript()
    assert "Ponte reaberta" in script


def test_generate_script_falls_back_to_rss_items():
    hour = NewsHour(None, news_cache=_Cache([]))
    hour._news_cache_items = [NewsItem(title="Chuva no fim de semana", description="", source="g1")]
    assert "Chuva no fim de semana" in hour.generateScript()


class _Broken:
    def generateScript(self):
        raise RuntimeError("sem rede")


class _Ai:
    news_hour = _Broken()


def test_playlist_listing_survives_a_failing_preview():
    pm = PlaylistManager()
    pm._playlist = [{"type": "ai_task", "path": "ai_task://news", "title": "Notícias"}]
    items = pm.get_playlist_formatted(None, _Ai(), None)
    assert len(items) == 1
    assert items[0].get("previewText", "") == ""
