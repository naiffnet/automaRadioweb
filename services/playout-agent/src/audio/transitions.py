"""
Transitions and ducking (P2-3 / P2-5, docs/PLANO_PLAYOUT_PROFISSIONAL.md).

Pure math, driven by the engine's 25 ms mix timer:
  * fade curves (linear, equal-power, S-curve) for the two-deck crossfade;
  * plan_transition: how the outgoing and incoming items overlap, by category
    (jingles and station IDs start at full level, never faded in);
  * DuckEnvelope: music level under voice/overlays, ramped in dB with
    attack / release times instead of an instant jump.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional

NO_FADE_CATEGORIES = frozenset({"vinheta", "carimbo", "comercial", "spot"})
CURVES = ("linear", "equal_power", "s_curve")


def fade_out_gain(t: float, curve: str = "equal_power") -> float:
    """Gain (0..1) of the outgoing deck at normalised time t in [0, 1]."""
    t = min(1.0, max(0.0, t))
    if curve == "linear":
        return 1.0 - t
    if curve == "s_curve":
        return (1.0 + math.cos(math.pi * t)) / 2.0
    return math.cos(t * math.pi / 2.0)  # equal power: constant perceived loudness


def fade_in_gain(t: float, curve: str = "equal_power") -> float:
    """Mirror of fade_out_gain for the incoming deck."""
    return fade_out_gain(1.0 - min(1.0, max(0.0, t)), curve)


@dataclass
class Transition:
    fade_out_ms: int        # how long the outgoing deck keeps sounding (0 = cut)
    fade_in_ms: int         # incoming ramp (0 = full level at once)
    hold_out: bool = False  # outgoing keeps full level until it stops (jingle tails)
    curve: str = "equal_power"

    @property
    def is_cut(self) -> bool:
        return self.fade_out_ms <= 0 and self.fade_in_ms <= 0


def plan_transition(outgoing_category: Optional[str], incoming_category: str,
                    outgoing_remaining_ms: int, crossfade_ms: int = 1500,
                    curve: str = "equal_power", outgoing_playing: bool = True) -> Transition:
    """
    Overlap between the item on air and the next one.

    * nothing on air, or crossfade disabled           -> cut
    * outgoing tail = what is left until its real end (bounded by crossfade_ms)
    * incoming jingle/ID/spot                         -> starts at full level
    * outgoing jingle/ID/spot                         -> its tail is not faded
    """
    if curve not in CURVES:
        curve = "equal_power"
    if not outgoing_playing or crossfade_ms <= 0 or outgoing_remaining_ms <= 0:
        return Transition(0, 0, curve=curve)
    out_ms = int(min(crossfade_ms, outgoing_remaining_ms))
    in_ms = 0 if incoming_category in NO_FADE_CATEGORIES else int(min(crossfade_ms, max(out_ms, 300)))
    hold = (outgoing_category or "") in NO_FADE_CATEGORIES
    return Transition(out_ms, in_ms, hold_out=hold, curve=curve)


class CrossfadeState:
    """Gains of both decks at a given time since the transition started."""

    def __init__(self, transition: Transition):
        self.t = transition

    def gains(self, elapsed_ms: float) -> tuple:
        """(outgoing_gain, incoming_gain, outgoing_finished, incoming_finished)."""
        tr = self.t
        if tr.fade_out_ms <= 0:
            out_gain, out_done = 0.0, True
        else:
            out_done = elapsed_ms >= tr.fade_out_ms
            out_gain = 0.0 if out_done else (1.0 if tr.hold_out else fade_out_gain(elapsed_ms / tr.fade_out_ms, tr.curve))
        if tr.fade_in_ms <= 0:
            in_gain, in_done = 1.0, True
        else:
            in_done = elapsed_ms >= tr.fade_in_ms
            in_gain = 1.0 if in_done else fade_in_gain(elapsed_ms / tr.fade_in_ms, tr.curve)
        return out_gain, in_gain, out_done, in_done


def db_to_gain(db: float) -> float:
    return 10 ** (db / 20.0)


class DuckEnvelope:
    """
    Music gain under voice: moves toward ``depth_db`` (active) or 0 dB (released)
    at a constant rate in dB, so attack/release sound natural.
    """

    def __init__(self, depth_db: float = -9.0, attack_ms: int = 300, release_ms: int = 800):
        self.depth_db = min(0.0, float(depth_db))
        self.attack_ms = max(0, int(attack_ms))
        self.release_ms = max(0, int(release_ms))
        self.active = False
        self._db = 0.0
        self._last: Optional[float] = None

    def set_active(self, active: bool, now_ms: float) -> None:
        self.update(now_ms)
        self.active = bool(active)

    def update(self, now_ms: float) -> float:
        """Advances the ramp to ``now_ms`` and returns the linear gain."""
        if self._last is None:
            self._last = now_ms
        dt = max(0.0, now_ms - self._last)
        self._last = now_ms
        target = self.depth_db if self.active else 0.0
        span = abs(self.depth_db) or 1.0
        ramp_ms = self.attack_ms if self.active else self.release_ms
        if ramp_ms <= 0:
            self._db = target
        else:
            step = span * dt / ramp_ms
            if self._db > target:
                self._db = max(target, self._db - step)
            else:
                self._db = min(target, self._db + step)
        return self.gain

    @property
    def gain(self) -> float:
        return db_to_gain(self._db)

    @property
    def settled(self) -> bool:
        return self._db == (self.depth_db if self.active else 0.0)
