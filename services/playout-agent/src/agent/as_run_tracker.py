"""
As-run tracker (P4-1): turns the playout's real "started"/"stopped" moments
into immutable rows of the local as-run ledger (``AsRunRecorder``).

It is plain Python (no Qt), so it can be unit tested and driven by the Backend:

* one **channel** per independent audio path: ``main`` (decks A/B), ``overlay``
  (carimbos, scheduled commercials), ``news`` (news TTS), ``cartridge:<slot>``;
* ``begin()`` opens an item on a channel (closing what was on it), ``end()``
  closes it, ``pause()``/``resume()`` keep paused time out of ``played_sec``;
* ``tick()`` closes channels whose ``is_active`` callback reports silence —
  the safety net for players that do not signal their own end (cartridges).

Nothing here invents data: duration comes from the file metadata (0 when
unknown) and played time from the wall clock between begin and end.
"""

from __future__ import annotations

import os
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Dict, Optional

from src.utils.audio_utils import safe_log

# Playout category (playlist/scheduler vocabulary) → as-run/API category
CATEGORY_MAP = {
    "musica": "MUSIC",
    "music": "MUSIC",
    "vinheta": "JINGLE",
    "vinhetas": "JINGLE",
    "carimbo": "SWEEPER",
    "comercial": "AD_SPOT",
    "spot": "AD_SPOT",
    "noticias": "NEWS",
    "news": "NEWS",
    "locucao": "VOICE",
    "locutor": "VOICE",
    "ia": "VOICE",
    "cartucho": "CARTRIDGE",
    "emergencia": "FALLBACK",
}

# Seconds a just-started player gets before tick() may consider it silent
START_GRACE_SEC = 3.0


def as_run_category(category: Optional[str]) -> str:
    if not category:
        return "OTHER"
    key = str(category).strip().lower()
    if key.upper() in CATEGORY_MAP.values():
        return key.upper()
    return CATEGORY_MAP.get(key, "OTHER")


@dataclass
class _OpenItem:
    path: str
    title: str
    artist: str
    category: str
    source: str
    duration_sec: int
    started_at: str
    started_mono: float
    paused_total: float = 0.0
    paused_since: Optional[float] = None
    is_active: Optional[Callable[[], bool]] = None
    extra: Dict[str, Any] = field(default_factory=dict)

    def played_sec(self, now_mono: float) -> int:
        paused = self.paused_total
        if self.paused_since is not None:
            paused += now_mono - self.paused_since
        return max(0, int(round(now_mono - self.started_mono - paused)))


class AsRunTracker:
    def __init__(
        self,
        recorder,
        metadata_fn: Optional[Callable[[str], Dict[str, Any]]] = None,
        clock: Callable[[], float] = time.monotonic,
        wall_clock: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
    ):
        self.recorder = recorder
        self._metadata_fn = metadata_fn
        self._clock = clock
        self._wall = wall_clock
        self._open: Dict[str, _OpenItem] = {}

    # ── public API ──────────────────────────────────────────────────────────
    def begin(
        self,
        channel: str,
        path: str,
        category: Optional[str],
        source: str = "AUTO_DJ",
        title: Optional[str] = None,
        artist: Optional[str] = None,
        duration_sec: Optional[int] = None,
        is_active: Optional[Callable[[], bool]] = None,
        **extra: Any,
    ) -> None:
        """Opens an item on ``channel``; whatever was there is closed as REPLACED."""
        try:
            if channel in self._open:
                self.end(channel, "REPLACED")
            meta = self._metadata(path) if (title is None or artist is None or duration_sec is None) else {}
            self._open[channel] = _OpenItem(
                path=path or "",
                title=title or meta.get("title") or os.path.basename(path or "") or "Desconhecido",
                artist=artist if artist is not None else (meta.get("artist") or "Unknown"),
                category=as_run_category(category),
                source=source,
                duration_sec=int(duration_sec if duration_sec is not None else (meta.get("duration") or 0)),
                started_at=self._wall().isoformat(),
                started_mono=self._clock(),
                is_active=is_active,
                extra=dict(extra),
            )
        except Exception as e:  # never break playback because of the ledger
            safe_log(f"[AsRunTracker] begin({channel}) falhou: {e}")

    def end(self, channel: str, reason: str = "COMPLETED"):
        """Closes the item on ``channel`` and writes it to the ledger. Idempotent."""
        item = self._open.pop(channel, None)
        if item is None:
            return None
        try:
            played = item.played_sec(self._clock())
            if item.duration_sec > 0:
                played = min(played, item.duration_sec)
            return self.recorder.record_immediate(
                title=item.title,
                artist=item.artist or "Unknown",
                category=item.category,
                source=item.source,
                duration_sec=item.duration_sec,
                played_sec=played,
                started_at=item.started_at,
                ended_at=self._wall().isoformat(),
                extra_metadata={"reason": reason, "channel": channel, "path": item.path, **item.extra},
            )
        except Exception as e:
            safe_log(f"[AsRunTracker] end({channel}) falhou: {e}")
            return None

    def end_prefix(self, prefix: str, reason: str = "COMPLETED") -> None:
        for channel in [c for c in self._open if c.startswith(prefix)]:
            self.end(channel, reason)

    def end_all(self, reason: str = "SHUTDOWN") -> None:
        for channel in list(self._open):
            self.end(channel, reason)

    def pause(self, channel: str) -> None:
        item = self._open.get(channel)
        if item and item.paused_since is None:
            item.paused_since = self._clock()

    def resume(self, channel: str) -> None:
        item = self._open.get(channel)
        if item and item.paused_since is not None:
            item.paused_total += self._clock() - item.paused_since
            item.paused_since = None

    def is_open(self, channel: str) -> bool:
        return channel in self._open

    def tick(self) -> None:
        """Closes channels whose player went silent without signalling its end."""
        now = self._clock()
        for channel, item in list(self._open.items()):
            if item.is_active is None or item.paused_since is not None:
                continue
            if now - item.started_mono < START_GRACE_SEC:
                continue
            try:
                active = bool(item.is_active())
            except Exception:
                active = False
            if not active:
                self.end(channel, "COMPLETED")

    # ── helpers ─────────────────────────────────────────────────────────────
    def _metadata(self, path: str) -> Dict[str, Any]:
        if not self._metadata_fn or not path or "://" in path:
            return {}
        try:
            return self._metadata_fn(path) or {}
        except Exception:
            return {}
