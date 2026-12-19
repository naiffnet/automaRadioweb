"""
=====================================================================
NOME DO MÓDULO : scheduler/services/monitor.py
DESCRIÇÃO      : Loop de relógio do agendador.
                 Monitora a fila diária e emite um sinal quando
                 um evento chega no seu horário.
VERSÃO         : 1.0.0
=====================================================================

Responsabilidade única:
    - Rodar em thread daemon
    - Verificar a fila diária a cada 500ms
    - Emitir o sinal event_triggered quando o horário bate
    - Detectar virada de dia (Midnight Roll)
    - Processar eventos imediatos (flag is_immediate)

NÃO sabe nada sobre:
    - Como executar as ações (→ EventDispatcher)
    - Como persistir eventos (→ EventStore)
"""

from __future__ import annotations

import threading
import time
from datetime import datetime
from typing import TYPE_CHECKING, Callable, Optional

from src.utils.audio_utils import safe_log

if TYPE_CHECKING:
    from .event_store import EventStore


class SchedulerMonitor:
    """
    Monitor de horários do agendador.

    Roda em thread daemon. Quando um evento da fila diária tem seu
    horário de disparo atingido, chama os callbacks registrados.

    Uso:
        monitor = SchedulerMonitor(store)
        monitor.on_event(dispatcher.dispatch)
        monitor.on_event(module.eventTriggered.emit)
        monitor.start()
        # ...
        monitor.stop()
    """

    def __init__(self, store: "EventStore", tick_ms: float = 500):
        """
        Args:
            store:    EventStore com a fila diária e lista de eventos.
            tick_ms:  Intervalo do loop de monitoramento em milissegundos.
        """
        self._store = store
        self._tick = tick_ms / 1000.0
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._callbacks: list[Callable] = []
        self._last_executed: dict[str, str] = {}  # event_key → exec_key (anti double-fire)
        self._loop_count: int = 0

    # ── Ciclo de vida ────────────────────────────────────────────────────────

    def start(self) -> None:
        """Inicia o loop de monitoramento em thread daemon."""
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(
            target=self._loop,
            daemon=True,
            name="scheduler-monitor"
        )
        self._thread.start()
        safe_log("[SchedulerMonitor] Loop de monitoramento iniciado.")

    def stop(self) -> None:
        """Para o loop de monitoramento."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=2.0)
        safe_log("[SchedulerMonitor] Loop de monitoramento parado.")

    def on_event(self, callback: Callable) -> None:
        """
        Registra um callback que será chamado quando um evento disparar.

        Args:
            callback: Função que recebe um dict de evento como argumento.
                      Exemplo: dispatcher.dispatch ou signal.emit
        """
        if callback not in self._callbacks:
            self._callbacks.append(callback)

    # ── Loop principal ────────────────────────────────────────────────────────

    def _loop(self) -> None:
        """Loop interno. Roda a cada tick_ms milissegundos."""
        while self._running:
            try:
                self._tick_once()
            except Exception as e:
                safe_log(f"[SchedulerMonitor] Erro no loop: {e}")
            time.sleep(self._tick)

    def _tick_once(self) -> None:
        """Uma iteração do loop de monitoramento."""
        now = datetime.now()
        current_date = now.strftime("%Y-%m-%d")
        current_time = now.strftime("%H:%M:%S")

        # 1. Midnight Roll — regenera a fila ao virar o dia
        if current_date != self._store.last_date:
            safe_log(f"[SchedulerMonitor] Virada de dia → regenerando fila para {current_date}")
            self._store.rebuild_daily_queue()

        # 2. Eventos Imediatos (flag is_immediate)
        for event in self._store.events:
            if event.get("is_immediate"):
                safe_log(f"[SchedulerMonitor] DISPARO IMEDIATO: {event.get('name')}")
                event["is_immediate"] = False
                self._store.save()
                self._fire(event)

        # 3. Processar fila diária (otimizado: apenas o primeiro item)
        while True:
            next_ev = self._store.peek_next()
            if next_ev is None:
                break

            trigger_t = next_ev.get("trigger_time", "")
            if current_time < trigger_t:
                break  # Fila está ordenada — nada mais para disparar

            # Horário atingido — remove e dispara
            self._store.pop_next()

            event_id = next_ev.get("id") or next_ev.get("name", "unnamed")
            trigger_min = trigger_t[:5]  # "HH:MM"
            exec_key = f"{event_id}_{current_date}_{trigger_min}"

            if self._last_executed.get(event_id) != exec_key:
                self._last_executed[event_id] = exec_key
                safe_log(f"[SchedulerMonitor] DISPARANDO: '{event_id}' para as {trigger_t}")
                self._fire(next_ev)

        # 4. Heartbeat a cada ~15 segundos
        self._loop_count += 1
        if self._loop_count >= 30:
            self._loop_count = 0
            pending = len(self._store.daily_queue)
            safe_log(f"[SchedulerMonitor] Heartbeat: {current_time} | {pending} eventos pendentes")

    def _fire(self, event: dict) -> None:
        """Chama todos os callbacks registrados com o evento disparado."""
        for callback in self._callbacks:
            try:
                callback(event)
            except Exception as e:
                safe_log(f"[SchedulerMonitor] Erro ao chamar callback: {e}")
