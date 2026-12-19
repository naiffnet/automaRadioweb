"""
CoreModule - Módulo principal de reprodução e processamento de áudio.
"""

from typing import TYPE_CHECKING, Callable, Dict

from PyQt6.QtCore import QObject, pyqtSignal

if TYPE_CHECKING:
    from src.backend.context import AppContext


class CoreModule(QObject):
    """Módulo Core: Players, Equalização, Playlist."""

    # Signals de reprodução
    trackStarted = pyqtSignal(str)
    trackEnded = pyqtSignal()
    positionChanged = pyqtSignal(int)

    # Signals de overlay
    overlayStarted = pyqtSignal(str)
    overlayEnded = pyqtSignal()

    # Signals de bed
    bedStarted = pyqtSignal()
    bedEnded = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._context = None
        self._player = None
        self._overlay = None
        self._bed = None
        self._playlist = None
        self._engineer = None

    @property
    def name(self) -> str:
        return "core"

    @property
    def version(self) -> str:
        return "1.0.0"

    def initialize(self, context: "AppContext") -> None:
        """Inicialização do módulo com contexto."""
        self._context = context

        # Importa componentes do módulo
        # Por enquanto, usa os existentes até a migração completa
        try:
            from src.player.engine import AudioEngine
            self._engine = AudioEngine()

            # Conecta signals do engine aos signals do módulo
            self._engine.trackEnded.connect(self.trackEnded.emit)
            self._engine.overlay_ended.connect(self.overlayEnded.emit)

            print("[CoreModule] Motor de áudio inicializado")
        except Exception as e:
            print(f"[CoreModule] Erro ao inicializar engine: {e}")

    def shutdown(self) -> None:
        """Liberação de recursos."""
        if self._engine:
            self._engine.close()

    def get_services(self) -> Dict[str, Callable]:
        """Serviços expostos para outros módulos."""
        return {
            "play": self._play,
            "pause": self._pause,
            "stop": self._stop,
            "load": self._load,
            "seek": self._seek,
            "play_overlay": self._play_overlay,
            "play_bed": self._play_bed,
            "get_position": self._get_position,
            "get_duration": self._get_duration,
        }

    # Wrappers para o engine
    def _play(self):
        if self._engine:
            self._engine.play()

    def _pause(self):
        if self._engine:
            self._engine.pause()

    def _stop(self):
        if self._engine:
            self._engine.stop()

    def _load(self, path: str):
        if self._engine:
            self._engine.load(path)

    def _seek(self, position_ms: int):
        if self._engine:
            self._engine.seek(position_ms)

    def _play_overlay(self, path: str, volume: int = 200):
        if self._engine:
            self._engine.play_overlay(path, volume)

    def _play_bed(self, path: str, volume: int = 40):
        if self._engine:
            self._engine.play_bed(path, volume)

    def _get_position(self) -> int:
        return self._engine.get_position() if self._engine else 0

    def _get_duration(self) -> int:
        return self._engine.get_duration() if self._engine else 0

    @property
    def engine(self):
        """Acesso direto ao engine (para compatibilidade)."""
        return self._engine
