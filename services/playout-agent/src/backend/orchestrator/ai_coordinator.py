"""
═══════════════════════════════════════════════════════════════════════════════
                    AI Coordinator - Orquestrador de IA
═══════════════════════════════════════════════════════════════════════════════

Coordena locuções automáticas, notícias e previsão do tempo.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional

from PyQt6.QtCore import QObject, pyqtSignal


class AIContentType(Enum):
    """Tipos de conteúdo de IA"""
    SONG_ANNOUNCE = "song_announce"
    NEWS = "news"
    WEATHER = "weather"
    TIME_CHECK = "time_check"
    STATION_ID = "station_id"


@dataclass
class AITask:
    """Tarefa de conteúdo de IA"""
    content_type: AIContentType
    priority: int = 0
    data: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)
    callback: Optional[Callable] = None


class AICoordinator(QObject):
    """
    Orquestrador central de conteúdo de IA.
    
    Gerencia:
    - Anúncios de músicas
    - Boletins de notícias
    - Previsão do tempo
    - Hora certa
    - Vinhetas da rádio
    """

    # Signals
    contentReady = pyqtSignal(str, str)  # (content_type, text)
    audioReady = pyqtSignal(str, str)    # (content_type, audio_path)
    queueUpdated = pyqtSignal(int)       # queue_size

    def __init__(self, parent: Optional[QObject] = None):
        super().__init__(parent)

        self._queue: List[AITask] = []
        self._is_processing = False
        self._current_task: Optional[AITask] = None

        # Referências para módulos de IA (injetados externamente)
        self._song_announcer = None
        self._news_hour = None
        self._weather = None
        self._voice_engine = None

        # Configurações
        self._song_announce_enabled = True
        self._news_enabled = True
        self._weather_enabled = True

        print("[AICoordinator] Inicializado")

    # ══════════════════════════════════════════════════════════════════════════
    # DEPENDENCY INJECTION
    # ══════════════════════════════════════════════════════════════════════════

    def set_song_announcer(self, announcer) -> None:
        """Injeta SongAnnouncer"""
        self._song_announcer = announcer

    def set_news_hour(self, news) -> None:
        """Injeta NewsHour"""
        self._news_hour = news

    def set_weather(self, weather) -> None:
        """Injeta WeatherForecast"""
        self._weather = weather

    def set_voice_engine(self, engine) -> None:
        """Injeta VoiceEngine"""
        self._voice_engine = engine

    # ══════════════════════════════════════════════════════════════════════════
    # QUEUE MANAGEMENT
    # ══════════════════════════════════════════════════════════════════════════

    def queue_task(self, task: AITask) -> None:
        """Adiciona tarefa à fila"""
        self._queue.append(task)
        self._queue.sort(key=lambda t: -t.priority)  # Maior prioridade primeiro
        self.queueUpdated.emit(len(self._queue))

    def clear_queue(self) -> None:
        """Limpa a fila"""
        self._queue.clear()
        self.queueUpdated.emit(0)

    @property
    def queue_size(self) -> int:
        """Tamanho da fila"""
        return len(self._queue)

    # ══════════════════════════════════════════════════════════════════════════
    # CONTENT GENERATION
    # ══════════════════════════════════════════════════════════════════════════

    def request_song_announcement(self, artist: str, title: str, callback: Callable = None) -> None:
        """Solicita anúncio de música"""
        if not self._song_announce_enabled:
            return

        task = AITask(
            content_type=AIContentType.SONG_ANNOUNCE,
            priority=5,
            data={"artist": artist, "title": title},
            callback=callback,
        )
        self.queue_task(task)

    def request_news_bulletin(self, category: str = "geral", callback: Callable = None) -> None:
        """Solicita boletim de notícias"""
        if not self._news_enabled:
            return

        task = AITask(
            content_type=AIContentType.NEWS,
            priority=10,  # Alta prioridade
            data={"category": category},
            callback=callback,
        )
        self.queue_task(task)

    def request_weather(self, city: str = "", callback: Callable = None) -> None:
        """Solicita previsão do tempo"""
        if not self._weather_enabled:
            return

        task = AITask(
            content_type=AIContentType.WEATHER,
            priority=8,
            data={"city": city},
            callback=callback,
        )
        self.queue_task(task)

    def request_time_check(self, callback: Callable = None) -> None:
        """Solicita hora certa"""
        now = datetime.now()
        hour = now.hour
        minute = now.minute

        # Formata hora em texto
        if minute == 0:
            text = f"São exatamente {hour} horas."
        elif minute == 30:
            text = f"São {hour} e meia."
        else:
            text = f"São {hour} horas e {minute} minutos."

        self.contentReady.emit("time_check", text)
        if callback:
            callback(text)

    # ══════════════════════════════════════════════════════════════════════════
    # PROCESSING
    # ══════════════════════════════════════════════════════════════════════════

    def process_next(self) -> bool:
        """
        Processa próxima tarefa da fila.
        
        Returns:
            True se havia tarefa para processar
        """
        if self._is_processing or not self._queue:
            return False

        self._is_processing = True
        self._current_task = self._queue.pop(0)
        self.queueUpdated.emit(len(self._queue))

        try:
            self._execute_task(self._current_task)
        except Exception as e:
            print(f"[AICoordinator] Erro: {e}")
        finally:
            self._is_processing = False
            self._current_task = None

        return True

    def _execute_task(self, task: AITask) -> None:
        """Executa uma tarefa específica"""
        text = ""

        if task.content_type == AIContentType.SONG_ANNOUNCE:
            if self._song_announcer:
                text = self._song_announcer.generate(
                    task.data.get("artist", ""),
                    task.data.get("title", "")
                )

        elif task.content_type == AIContentType.NEWS:
            if self._news_hour:
                text = self._news_hour.getManualScript(
                    task.data.get("category", "geral")
                )

        elif task.content_type == AIContentType.WEATHER:
            if self._weather:
                city = task.data.get("city", "")
                if city:
                    self._weather.setCity(city)
                text = self._weather.getManualWeatherScript()

        if text:
            self.contentReady.emit(task.content_type.value, text)

            if task.callback:
                task.callback(text)

    # ══════════════════════════════════════════════════════════════════════════
    # CONFIGURATION
    # ══════════════════════════════════════════════════════════════════════════

    def set_enabled(self, content_type: AIContentType, enabled: bool) -> None:
        """Habilita/desabilita tipo de conteúdo"""
        if content_type == AIContentType.SONG_ANNOUNCE:
            self._song_announce_enabled = enabled
        elif content_type == AIContentType.NEWS:
            self._news_enabled = enabled
        elif content_type == AIContentType.WEATHER:
            self._weather_enabled = enabled

    def get_status(self) -> Dict[str, Any]:
        """Retorna status do coordenador"""
        return {
            "queue_size": len(self._queue),
            "is_processing": self._is_processing,
            "song_announce_enabled": self._song_announce_enabled,
            "news_enabled": self._news_enabled,
            "weather_enabled": self._weather_enabled,
        }
