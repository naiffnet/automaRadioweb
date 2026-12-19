"""
═══════════════════════════════════════════════════════════════════════════════
                VOZ DO BRASIL — Conformidade Legal (P3-8 / L2)
═══════════════════════════════════════════════════════════════════════════════

Implementa o modelo de evento obrigatório "A Voz do Brasil" (Lei 4.117/1962,
Lei 13.644/2018 e Decreto 10.456/2020):
- Padrão: segunda a sexta, hard start às 19:00, duração 60 min (3600 s).
- Fonte configurável: stream oficial EBC/Agência Brasil ou entrada de linha/satélite.
- Calendário de flexibilização editável (por data `YYYY-MM-DD`):
    - Pode alterar o horário de início (dentro da janela 19h–21h ou especial)
    - Pode marcar dispensa legal (`dispensed: True`, ex.: feriado nacional ou
      sessão especial autorizada pelo MCom).
"""

from __future__ import annotations

import datetime
from dataclasses import dataclass, field
from typing import Dict, Optional

from src.spec.log_model import DailyLog, LogItem, LogItemType, TimingMode

DEFAULT_VOZ_STREAM_URL = "https://radios.ebc.com.br/voz-do-brasil"


@dataclass
class FlexibilizationRule:
    """Regra de flexibilização/dispensa para uma data específica (Decreto 10.456/2020)."""
    date: str  # YYYY-MM-DD
    start_time: Optional[str] = None  # "HH:MM" (ex.: "20:00", "21:00")
    dispensed: bool = False
    reason: str = ""


@dataclass
class VozDoBrasilConfig:
    enabled: bool = True
    default_start_time: str = "19:00"
    duration_sec: float = 3600.0
    source_type: str = "stream"  # "stream" ou "line_in"
    source_uri: str = DEFAULT_VOZ_STREAM_URL
    weekdays: tuple = (0, 1, 2, 3, 4)  # Seg–Sex (datetime.weekday())
    calendar_overrides: Dict[str, FlexibilizationRule] = field(default_factory=dict)

    def set_override(self, rule: FlexibilizationRule) -> None:
        self.calendar_overrides[rule.date] = rule

    def remove_override(self, date_str: str) -> None:
        self.calendar_overrides.pop(date_str, None)


class VozDoBrasilScheduler:
    """Resolve se/quando a Voz do Brasil vai ao ar e injeta hard start no log."""

    def __init__(self, config: Optional[VozDoBrasilConfig] = None) -> None:
        self.config = config or VozDoBrasilConfig()

    def build_item_for_date(self, date_str: str) -> Optional[LogItem]:
        if not self.config.enabled:
            return None

        dt = datetime.date.fromisoformat(date_str)
        override = self.config.calendar_overrides.get(date_str)

        if override is not None:
            if override.dispensed:
                return None
            start_hhmm = override.start_time or self.config.default_start_time
        else:
            if dt.weekday() not in self.config.weekdays:
                return None
            start_hhmm = self.config.default_start_time

        h, m = [int(p) for p in start_hhmm.split(":")[:2]]
        start_sec = float(h * 3600 + m * 60)

        return LogItem(
            item_type=LogItemType.VOZ_DO_BRASIL,
            title="A Voz do Brasil",
            artist="EBC / Governo Federal",
            path=self.config.source_uri,
            duration_sec=float(self.config.duration_sec),
            category="VOZ_DO_BRASIL",
            timing_mode=TimingMode.HARD_FIXED,
            scheduled_time_sec=start_sec,
            source="VOZ_DO_BRASIL",
            metadata={
                "legal_obligation": True,
                "source_type": self.config.source_type,
                "source_uri": self.config.source_uri,
                "start_time": start_hhmm,
                "override_reason": override.reason if override else "",
            },
        )

    def inject_into_log(self, log: DailyLog) -> DailyLog:
        item = self.build_item_for_date(log.log_date)
        if item is None:
            return log

        target = item.scheduled_time_sec or 0.0
        merged = list(log.items)
        insert_pos = len(merged)
        cursor = 0.0
        for idx, existing in enumerate(merged):
            est = existing.projected_start_sec if existing.projected_start_sec is not None else cursor
            if est >= target:
                insert_pos = idx
                break
            cursor = est + existing.effective_duration()
        merged.insert(insert_pos, item)
        log.items = merged
        return log
