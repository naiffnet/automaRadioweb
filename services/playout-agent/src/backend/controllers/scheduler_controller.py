"""
═══════════════════════════════════════════════════════════════════════════════
                    SCHEDULER CONTROLLER - Agendador de Eventos
═══════════════════════════════════════════════════════════════════════════════

Centraliza toda a lógica de eventos agendados e fila diária.
Extraído do monolítico backend.py na Fase 6 da refatoração modular.
"""

from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any, Dict, List, Optional

from PyQt6.QtCore import QObject, pyqtSignal, pyqtSlot

if TYPE_CHECKING:
    from src.backend.context import AppContext
    from src.backend.services.scheduler_service import SchedulerService


class SchedulerController(QObject):
    """Controlador de eventos agendados e fila diária."""

    # Signals
    eventsChanged = pyqtSignal()
    eventTriggered = pyqtSignal(dict)

    def __init__(
        self,
        scheduler: "SchedulerService",
        context: Optional["AppContext"] = None,
        parent: Optional[QObject] = None
    ):
        super().__init__(parent)
        self.scheduler = scheduler
        self._context = context

    # ═══════════════════════════════════════════════════════════════════════════
    # LEITURA DE EVENTOS
    # ═══════════════════════════════════════════════════════════════════════════

    @pyqtSlot(result=list)
    def get_events(self) -> List[Dict[str, Any]]:
        """Retorna lista de eventos em memória."""
        return self.scheduler.events if hasattr(self.scheduler, 'events') else []

    @pyqtSlot(result=list)
    def get_daily_queue(self) -> List[Dict[str, Any]]:
        """Retorna apenas os eventos da PRÓXIMA HORA (janela de 60 min)."""
        now = datetime.now()
        now_str = now.strftime("%H:%M:%S")
        limit_str = (now + timedelta(hours=1)).strftime("%H:%M:%S")

        full_queue = self.scheduler.daily_queue_full if hasattr(self.scheduler, 'daily_queue_full') else []

        # Se o limite for menor que o agora (virada de dia), mostramos até o fim do dia atual
        if limit_str < now_str:
            limit_str = "23:59:59"

        return [e for e in full_queue if now_str <= e.get("trigger_time", "00:00:00") <= limit_str]

    # ═══════════════════════════════════════════════════════════════════════════
    # MANIPULAÇÃO DE EVENTOS
    # ═══════════════════════════════════════════════════════════════════════════

    @pyqtSlot('QVariant')
    def add_event(self, data):
        """Adiciona um novo evento."""
        if hasattr(data, 'toVariant'):
            data = data.toVariant()
        self.scheduler.add_event(data)
        self.eventsChanged.emit()

    @pyqtSlot(int, 'QVariant')
    def update_event(self, index: int, data):
        """Atualiza um evento existente."""
        if hasattr(data, 'toVariant'):
            data = data.toVariant()
        self.scheduler.update_event(index, data)
        self.eventsChanged.emit()

    @pyqtSlot(int)
    def remove_event(self, index: int):
        """Remove um evento."""
        self.scheduler.remove_event(index)
        self.eventsChanged.emit()

    @pyqtSlot(int)
    def toggle_event(self, index: int):
        """Alterna o estado de um evento (ativado/desativado)."""
        self.scheduler.toggle_event(index)
        self.eventsChanged.emit()
