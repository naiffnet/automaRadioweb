"""
=====================================================================
NOME DO MÓDULO : scheduler/services/event_store.py
DESCRIÇÃO      : Persistência de eventos de agendamento.
                 Responsabilidade única: leitura e escrita em
                 data/events.json. NÃO executa ações nem sabe
                 sobre horários.
VERSÃO         : 1.0.0
=====================================================================
"""

from __future__ import annotations

import json
import os
from datetime import datetime
from typing import Dict, List, Optional, Tuple

from src.utils.audio_utils import safe_log


class EventStore:
    """
    Camada de persistência dos eventos de agendamento.

    Lê e grava eventos em ``data/events.json``.
    Também gera a fila diária (daily_queue) otimizada para o monitor.

    Responsabilidade única:
        - Carregar / salvar eventos no disco
        - Ordenar eventos por horário
        - Gerar a fila plana de ocorrências para o dia corrente

    NÃO sabe nada sobre:
        - Execução de ações de áudio
        - Loop de monitoramento de clock
        - Sinais Qt
    """

    def __init__(self, data_path: str = "data/events.json"):
        self.data_path = data_path
        self.events: List[Dict] = []
        self.daily_queue: List[Dict] = []
        self.daily_queue_full: List[Dict] = []
        self._last_date: str = ""
        self.load()

    # ── Persistência ──────────────────────────────────────────────────────────

    def load(self) -> None:
        """Carrega eventos do arquivo JSON. Idempotente — seguro chamar N vezes."""
        try:
            if os.path.exists(self.data_path):
                with open(self.data_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.events = data.get("events", [])
                    safe_log(f"[EventStore] {len(self.events)} eventos carregados.")
            else:
                self.events = []
        except Exception as e:
            safe_log(f"[EventStore] Erro ao carregar eventos: {e}")
            self.events = []

        self._sort()
        self.rebuild_daily_queue()

    def save(self) -> None:
        """Salva a lista de eventos atual no arquivo JSON."""
        try:
            os.makedirs(os.path.dirname(self.data_path), exist_ok=True)
            with open(self.data_path, "w", encoding="utf-8") as f:
                json.dump({"events": self.events}, f, indent=2, ensure_ascii=False)
        except Exception as e:
            safe_log(f"[EventStore] Erro ao salvar eventos: {e}")

    # ── CRUD ──────────────────────────────────────────────────────────────────

    def add(self, event: Dict) -> None:
        """Adiciona um novo evento e persiste."""
        if "enabled" not in event:
            event["enabled"] = True
        self.events.append(event)
        self._sort()
        self.rebuild_daily_queue()
        self.save()

    def remove(self, index: int) -> bool:
        """Remove evento por índice. Retorna True se bem-sucedido."""
        if 0 <= index < len(self.events):
            self.events.pop(index)
            self.rebuild_daily_queue()
            self.save()
            return True
        return False

    def remove_by_id(self, event_id: str) -> bool:
        """Remove evento por ID. Retorna True se bem-sucedido."""
        for i, ev in enumerate(self.events):
            if ev.get("id") == event_id or ev.get("name") == event_id:
                return self.remove(i)
        return False

    def update(self, index: int, data: Dict) -> bool:
        """Atualiza campos de um evento por índice. Retorna True se bem-sucedido."""
        if 0 <= index < len(self.events):
            self.events[index].update(data)
            self._sort()
            self.rebuild_daily_queue()
            self.save()
            return True
        return False

    def toggle(self, index: int) -> bool:
        """Alterna o estado enabled/disabled de um evento."""
        if 0 <= index < len(self.events):
            ev = self.events[index]
            ev["enabled"] = not ev.get("enabled", True)
            self.rebuild_daily_queue()
            self.save()
            return True
        return False

    def get_all(self) -> List[Dict]:
        """Retorna todos os eventos (cópia superficial)."""
        return list(self.events)

    # ── Geração da Fila Diária ────────────────────────────────────────────────

    def rebuild_daily_queue(self) -> None:
        """
        Reconstrói as filas diárias:
            - ``daily_queue``      → apenas eventos futuros (para o monitor)
            - ``daily_queue_full`` → todos do dia (para exibição na UI)

        Algoritmo O(N·M) onde N=eventos e M=horários por evento.
        Considera filtros de data, dia da semana e enabled flag.
        """
        now = datetime.now()
        current_date = now.strftime("%Y-%m-%d")
        current_weekday = now.weekday()
        current_time = now.strftime("%H:%M:%S")
        self._last_date = current_date

        new_queue: List[Dict] = []

        for event in self.events:
            event_name = event.get("name", "Sem Nome")

            # Filtro: desativado
            if not event.get("enabled", True):
                continue

            # Filtro: data de início futura
            start_date = event.get("start_date")
            if start_date and current_date < start_date:
                continue

            # Filtro: expirado
            if event.get("has_expiry"):
                expiry = event.get("expiry_date")
                if expiry and current_date > expiry:
                    continue

            # Filtro: dia da semana
            weekdays = event.get("weekdays", [0, 1, 2, 3, 4, 5, 6])
            if current_weekday not in weekdays:
                continue

            # Explode os horários em ocorrências individuais
            times: List[str] = event.get("times", [])
            if not times and "time" in event:
                times = [event["time"]]

            for t in times:
                occurrence = event.copy()
                occurrence["trigger_time"] = t
                occurrence["trigger_date"] = current_date
                occurrence["status"] = "Reproduzido" if t < current_time else "Pendente"
                new_queue.append(occurrence)

        # Fila completa ordenada (para UI)
        self.daily_queue_full = sorted(new_queue, key=lambda x: x["trigger_time"])

        # Fila de execução: apenas futuros (para o SchedulerMonitor)
        self.daily_queue = [
            e for e in self.daily_queue_full
            if e["trigger_time"] >= current_time
        ]

        safe_log(
            f"[EventStore] Fila diária: {len(self.daily_queue)} pendentes | "
            f"{len(self.daily_queue_full)} total."
        )

    def pop_next(self) -> Optional[Dict]:
        """
        Remove e retorna o próximo evento da fila de execução.
        Retorna None se a fila estiver vazia.
        """
        if self.daily_queue:
            return self.daily_queue.pop(0)
        return None

    def peek_next(self) -> Optional[Dict]:
        """Retorna o próximo evento sem removê-lo."""
        if self.daily_queue:
            return self.daily_queue[0]
        return None

    # ── Internos ──────────────────────────────────────────────────────────────

    def _sort(self) -> None:
        """Ordena a lista de eventos pelo primeiro horário do dia."""
        def get_first_time(ev: Dict) -> str:
            times = ev.get("times", [])
            if not times and "time" in ev:
                times = [ev["time"]]
            if not times:
                return "99:99:99"
            try:
                return sorted(times)[0]
            except Exception:
                return "99:99:99"

        self.events.sort(key=get_first_time)

    @property
    def last_date(self) -> str:
        """Data para a qual a fila atual foi gerada (YYYY-MM-DD)."""
        return self._last_date
