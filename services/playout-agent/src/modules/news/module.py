"""
NewsModule - Módulo de gerenciamento de notícias.
"""

from typing import TYPE_CHECKING, Any, Callable, Dict, List

from PyQt6.QtCore import QObject, QTimer, pyqtSignal

from src.utils.audio_utils import safe_log

if TYPE_CHECKING:
    from src.backend.context import AppContext


class NewsModule(QObject):
    """Módulo News: Scraping, Cache, Normalização (Refatorado v5.0)."""

    newsUpdated = pyqtSignal()
    updateStarted = pyqtSignal()
    updateFinished = pyqtSignal()

    AUTO_UPDATE_INTERVAL_MS = 30 * 60 * 1000  # 30 minutos

    def __init__(self, parent=None):
        super().__init__(parent)
        self._context = None
        self._cache_service = None
        self._scraper_service = None
        self._norm_service = None
        self._auto_update_timer = None

    @property
    def name(self) -> str: return "news"

    @property
    def version(self) -> str: return "5.0.0"

    @property
    def cache_service(self): return self._cache_service

    def initialize(self, context: "AppContext") -> None:
        self._context = context
        from .services.cache_service import CacheService
        from .services.normalization_service import NormalizationService
        from .services.scraper_service import ScraperService

        self._cache_service = CacheService()
        self._scraper_service = ScraperService(self._cache_service, self._context)
        self._norm_service = NormalizationService()

        # Conecta signals para a ponte QML
        self._scraper_service.updateStarted.connect(self.updateStarted.emit)
        self._scraper_service.updateFinished.connect(self.updateFinished.emit)
        self._scraper_service.newsUpdated.connect(self.newsUpdated.emit)

        # Auto-update periódico (30 min)
        self._auto_update_timer = QTimer(self)
        self._auto_update_timer.timeout.connect(self._update_cache)
        self._auto_update_timer.start(self.AUTO_UPDATE_INTERVAL_MS)

        safe_log("[NewsModule v5] Inicializado com sucesso.")

    def shutdown(self) -> None:
        if self._auto_update_timer:
            self._auto_update_timer.stop()

    def get_services(self) -> Dict[str, Callable]:
        return {
            "get_news": self._get_news,
            "get_all_news": lambda: self._cache_service.get_all_news(),
            "update_cache": self._update_cache,
            "delete_news": lambda nid: self._cache_service.delete_news(nid),
        }

    def _get_news(self, category: str = "Geral") -> List[Dict]:
        """Retorna notícias normalizadas para TTS."""
        raw = self._cache_service.get_news(category)
        if not self._norm_service or not raw:
            return raw
        # Normaliza texto de cada notícia para TTS (expande siglas, moedas, datas)
        for news in raw:
            if "summary" in news and news["summary"]:
                news["summary_tts"] = self._norm_service.normalize(news["summary"])
            if "title" in news and news["title"]:
                news["title_tts"] = self._norm_service.normalize(news["title"])
        return raw

    def _update_cache(self, clear_first: bool = False) -> None:
        self._scraper_service.start_update(clear_first=clear_first)

