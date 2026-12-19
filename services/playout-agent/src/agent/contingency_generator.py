"""
═══════════════════════════════════════════════════════════════════════════════
        CONTINGENCY GENERATOR — Gerador Local Offline (P3-6 / C6)
═══════════════════════════════════════════════════════════════════════════════

Quando a API RadioHub não responde por mais de `offline_threshold_min`,
gera um DailyLog local a partir da biblioteca indexada respeitando:
- Rotação por categoria (ex.: A, B, C, JINGLE)
- Separação mínima de artista (em minutos)
- Separação mínima de título (em minutos)
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from src.spec.log_model import DailyLog, LogItem, LogItemType


@dataclass
class SeparationRules:
    artist_separation_min: float = 60.0
    title_separation_min: float = 180.0
    category_pattern: List[str] = field(default_factory=lambda: ["A", "B", "A", "C", "JINGLE"])


class ContingencyLogGenerator:
    """Gera grade de contingência offline sem repetir artista/título na janela configurada."""

    def __init__(
        self,
        rules: Optional[SeparationRules] = None,
        offline_threshold_min: float = 15.0,
        seed: Optional[int] = None,
    ) -> None:
        self.rules = rules or SeparationRules()
        self.offline_threshold_min = float(offline_threshold_min)
        self._rng = random.Random(seed)

    def should_activate(self, minutes_since_last_api_sync: float) -> bool:
        return minutes_since_last_api_sync >= self.offline_threshold_min

    def generate(
        self,
        tracks: List[Dict[str, Any]],
        hours: float = 3.0,
        log_date: str = "",
        station_id: str = "default",
        start_time_sec: float = 0.0,
    ) -> DailyLog:
        """Gera `hours` horas de programação respeitando separação de artista e título."""
        target_sec = max(60.0, float(hours) * 3600.0)
        cursor = float(start_time_sec)
        end_sec = cursor + target_sec

        # Agrupa faixas por categoria (fallback para "MUSIC" ou pool geral)
        by_cat: Dict[str, List[Dict[str, Any]]] = {}
        for t in tracks:
            cat = str(t.get("category") or "MUSIC").upper()
            by_cat.setdefault(cat, []).append(t)

        last_artist_play: Dict[str, float] = {}
        last_title_play: Dict[str, float] = {}
        items: List[LogItem] = []

        pattern = self.rules.category_pattern or ["MUSIC"]
        slot_idx = 0

        while cursor < end_sec and tracks:
            desired_cat = pattern[slot_idx % len(pattern)].upper()
            slot_idx += 1

            pool = by_cat.get(desired_cat) or tracks
            chosen = self._pick_track(pool, cursor, last_artist_play, last_title_play, desired_cat)
            if chosen is None and pool is not tracks:
                chosen = self._pick_track(tracks, cursor, last_artist_play, last_title_play, desired_cat)
            if chosen is None:
                # Relaxa separação se biblioteca for muito pequena, escolhendo a mais antiga
                chosen = min(
                    pool,
                    key=lambda t: last_title_play.get(str(t.get("title") or "").lower(), -1e9),
                )

            dur = float(chosen.get("duration_sec") or chosen.get("duration") or 180.0)
            if dur <= 0:
                dur = 180.0

            artist = str(chosen.get("artist") or "").strip()
            title = str(chosen.get("title") or "").strip()
            cat = str(chosen.get("category") or desired_cat).upper()
            ltype = LogItemType.JINGLE if cat in ("JINGLE", "VINHETA") else LogItemType.MUSIC

            items.append(
                LogItem(
                    item_type=ltype,
                    title=title,
                    artist=artist,
                    path=str(chosen.get("path") or ""),
                    duration_sec=dur,
                    category=cat,
                    track_id=chosen.get("id"),
                    source="CONTINGENCY",
                    projected_start_sec=cursor,
                    projected_end_sec=cursor + dur,
                )
            )

            if artist and ltype == LogItemType.MUSIC:
                last_artist_play[artist.lower()] = cursor
            if title:
                last_title_play[title.lower()] = cursor

            cursor += dur

        return DailyLog(
            log_date=log_date,
            station_id=station_id,
            source="CONTINGENCY",
            items=items,
        )

    def _pick_track(
        self,
        pool: List[Dict[str, Any]],
        now_sec: float,
        last_artist: Dict[str, float],
        last_title: Dict[str, float],
        category: str,
    ) -> Optional[Dict[str, Any]]:
        is_jingle = category in ("JINGLE", "VINHETA")
        artist_sep = 0.0 if is_jingle else self.rules.artist_separation_min * 60.0
        title_sep = 300.0 if is_jingle else self.rules.title_separation_min * 60.0

        eligible = []
        for t in pool:
            artist_key = str(t.get("artist") or "").strip().lower()
            title_key = str(t.get("title") or "").strip().lower()
            if artist_key and artist_sep > 0:
                prev_a = last_artist.get(artist_key)
                if prev_a is not None and (now_sec - prev_a) < artist_sep:
                    continue
            if title_key and title_sep > 0:
                prev_t = last_title.get(title_key)
                if prev_t is not None and (now_sec - prev_t) < title_sep:
                    continue
            eligible.append(t)

        if not eligible:
            return None
        return self._rng.choice(eligible)
