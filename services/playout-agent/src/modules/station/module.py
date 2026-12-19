"""
StationModule - Módulo de dados da rádio.
"""

from typing import TYPE_CHECKING, Any, Callable, Dict

from PyQt6.QtCore import QObject, pyqtSignal

from src.utils.audio_utils import safe_log

if TYPE_CHECKING:
    from src.backend.context import AppContext


class StationModule(QObject):
    """Módulo Station: Dados e configurações da rádio."""

    profileUpdated = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._context = None
        self._station_service = None

    @property
    def name(self) -> str:
        return "station"

    @property
    def version(self) -> str:
        return "1.0.0"

    def initialize(self, context: "AppContext") -> None:
        """Inicialização do módulo."""
        self._context = context

        try:
            from src.backend.station import StationService
            self._station_service = StationService()

            # Conecta signals
            self._station_service.profileUpdated.connect(self.profileUpdated.emit)

            safe_log("[StationModule] Serviço de estação inicializado")
        except Exception as e:
            safe_log(f"[StationModule] Erro ao inicializar: {e}")

    def shutdown(self) -> None:
        """Liberação de recursos."""
        pass

    def get_services(self) -> Dict[str, Callable]:
        """Serviços expostos."""
        return {
            "get_profile": self._get_profile,
            "save_profile": self._save_profile,
            "get_name": self._get_name,
            "get_city": self._get_city,
            "get_state": self._get_state,
        }

    def _get_profile(self) -> Dict[str, Any]:
        if self._station_service:
            return self._station_service.getProfile()
        return {}

    def _save_profile(self, profile: Dict[str, Any]) -> None:
        if self._station_service:
            self._station_service.saveProfile(profile)

    def _get_name(self) -> str:
        if self._station_service:
            return self._station_service.name
        return ""

    def _get_city(self) -> str:
        if self._station_service:
            return self._station_service.city
        return ""

    def _get_state(self) -> str:
        if self._station_service:
            return self._station_service.state
        return ""

    @property
    def station_service(self):
        """Acesso direto ao serviço (para compatibilidade)."""
        return self._station_service
