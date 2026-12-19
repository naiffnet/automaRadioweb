"""
Station imaging rules (P2-6, docs/PLANO_PLAYOUT_PROFISSIONAL.md).

Decides when a jingle (vinheta, between songs) or a station ID (carimbo, over
the start of a song) is due, instead of "every song":

  * every N songs and/or every M minutes (whichever comes first; 0 disables);
  * a minimum gap in minutes, so two rules never stack imaging back to back;
  * active hour bands ("06-10,17-20"; empty = all day);
  * only before/over songs of given categories (default: musica).

Also rotates the files of the imaging folder so the same element is not
repeated before the others have played.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from datetime import datetime
from typing import Iterable, List, Optional, Sequence, Set


def parse_hour_bands(text: str) -> List[tuple]:
    """'06-10, 17-20' -> [(6, 10), (17, 20)]; a band may wrap midnight ('22-02')."""
    bands = []
    for part in (text or "").replace(";", ",").split(","):
        part = part.strip()
        if not part:
            continue
        try:
            start, end = (int(x) for x in part.split("-", 1))
        except ValueError:
            continue
        if 0 <= start <= 24 and 0 <= end <= 24 and start != end:
            bands.append((start, end))
    return bands


def in_bands(hour: int, bands: Sequence[tuple]) -> bool:
    if not bands:
        return True
    for start, end in bands:
        if (start < end and start <= hour < end) or (start > end and (hour >= start or hour < end)):
            return True
    return False


@dataclass
class ImagingRule:
    every_songs: int = 1          # 0 = ignore the song counter
    every_minutes: float = 0.0    # 0 = ignore the clock
    min_gap_minutes: float = 0.0
    hour_bands: List[tuple] = field(default_factory=list)
    categories: Set[str] = field(default_factory=lambda: {"musica"})

    songs_since: int = 0
    last_at: Optional[datetime] = None

    @classmethod
    def from_settings(cls, get, prefix: str) -> "ImagingRule":
        """Reads <prefix>EveryNSongs, <prefix>EveryMinutes, <prefix>MinGapMinutes, <prefix>Hours, <prefix>Categories."""
        cats = get(f"{prefix}Categories", "musica")
        if isinstance(cats, str):
            cats = [c.strip() for c in cats.split(",")]
        return cls(
            every_songs=max(0, int(get(f"{prefix}EveryNSongs", 1) or 0)),
            every_minutes=max(0.0, float(get(f"{prefix}EveryMinutes", 0) or 0)),
            min_gap_minutes=max(0.0, float(get(f"{prefix}MinGapMinutes", 0) or 0)),
            hour_bands=parse_hour_bands(get(f"{prefix}Hours", "") or ""),
            categories={c for c in cats if c} or {"musica"},
        )

    def song_finished(self, category: str) -> None:
        if category in self.categories:
            self.songs_since += 1

    def is_due(self, now: datetime, next_category: str = "musica") -> bool:
        if next_category not in self.categories or not in_bands(now.hour, self.hour_bands):
            return False
        minutes = None if self.last_at is None else (now - self.last_at).total_seconds() / 60.0
        if minutes is not None and minutes < self.min_gap_minutes:
            return False
        by_songs = self.every_songs > 0 and self.songs_since >= self.every_songs
        by_clock = self.every_minutes > 0 and (minutes is None or minutes >= self.every_minutes)
        return by_songs or by_clock

    def played(self, now: datetime) -> None:
        self.songs_since = 0
        self.last_at = now


class Rotation:
    """Picks files so none repeats before every other one has played (shuffled order)."""

    def __init__(self, rng: Optional[random.Random] = None):
        self._rng = rng or random.Random()
        self._queue: List[str] = []
        self._last: Optional[str] = None

    def pick(self, files: Iterable[str]) -> Optional[str]:
        files = sorted(set(files))
        if not files:
            return None
        self._queue = [f for f in self._queue if f in files]
        if not self._queue:
            self._queue = files[:]
            self._rng.shuffle(self._queue)
            if len(self._queue) > 1 and self._queue[0] == self._last:
                self._queue.append(self._queue.pop(0))  # no back-to-back repeat across cycles
        self._last = self._queue.pop(0)
        return self._last
