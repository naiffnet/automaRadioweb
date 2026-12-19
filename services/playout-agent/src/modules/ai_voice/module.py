"""
AIVoiceModule - Módulo de locução por IA.
"""

from typing import TYPE_CHECKING, Callable, Dict, Optional

from PyQt6.QtCore import QObject, pyqtSignal

if TYPE_CHECKING:
    from src.backend.context import AppContext


class AIVoiceModule(QObject):
    """Módulo AI Voice: TTS, Anúncios, Previsão do Tempo."""

    synthesisComplete = pyqtSignal(str, str)  # path, category
    synthesisStarted = pyqtSignal(str)        # category
    synthesisError = pyqtSignal(str)          # error message

    def __init__(self, parent=None):
        super().__init__(parent)
        self._context = None
        self._voice_engine = None
        self._announcers = {}

    @property
    def name(self) -> str:
        return "ai_voice"

    @property
    def version(self) -> str:
        return "1.0.0"

    def initialize(self, context: "AppContext") -> None:
        """Inicialização do módulo."""
        self._context = context

        try:
            from .services.voice_service import VoiceEngine
            self._voice_engine = VoiceEngine()

            # Conecta signals
            self._voice_engine.synthesisComplete.connect(self.synthesisComplete.emit)

            # Inicializa announcers
            from .modules.history_narrator import HistoryNarrator
            from .modules.music_block import MusicBlock
            from .modules.news_hour import NewsHour
            from .modules.song_announcer import SongAnnouncer
            from .modules.weather_forecast import WeatherForecast

            settings_service = self._context.get_service("settings") if self._context else None
            self._announcers["song"] = SongAnnouncer(settings_service)
            self._announcers["weather"] = WeatherForecast(settings_service)
            self._announcers["history"] = HistoryNarrator(settings_service)
            self._announcers["news"] = NewsHour(settings_service, news_cache=self._context.get_module("news").cache_service if self._context and self._context.get_module("news") else None)
            self._announcers["music_block"] = MusicBlock(settings_service)

            from src.utils.audio_utils import safe_log
            safe_log("[AIVoiceModule] Motor de voz inicializado")
        except Exception as e:
            from src.utils.audio_utils import safe_log
            safe_log(f"[AIVoiceModule] Erro ao inicializar: {e}")

    def shutdown(self) -> None:
        """Liberação de recursos."""
        pass

    def get_services(self) -> Dict[str, Callable]:
        """Serviços expostos."""
        return {
            "synthesize": self._synthesize,
            "announce_song": self._announce_song,
            "announce_weather": self._announce_weather,
            "announce_history": self._announce_history,
            "generate_news_bulletin": self._generate_news_bulletin,
        }

    def _synthesize(self, text: str, category: str = "") -> Optional[str]:
        if self._voice_engine:
            return self._voice_engine.synthesize(text, category)
        return None

    def _announce_song(self, artist: str, title: str) -> Optional[str]:
        announcer = self._announcers.get("song")
        if announcer:
            return announcer.generate(artist, title)
        return None

    def _announce_weather(self) -> Optional[str]:
        announcer = self._announcers.get("weather")
        if announcer:
            return announcer.generate()
        return None

    def _announce_history(self, artist: str = "") -> Optional[str]:
        announcer = self._announcers.get("history")
        if announcer:
            return announcer.getFact(artist)
        return None

    def _generate_news_bulletin(self) -> Optional[str]:
        announcer = self._announcers.get("news")
        if announcer:
            return announcer.generateScript()
        return None

    @property
    def voice_engine(self):
        """Acesso direto ao engine (para compatibilidade)."""
        return self._voice_engine

    @property
    def song_announcer(self):
        return self._announcers.get("song")

    @property
    def weather(self):
        return self._announcers.get("weather")

    @property
    def history(self):
        return self._announcers.get("history")

    @property
    def news_hour(self):
        return self._announcers.get("news")
