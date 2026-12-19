"""
═══════════════════════════════════════════════════════════════════════════════
        SCHEDULE TO LOG — Boletins de Notícias e Clima no Log (P3-7 / F6)
═══════════════════════════════════════════════════════════════════════════════

Transforma agendas salvas em configurações (`news_schedules`, `weather_schedules`)
em itens reais tipados (`LogItemType.NEWS` / `LogItemType.WEATHER`) com horário
fixo (soft ou hard) injetados no `DailyLog`.
"""

from __future__ import annotations

from typing import Any, Dict, List

from src.spec.log_model import DailyLog, LogItem, LogItemType, TimingMode


def _parse_hhmm(hhmm: str) -> float:
    parts = hhmm.strip().split(":")
    h = int(parts[0])
    m = int(parts[1]) if len(parts) > 1 else 0
    s = int(parts[2]) if len(parts) > 2 else 0
    return float(h * 3600 + m * 60 + s)


def build_bulletin_items(
    news_schedules: List[Dict[str, Any]],
    weather_schedules: List[Dict[str, Any]],
    weekday: int,
) -> List[LogItem]:
    """
    Gera itens de log de notícias e clima para o dia da semana (`weekday`: 0=Seg..6=Dom).
    Cada entrada de agenda aceita:
        {"time": "08:00", "enabled": True, "days": [0,1,2,3,4], "category": "geral",
         "duration_sec": 90, "hard": False, "city": "São Paulo"}
    """
    items: List[LogItem] = []

    for sched in news_schedules or []:
        if not sched.get("enabled", True):
            continue
        days = sched.get("days")
        if days is not None and weekday not in days:
            continue
        time_str = str(sched.get("time") or "").strip()
        if not time_str:
            continue
        sec = _parse_hhmm(time_str)
        cat = str(sched.get("category") or "geral")
        items.append(
            LogItem(
                item_type=LogItemType.NEWS,
                title=f"Boletim de Notícias ({cat}) - {time_str}",
                artist="Jornalismo",
                duration_sec=float(sched.get("duration_sec") or 90.0),
                category="NEWS",
                timing_mode=TimingMode.HARD_FIXED if sched.get("hard") else TimingMode.SOFT_FIXED,
                scheduled_time_sec=sec,
                source="NEWS_SCHEDULE",
                metadata={"bulletin_type": "news", "news_category": cat, "time": time_str},
            )
        )

    for sched in weather_schedules or []:
        if not sched.get("enabled", True):
            continue
        days = sched.get("days")
        if days is not None and weekday not in days:
            continue
        time_str = str(sched.get("time") or "").strip()
        if not time_str:
            continue
        sec = _parse_hhmm(time_str)
        city = str(sched.get("city") or "")
        items.append(
            LogItem(
                item_type=LogItemType.WEATHER,
                title=f"Previsão do Tempo ({city or 'Local'}) - {time_str}",
                artist="Meteorologia",
                duration_sec=float(sched.get("duration_sec") or 45.0),
                category="WEATHER",
                timing_mode=TimingMode.HARD_FIXED if sched.get("hard") else TimingMode.SOFT_FIXED,
                scheduled_time_sec=sec,
                source="WEATHER_SCHEDULE",
                metadata={"bulletin_type": "weather", "city": city, "time": time_str},
            )
        )

    items.sort(key=lambda i: i.scheduled_time_sec or 0.0)
    return items


def inject_bulletins_into_log(
    log: DailyLog,
    news_schedules: List[Dict[str, Any]],
    weather_schedules: List[Dict[str, Any]],
    weekday: int,
) -> DailyLog:
    """Insere boletins agendados na posição cronológica correta do DailyLog."""
    bulletins = build_bulletin_items(news_schedules, weather_schedules, weekday)
    if not bulletins:
        return log

    merged = list(log.items)
    for b in bulletins:
        target = b.scheduled_time_sec or 0.0
        insert_pos = len(merged)
        cursor = 0.0
        for idx, existing in enumerate(merged):
            est_start = existing.projected_start_sec if existing.projected_start_sec is not None else cursor
            if est_start >= target:
                insert_pos = idx
                break
            cursor = est_start + existing.effective_duration()
        merged.insert(insert_pos, b)

    log.items = merged
    return log
