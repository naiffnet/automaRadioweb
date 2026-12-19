"""
═══════════════════════════════════════════════════════════════════════════════
            TIMING ENGINE — Motor de Tempo e Back-Timing (P3-2 / C2, C3)
═══════════════════════════════════════════════════════════════════════════════

Calcula horários projetados para um DailyLog, garantindo:
- Hard Fixed Time: corta o item anterior exatamente no horário marcado (±1 s).
- Soft Fixed Time: inicia imediatamente após o término do item anterior se houver atraso.
- Back-Timing: preenche lacunas até o próximo horário fixo com fillers (ou
  encurta/remove itens descartáveis quando há excesso) sem sobreposição.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional

from src.spec.log_model import DailyLog, LogItem, LogItemType, TimingMode


@dataclass
class SimulationEvent:
    item_id: str
    title: str
    item_type: str
    timing_mode: str
    scheduled_time_sec: Optional[float]
    actual_start_sec: float
    actual_end_sec: float
    was_trimmed: bool = False


class TimingEngine:
    """Calcula projeções de horário, back-timing e executa simulação acelerada."""

    def __init__(self, fillers: Optional[List[LogItem]] = None, min_gap_for_filler_sec: float = 5.0) -> None:
        self._fillers = list(fillers or [])
        self._min_gap_for_filler_sec = float(min_gap_for_filler_sec)

    def project(self, log: DailyLog, start_time_sec: float = 0.0, apply_backtiming: bool = True) -> DailyLog:
        """
        Projeta horários de início/fim em todos os itens do log.
        Quando `apply_backtiming=True`, insere fillers antes de horários fixos
        caso falte tempo e encurta/descarta itens se ultrapassar um hard-start.
        """
        result_items: List[LogItem] = []
        cursor = float(start_time_sec)
        filler_idx = 0

        for idx, item in enumerate(log.items):
            item.trimmed_duration_sec = None

            if item.timing_mode == TimingMode.HARD_FIXED and item.scheduled_time_sec is not None:
                target = float(item.scheduled_time_sec)
                # 1) Se estamos adiantados, preencher lacuna com fillers (back-timing)
                if apply_backtiming and target - cursor >= self._min_gap_for_filler_sec and self._fillers:
                    while target - cursor >= self._min_gap_for_filler_sec:
                        gap = target - cursor
                        template = self._fillers[filler_idx % len(self._fillers)]
                        filler_idx += 1
                        dur = template.effective_duration() or gap
                        use_dur = min(dur, gap)
                        filler = LogItem(
                            item_type=LogItemType.FILLER,
                            title=template.title or "Filler",
                            artist=template.artist,
                            path=template.path,
                            duration_sec=dur,
                            category="FILLER",
                            source="BACK_TIMING",
                            projected_start_sec=cursor,
                            projected_end_sec=cursor + use_dur,
                            trimmed_duration_sec=use_dur if use_dur < dur else None,
                        )
                        result_items.append(filler)
                        cursor += use_dur
                        if gap - use_dur < self._min_gap_for_filler_sec:
                            break

                # 2) Se estamos atrasados (cursor > target), encurta/remove itens anteriores até caber
                if cursor > target and result_items:
                    overshoot = cursor - target
                    while overshoot > 0 and result_items:
                        prev = result_items[-1]
                        if prev.timing_mode == TimingMode.HARD_FIXED:
                            # Nunca corta outro hard-start anterior
                            break
                        prev_start = prev.projected_start_sec or 0.0
                        if prev.droppable and prev_start >= target:
                            result_items.pop()
                            cursor = prev_start
                            overshoot = cursor - target
                        elif prev_start >= target:
                            # Item inteiro ficou após o hard start: remove
                            result_items.pop()
                            cursor = prev_start
                            overshoot = cursor - target
                        else:
                            # Encurta o item anterior exatamente até `target`
                            new_dur = max(0.0, target - prev_start)
                            prev.trimmed_duration_sec = new_dur
                            prev.projected_end_sec = target
                            cursor = target
                            overshoot = 0.0

                # Garante que o hard-start começa exatamente no alvo (ou no cursor se houve outro hard-start colado)
                if cursor < target:
                    cursor = target
                item.projected_start_sec = cursor
                dur = item.effective_duration()
                item.projected_end_sec = cursor + dur
                result_items.append(item)
                cursor = item.projected_end_sec
                continue

            if item.timing_mode == TimingMode.SOFT_FIXED and item.scheduled_time_sec is not None:
                target = float(item.scheduled_time_sec)
                # Soft fixed: se estamos adiantados, preenche até o alvo; se estamos atrasados, espera o anterior terminar
                if apply_backtiming and target - cursor >= self._min_gap_for_filler_sec and self._fillers:
                    while target - cursor >= self._min_gap_for_filler_sec:
                        gap = target - cursor
                        template = self._fillers[filler_idx % len(self._fillers)]
                        filler_idx += 1
                        dur = template.effective_duration() or gap
                        use_dur = min(dur, gap)
                        filler = LogItem(
                            item_type=LogItemType.FILLER,
                            title=template.title or "Filler",
                            artist=template.artist,
                            path=template.path,
                            duration_sec=dur,
                            category="FILLER",
                            source="BACK_TIMING",
                            projected_start_sec=cursor,
                            projected_end_sec=cursor + use_dur,
                            trimmed_duration_sec=use_dur if use_dur < dur else None,
                        )
                        result_items.append(filler)
                        cursor += use_dur
                start = max(cursor, target)
                item.projected_start_sec = start
                dur = item.effective_duration()
                item.projected_end_sec = start + dur
                result_items.append(item)
                cursor = item.projected_end_sec
                continue

            # Item normal sequencial
            item.projected_start_sec = cursor
            dur = item.effective_duration()
            item.projected_end_sec = cursor + dur
            result_items.append(item)
            cursor = item.projected_end_sec

        log.items = result_items
        return log

    def simulate_day(self, log: DailyLog, start_time_sec: float = 0.0) -> List[SimulationEvent]:
        """Simula a execução de 24h acelerada e retorna a linha do tempo real de eventos."""
        projected = self.project(log, start_time_sec=start_time_sec, apply_backtiming=True)
        events: List[SimulationEvent] = []
        for item in projected.items:
            events.append(
                SimulationEvent(
                    item_id=item.id,
                    title=item.title,
                    item_type=item.item_type.value,
                    timing_mode=item.timing_mode.value,
                    scheduled_time_sec=item.scheduled_time_sec,
                    actual_start_sec=float(item.projected_start_sec or 0.0),
                    actual_end_sec=float(item.projected_end_sec or 0.0),
                    was_trimmed=item.trimmed_duration_sec is not None,
                )
            )
        return events
