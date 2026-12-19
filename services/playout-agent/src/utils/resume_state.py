"""
Crash resume (P1-9, docs/PLANO_PLAYOUT_PROFISSIONAL.md).

Every few seconds the playout records what is on air (playlist file, index,
position). After a crash, the process watchdog restarts the app and startup
continues from that point instead of from the top of the playlist.
"""

from __future__ import annotations

import json
import os
import time
from typing import Optional, Tuple

from src.utils.atomic_io import atomic_write_json

DEFAULT_PATH = os.path.join("data", "resume_state.json")
MAX_AGE_SEC = 6 * 3600        # older states are ignored (station was off on purpose)
REWIND_MS = 2000              # replay a little of what listeners lost


def save_state(playlist_path: str, index: int, position_ms: int, playing: bool,
               path: str = DEFAULT_PATH, now: Optional[float] = None) -> None:
    atomic_write_json(path, {
        "playlist": playlist_path or "",
        "index": int(index),
        "position_ms": max(0, int(position_ms or 0)),
        "playing": bool(playing),
        "saved_at": time.time() if now is None else now,
    }, indent=None)


def load_state(path: str = DEFAULT_PATH) -> Optional[dict]:
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else None
    except (OSError, ValueError):
        return None


def resume_point(state: Optional[dict], playlist_path: str, item_count: int,
                 now: Optional[float] = None, max_age_sec: float = MAX_AGE_SEC) -> Optional[Tuple[int, int]]:
    """(index, position_ms) to continue from, or None when the state does not apply."""
    if not state or not state.get("playing"):
        return None
    now = time.time() if now is None else now
    if now - float(state.get("saved_at", 0)) > max_age_sec:
        return None
    if os.path.normcase(os.path.abspath(state.get("playlist") or "")) != os.path.normcase(os.path.abspath(playlist_path or "")):
        return None
    index = int(state.get("index", -1))
    if not 0 <= index < item_count:
        return None
    return index, max(0, int(state.get("position_ms", 0)) - REWIND_MS)
