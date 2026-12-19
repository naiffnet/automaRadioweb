"""
=====================================================================
NOME DO MÓDULO : modules/scheduler/module.py
DESCRIÇÃO      : Módulo de Agendamento — orquestra EventStore,
                 EventDispatcher e SchedulerMonitor.
VERSÃO         : 2.0.0
=====================================================================

Ciclo de vida (initialize → running → shutdown):

    initialize(context):
        1. Cria EventStore         (carrega data/events.json)
        2. Cria EventDispatcher    (recebe o AppContext)
        3. Cria SchedulerMonitor   (tick a cada 500ms)
        4. Conecta monitor → dispatcher e sinal Qt
        5. Inicia o monitor

    shutdown():
        1. Para o SchedulerMonitor
        2. EventStore/EventDispatcher são liberados pelo GC

Serviços expostos ao AppContext (get_services()):
    "scheduler.add_event"       → add_event(dict)
    "scheduler.remove_event"    → remove_event(event_id)
    "scheduler.update_event"    → update_event(index, dict)
    "scheduler.toggle_event"    → toggle_event(index)
    "scheduler.get_events"      → get_events() → List[Dict]
    "scheduler.get_daily_queue" → get_daily_queue() → List[Dict]
    "scheduler.get_queue_full"  → get_queue_full() → List[Dict]
    "scheduler.trigger_now"     → trigger_now(event_id)

Compatibilidade com o SchedulerService legado:
    Propriedade `scheduler_service` mantida para o Backend acessar.
    A remoção do legado será feita na Fase 2.0 (ver SPEC.md).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Callable, Dict, List, Optional

from PyQt6.QtCore import QObject, pyqtSignal

from src.utils.audio_utils import safe_log

if TYPE_CHECKING:
    from src.backend.context import AppContext

from .services import EventDispatcher, EventStore, SchedulerMonitor


class SchedulerModule(QObject):
    """
    Módulo de Agendamento de Eventos (Playout Automation).

    Implementa ModuleProtocol (src/spec/protocols.py).

    Responsabilidades:
        - Gerenciar eventos agendados (CRUD via EventStore)
        - Monitorar o relógio e disparar eventos no horário certo (SchedulerMonitor)
        - Executar as ações dos eventos via AppContext (EventDispatcher)
        - Expor serviços ao sistema via get_services()
    """

    # Sinais públicos do módulo
    eventTriggered = pyqtSignal(dict)   # Emitido quando um evento é disparado
    eventsUpdated = pyqtSignal()        # Emitido quando a lista de eventos muda

    def __init__(self, parent=None):
        super().__init__(parent)
        self._context: Optional[AppContext] = None
        self._store: Optional[EventStore] = None
        self._dispatcher: Optional[EventDispatcher] = None
        self._monitor: Optional[SchedulerMonitor] = None

    # ── ModuleProtocol ────────────────────────────────────────────────────────

    @property
    def name(self) -> str:
        return "scheduler"

    @property
    def version(self) -> str:
        return "2.0.0"

    def initialize(self, context: "AppContext") -> None:
        """
        Inicializa o módulo criando e conectando os 3 serviços.

        Args:
            context: AppContext do sistema.
        """
        self._context = context

        # Obtém referência ao backend legado (fallback durante transição)
        backend_ref = getattr(context, "backend", None)

        try:
            # 1. Persistência
            self._store = EventStore(data_path="data/events.json")

            # 2. Executor de ações
            self._dispatcher = EventDispatcher(context, backend_ref=backend_ref)

            # 3. Monitor de relógio
            self._monitor = SchedulerMonitor(self._store, tick_ms=500)

            # 4. Conecta monitor → callbacks
            self._monitor.on_event(self._dispatch_if_enabled)
            self._monitor.on_event(self._emit_event_triggered)

            # 5. Inicia o loop
            self._monitor.start()

            safe_log(f"[SchedulerModule v{self.version}] Inicializado com {len(self._store.events)} eventos.")

        except Exception as e:
            safe_log(f"[SchedulerModule] Erro ao inicializar: {e}")

    def shutdown(self) -> None:
        """Para o monitor de relógio e libera recursos."""
        if self._monitor:
            self._monitor.stop()
        self._store = None
        self._dispatcher = None
        self._monitor = None
        safe_log("[SchedulerModule] Encerrado.")

    def start(self) -> None:
        """Inicia o loop de monitoramento do scheduler para compatibilidade legada."""
        if self._monitor:
            self._monitor.start()

    def stop(self) -> None:
        """Para o loop de monitoramento do scheduler para compatibilidade legada."""
        if self._monitor:
            self._monitor.stop()

    def get_services(self) -> Dict[str, Callable]:
        """
        Serviços expostos ao AppContext.

        Todos os serviços verificam se o módulo está inicializado
        e retornam valores padrão seguros se não estiver.
        """
        return {
            "scheduler.add_event":       self.add_event,
            "scheduler.remove_event":    self.remove_event,
            "scheduler.update_event":    self.update_event,
            "scheduler.toggle_event":    self.toggle_event,
            "scheduler.get_events":      self.get_events,
            "scheduler.get_daily_queue": self.get_daily_queue,
            "scheduler.get_queue_full":  self.get_queue_full,
            "scheduler.trigger_now":     self.trigger_now,
            # Aliases para compatibilidade com o Backend legado
            "getEvents":         self.get_events,
            "getDailyQueue":     self.get_daily_queue,
            "getDailyQueueFull": self.get_queue_full,
        }

    # ── Interface Pública ─────────────────────────────────────────────────────

    def add_event(self, event: Dict[str, Any]) -> None:
        """Adiciona um novo evento e persiste em disco."""
        if self._store:
            self._store.add(event)
            self.eventsUpdated.emit()

    def remove_event(self, event_id: str | int) -> bool:
        """
        Remove evento por ID, nome ou índice.

        Args:
            event_id: ID do evento (str), nome (str) ou índice na lista (int).

        Returns:
            True se o evento foi encontrado e removido.
        """
        if self._store:
            if isinstance(event_id, int):
                result = self._store.remove(event_id)
            else:
                result = self._store.remove_by_id(event_id)
            if result:
                self.eventsUpdated.emit()
            return result
        return False

    def remove_event_by_index(self, index: int) -> bool:
        """Remove evento por índice na lista."""
        if self._store:
            result = self._store.remove(index)
            if result:
                self.eventsUpdated.emit()
            return result
        return False

    def update_event(self, index: int, data: Dict[str, Any]) -> bool:
        """
        Atualiza campos de um evento existente.

        Args:
            index: Índice do evento na lista.
            data:  Dict com os campos a atualizar (merge parcial).
        """
        if self._store:
            result = self._store.update(index, data)
            if result:
                self.eventsUpdated.emit()
            return result
        return False

    def toggle_event(self, index: int) -> bool:
        """Alterna o estado enabled/disabled de um evento."""
        if self._store:
            result = self._store.toggle(index)
            if result:
                self.eventsUpdated.emit()
            return result
        return False

    def get_events(self) -> List[Dict[str, Any]]:
        """Retorna todos os eventos cadastrados."""
        if self._store:
            return self._store.get_all()
        return []

    def get_daily_queue(self) -> List[Dict[str, Any]]:
        """
        Retorna os eventos pendentes para hoje (futuros).
        Usado pelo monitor interno.
        """
        if self._store:
            return list(self._store.daily_queue)
        return []

    def get_queue_full(self) -> List[Dict[str, Any]]:
        """
        Retorna todos os eventos de hoje (passados e futuros).
        Usado pela UI para exibição completa do dia.
        """
        if self._store:
            return list(self._store.daily_queue_full)
        return []

    def trigger_now(self, event_id: str) -> bool:
        """
        Dispara um evento imediatamente (ignora o horário agendado).

        Útil para testar eventos ou forçar execução manual.

        Args:
            event_id: Valor do campo 'id' ou 'name' do evento.

        Returns:
            True se o evento foi encontrado e disparado.
        """
        if not self._store or not self._dispatcher:
            return False

        for event in self._store.events:
            if event.get("id") == event_id or event.get("name") == event_id:
                safe_log(f"[SchedulerModule] trigger_now: '{event_id}'")
                self._dispatcher.dispatch(event)
                return True

        safe_log(f"[SchedulerModule] trigger_now: evento '{event_id}' não encontrado")
        return False

    def reload_events(self) -> None:
        """Recarrega os eventos do disco (útil após edição externa do JSON)."""
        if self._store:
            self._store.load()
            self.eventsUpdated.emit()

    # ── Propriedades de compatibilidade (Backend legado) ──────────────────────

    @property
    def events(self) -> List[Dict]:
        """Acesso direto à lista de eventos (compatibilidade com Backend legado)."""
        return self.get_events()

    @property
    def daily_queue_full(self) -> List[Dict]:
        """Acesso direto à fila completa (compatibilidade com Backend legado)."""
        return self.get_queue_full()

    @property
    def scheduler_service(self) -> Optional["SchedulerModule"]:
        """
        Retorna self para compatibilidade com código que acessa
        `module.scheduler_service.*` (padrão legado do backend).
        """
        return self

    # Aliases de compatibilidade para métodos legados
    def getEventsForUI(self) -> List[Dict]:
        return self.get_events()

    def getDailyQueue(self) -> List[Dict]:
        return self.get_daily_queue()

    def get_daily_queue_full(self) -> List[Dict]:
        return self.get_queue_full()

    def removeEvent(self, event_id: str) -> bool:
        return self.remove_event(event_id)

    # ── Internos ──────────────────────────────────────────────────────────────

    def _dispatch_if_enabled(self, event: Dict) -> None:
        """Botão AGENDA desligado = eventos pelo relógio não entram (o "disparar agora" manual continua)."""
        get = self._context.get_service("settings.get") if self._context else None
        if get and get("schedulerEnabled", True) is False:
            safe_log(f"[SchedulerModule] AGENDA desligada: evento '{event.get('name', '?')}' ignorado")
            return
        self._dispatcher.dispatch(event)

    def _emit_event_triggered(self, event: Dict) -> None:
        """Emite o sinal Qt eventTriggered de forma thread-safe."""
        try:
            self.eventTriggered.emit(event)
        except Exception as e:
            safe_log(f"[SchedulerModule] Erro ao emitir sinal: {e}")
