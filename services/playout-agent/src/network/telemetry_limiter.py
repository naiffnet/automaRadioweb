"""
═══════════════════════════════════════════════════════════════════════════════
            TELEMETRY LIMITER — Taxa Limitada e Diffs (P5-6 / I5)
═══════════════════════════════════════════════════════════════════════════════

Limita a emissão de `position_update` a 1 Hz (em vez de 100 ms / 10 Hz) e
calcula diffs compactos de playlist, mantendo a telemetria abaixo de 5 msg/s
por cliente durante reprodução.
"""

from __future__ import annotations

import time
from typing import Any, Callable, Dict, List, Optional


class TelemetryLimiter:
    """Rate limiter para eventos de telemetria + calculador de diff de playlist."""

    def __init__(
        self,
        position_interval_sec: float = 1.0,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._pos_interval = float(position_interval_sec)
        self._clock = clock
        self._last_pos_emit: float = -1e9
        self._last_playlist_keys: Optional[List[str]] = None

    def should_emit_position(self, force: bool = False) -> bool:
        now = self._clock()
        if force or (now - self._last_pos_emit) >= self._pos_interval:
            self._last_pos_emit = now
            return True
        return False

    def compute_playlist_diff(self, items: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Calcula diff compacto entre a playlist anterior e a atual.
        Na primeira chamada (ou se mudou mais de 50%), retorna `full`.
        """
        new_keys = [
            f"{i.get('path', '')}|{i.get('title', '')}|{i.get('duration', '')}"
            for i in items
        ]
        if self._last_playlist_keys is None:
            self._last_playlist_keys = new_keys
            return {"mode": "full", "items": items}

        old_keys = self._last_playlist_keys
        if new_keys == old_keys:
            return {"mode": "noop"}

        added = [
            {"index": idx, "item": items[idx]}
            for idx, k in enumerate(new_keys)
            if idx >= len(old_keys) or old_keys[idx] != k
        ]
        removed_indices = [
            idx for idx in range(len(new_keys), len(old_keys))
        ]
        self._last_playlist_keys = new_keys

        if len(added) + len(removed_indices) > max(3, len(new_keys) // 2):
            return {"mode": "full", "items": items}
        return {
            "mode": "diff",
            "total": len(items),
            "updated": added,
            "removedIndices": removed_indices,
        }
