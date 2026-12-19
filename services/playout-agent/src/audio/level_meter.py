"""
Honest program-level meter (P1-2 in docs/PLANO_PLAYOUT_PROFISSIONAL.md).

Feeds the VU and the dead-air watchdog. It never invents a level: when no real
measurement exists it returns ``None`` ("meter unavailable").

Sources, best first:
  1. ``mixer_peak``: peak of the PCM really sent to the encoder (internal mixer),
     i.e. what listeners receive.
  2. ``content_levels``: RMS of the playing file at the current position
     (pre-analysed); reflects the audio content, not the sound card.
  3. nothing -> ``None``.

A player that reports "playing" while its position does not move for
``stall_after_sec`` is treated as silent: that is a frozen player on air.

Pure module (no Qt / VLC) so it can be unit-tested.
"""

from __future__ import annotations

import time
from typing import Callable, Optional, Sequence, Tuple

Levels = Tuple[float, float]


class LevelMeter:
    def __init__(self, stall_after_sec: float = 3.0, clock: Callable[[], float] = time.monotonic):
        self.stall_after_sec = stall_after_sec
        self._clock = clock
        self._last_position: Optional[int] = None
        self._position_changed_at = clock()
        self.last_source = "none"

    def reset(self) -> None:
        self._last_position = None
        self._position_changed_at = self._clock()

    def _is_stalled(self, position_ms: int) -> bool:
        now = self._clock()
        if self._last_position is None or position_ms != self._last_position:
            self._last_position = position_ms
            self._position_changed_at = now
            return False
        return (now - self._position_changed_at) >= self.stall_after_sec

    def sample(
        self,
        *,
        is_playing: bool,
        position_ms: int,
        content_levels: Optional[Sequence[float]] = None,
        mixer_peak: Optional[Sequence[float]] = None,
    ) -> Optional[Levels]:
        if not is_playing:
            self.reset()
            self.last_source = "stopped"
            return (0.0, 0.0)

        if self._is_stalled(int(position_ms or 0)):
            self.last_source = "stalled"
            return (0.0, 0.0)

        if mixer_peak is not None:
            self.last_source = "mixer"
            return _clamp(mixer_peak)

        if content_levels is not None:
            self.last_source = "content"
            return _clamp(content_levels)

        self.last_source = "none"
        return None

    @staticmethod
    def as_level(levels: Optional[Levels]) -> Optional[float]:
        """Single value for the watchdog: the louder channel, or None."""
        return None if levels is None else max(levels)


def _clamp(values: Sequence[float]) -> Levels:
    left = float(values[0]) if len(values) > 0 else 0.0
    right = float(values[1]) if len(values) > 1 else left
    return (min(1.0, max(0.0, left)), min(1.0, max(0.0, right)))


def pcm_peak(interleaved_int16, np) -> Levels:
    """Per-channel peak (0..1) of an interleaved stereo int16 numpy array."""
    if interleaved_int16 is None or len(interleaved_int16) == 0:
        return (0.0, 0.0)
    left = interleaved_int16[0::2]
    right = interleaved_int16[1::2] if len(interleaved_int16) > 1 else left
    peak_l = float(np.max(np.abs(left.astype(np.int32)))) / 32768.0 if len(left) else 0.0
    peak_r = float(np.max(np.abs(right.astype(np.int32)))) / 32768.0 if len(right) else 0.0
    return (min(1.0, peak_l), min(1.0, peak_r))
