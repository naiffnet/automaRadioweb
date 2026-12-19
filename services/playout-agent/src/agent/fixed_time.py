"""
═══════════════════════════════════════════════════════════════════════════════
        FIXED TIME — Horário fixo na playlist ao vivo (P3-2 / C2)
═══════════════════════════════════════════════════════════════════════════════

Regras puras (sem Qt) usadas pelo Backend:

- Um item com horário fixo (``timing_mode`` ``hard``/``soft`` +
  ``scheduled_time_sec``) sai da sequência normal: ele nunca toca antes da hora.
- ``hard``: no horário, corta o que está no ar e entra.
- ``soft``: no horário, fica pendente e entra quando o item no ar terminar.
- Cada item dispara no máximo uma vez por dia (``fired_date``).
- ``project_playlist_times`` calcula os horários previstos da lista usando o
  ``TimingEngine`` (inclui o corte do item interrompido por um hard start).
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from src.spec.log_model import DailyLog, LogItem, TimingMode

DAY_SEC = 86400
HARD_WINDOW_SEC = 30.0  # hard start still fires up to 30 s late (e.g. app was busy)
SOFT_WINDOW_SEC = 1800.0  # soft start becomes pending up to 30 min after its time
FIXED_MODES = ("hard", "soft")


def parse_hhmmss(text: str) -> Optional[int]:
    """'12', '12:00' or '12:00:30' -> seconds since midnight; None when invalid."""
    parts = str(text or "").strip().split(":")
    if not parts or len(parts) > 3:
        return None
    try:
        nums = [int(p) for p in parts]
    except ValueError:
        return None
    while len(nums) < 3:
        nums.append(0)
    h, m, s = nums
    if not (0 <= h < 24 and 0 <= m < 60 and 0 <= s < 60):
        return None
    return h * 3600 + m * 60 + s


def format_hhmmss(sec: float) -> str:
    sec = int(sec) % DAY_SEC
    return f"{sec // 3600:02d}:{(sec % 3600) // 60:02d}:{sec % 60:02d}"


def seconds_of_day(now: datetime) -> float:
    return now.hour * 3600 + now.minute * 60 + now.second + now.microsecond / 1e6


def fixed_time_of(item: Any) -> Optional[Tuple[str, int]]:
    """(mode, seconds since midnight) for an item with a fixed time, else None."""
    if not isinstance(item, dict):
        return None
    mode = item.get("timing_mode")
    sec = item.get("scheduled_time_sec")
    if mode not in FIXED_MODES or sec is None:
        return None
    try:
        return mode, int(sec) % DAY_SEC
    except (TypeError, ValueError):
        return None


def is_fixed(item: Any) -> bool:
    return fixed_time_of(item) is not None


def set_fixed_time(item: Dict[str, Any], seconds: int, mode: str) -> None:
    if mode not in FIXED_MODES:
        raise ValueError(f"modo inválido: {mode}")
    item.setdefault("id", str(uuid.uuid4()))
    item["timing_mode"] = mode
    item["scheduled_time_sec"] = int(seconds) % DAY_SEC
    item.pop("fired_date", None)


def clear_fixed_time(item: Dict[str, Any]) -> None:
    for key in ("timing_mode", "scheduled_time_sec", "fired_date"):
        item.pop(key, None)


@dataclass
class DueItem:
    index: int
    item_id: str
    mode: str  # hard | soft


def due_items(items: Sequence[Any], now: datetime,
              hard_window: float = HARD_WINDOW_SEC,
              soft_window: float = SOFT_WINDOW_SEC) -> List[DueItem]:
    """Fixed items whose time has come and that have not fired today (in time order)."""
    today = now.date().isoformat()
    now_sec = seconds_of_day(now)
    due: List[Tuple[float, DueItem]] = []
    for idx, item in enumerate(items):
        ft = fixed_time_of(item)
        if not ft or item.get("fired_date") == today:
            continue
        mode, target = ft
        late = now_sec - target
        window = hard_window if mode == "hard" else soft_window
        if 0 <= late <= window:
            item.setdefault("id", str(uuid.uuid4()))
            due.append((target, DueItem(idx, str(item["id"]), mode)))
    due.sort(key=lambda pair: pair[0])
    return [d for _, d in due]


def mark_fired(item: Dict[str, Any], now: datetime) -> None:
    item["fired_date"] = now.date().isoformat()


def index_of_id(items: Sequence[Any], item_id: str) -> int:
    for idx, item in enumerate(items):
        if isinstance(item, dict) and str(item.get("id")) == item_id:
            return idx
    return -1


def project_playlist_times(
    items: Sequence[Any],
    durations: Sequence[float],
    current_index: int,
    anchor: Optional[int],
    remaining_sec: float,
    now: datetime,
    pending_ids: Iterable[str] = (),
    hard_window: float = HARD_WINDOW_SEC,
) -> Dict[int, Tuple[float, float]]:
    """
    Projected (start, end) offsets in seconds from ``now`` for each playlist row
    that will still play: the current item, the rest of the sequence and every
    fixed-time item (placed at its time, cutting or waiting as its mode says).
    """
    today = now.date().isoformat()
    now_sec = seconds_of_day(now)
    pending = set(pending_ids)
    n = len(items)
    row_of: Dict[str, int] = {}

    def make(row: int, dur: float, mode: TimingMode = TimingMode.NORMAL,
             target: Optional[float] = None) -> LogItem:
        li = LogItem(duration_sec=max(0.0, float(dur or 0.0)), timing_mode=mode,
                     scheduled_time_sec=target)
        row_of[li.id] = row
        return li

    sequence: List[LogItem] = []
    if 0 <= current_index < n:
        sequence.append(make(current_index, remaining_sec))
    base = anchor if anchor is not None else current_index
    for row in range(max(base, -1) + 1, n):
        if row != current_index and not is_fixed(items[row]):
            sequence.append(make(row, durations[row]))

    fixed: List[Tuple[float, LogItem]] = []
    for row, item in enumerate(items):
        ft = fixed_time_of(item)
        if not ft or row == current_index:
            continue
        mode, target = ft
        rel = target - now_sec
        if str(item.get("id")) in pending:
            rel = 0.0
        elif rel < 0:
            fired_today = item.get("fired_date") == today
            if not fired_today and mode == "hard" and rel >= -hard_window:
                rel = 0.0  # about to fire on the next tick
            else:
                rel += DAY_SEC  # next occurrence is tomorrow
        tm = TimingMode.HARD_FIXED if mode == "hard" else TimingMode.SOFT_FIXED
        fixed.append((rel, make(row, durations[row], tm, rel)))
    fixed.sort(key=lambda pair: pair[0])

    # Insert each fixed item after the sequence item during which its time falls
    merged: List[LogItem] = []
    cursor = 0.0
    fi = 0
    for li in sequence:
        start = cursor
        merged.append(li)
        cursor = start + li.duration_sec
        while fi < len(fixed) and fixed[fi][0] < cursor:
            rel, f = fixed[fi]
            fi += 1
            merged.append(f)
            begin = max(rel, start) if f.timing_mode == TimingMode.HARD_FIXED else cursor
            start = begin
            cursor = begin + f.duration_sec
    merged.extend(f for _, f in fixed[fi:])

    projected = _engine_project(merged)
    result: Dict[int, Tuple[float, float]] = {}
    for li in projected:
        row = row_of.get(li.id)
        if row is None or li.projected_start_sec is None:
            continue
        result[row] = (float(li.projected_start_sec), float(li.projected_end_sec or li.projected_start_sec))
    return result


def _engine_project(merged: List[LogItem]) -> List[LogItem]:
    from src.agent.timing_engine import TimingEngine

    log = DailyLog(log_date="", items=merged)
    return TimingEngine().project(log, start_time_sec=0.0, apply_backtiming=False).items
