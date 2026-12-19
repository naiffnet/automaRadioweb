"""
Audio Markers & Segue Transition Processor.
Handles broadcast cue points (Cue-In, Cue-Out, Intro, Outro, Hook)
and dynamic volume ducking curves for voice tracks and jingle overlays.
"""

from dataclasses import dataclass
from typing import Optional, Dict, Any
import math
from src.utils.audio_utils import safe_log


@dataclass
class AudioCuePoints:
    cue_in_ms: int = 0
    cue_out_ms: Optional[int] = None
    intro_ms: int = 0
    outro_ms: int = 0
    hook_start_ms: Optional[int] = None
    hook_end_ms: Optional[int] = None
    duration_ms: int = 0

    @property
    def effective_duration_ms(self) -> int:
        end = self.cue_out_ms if self.cue_out_ms and self.cue_out_ms > 0 else self.duration_ms
        return max(0, end - self.cue_in_ms)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "cueInMs": self.cue_in_ms,
            "cueOutMs": self.cue_out_ms,
            "introMs": self.intro_ms,
            "outroMs": self.outro_ms,
            "hookStartMs": self.hook_start_ms,
            "hookEndMs": self.hook_end_ms,
            "durationMs": self.duration_ms,
            "effectiveDurationMs": self.effective_duration_ms,
        }


class AudioMarkerProcessor:
    """
    Broadcast Segue and Ducking Calculator.
    Computes crossfade overlap timing and ducking volume multipliers.
    """

    def __init__(self, default_crossfade_ms: int = 2500, default_duck_level: float = 0.30):
        self.default_crossfade_ms = default_crossfade_ms
        self.default_duck_level = default_duck_level

    def calculate_transition_window(
        self,
        current_cue: AudioCuePoints,
        next_cue: Optional[AudioCuePoints] = None,
        requested_fade_ms: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Calculates when the current track should initiate the segue into the next track.
        """
        fade_ms = requested_fade_ms or self.default_crossfade_ms
        end_ms = current_cue.cue_out_ms or current_cue.duration_ms

        # Start transition before the cue-out point
        transition_start_ms = max(current_cue.cue_in_ms, end_ms - fade_ms)

        # Outro marker optimization: If current track has explicit outro, align fade with outro
        if current_cue.outro_ms > 0:
            outro_point_ms = end_ms - current_cue.outro_ms
            if outro_point_ms > current_cue.cue_in_ms:
                transition_start_ms = outro_point_ms

        next_start_offset_ms = next_cue.cue_in_ms if next_cue else 0

        return {
            "transition_start_ms": transition_start_ms,
            "fade_duration_ms": fade_ms,
            "current_end_ms": end_ms,
            "next_start_offset_ms": next_start_offset_ms,
        }

    def compute_duck_multiplier(
        self,
        elapsed_in_overlay_ms: int,
        overlay_total_duration_ms: int,
        duck_level: Optional[float] = None,
        fade_in_ms: int = 300,
        fade_out_ms: int = 500,
    ) -> float:
        """
        Computes the volume multiplier (0.0 - 1.0) for background music during voice ducking.
        Ramps down smoothly at the start of overlay, stays at duck_level, ramps back up at the end.
        """
        target_duck = duck_level if duck_level is not None else self.default_duck_level
        target_duck = max(0.05, min(1.0, target_duck))

        if overlay_total_duration_ms <= 0:
            return 1.0

        # Phase 1: Ramping down (start of voice)
        if elapsed_in_overlay_ms < fade_in_ms:
            t = elapsed_in_overlay_ms / max(1, fade_in_ms)
            # Smooth cosine interpolation from 1.0 down to target_duck
            curve = (1.0 + math.cos(t * math.pi)) / 2.0
            return target_duck + (1.0 - target_duck) * curve

        # Phase 3: Ramping up (end of voice)
        remaining_ms = overlay_total_duration_ms - elapsed_in_overlay_ms
        if remaining_ms < fade_out_ms and remaining_ms >= 0:
            t = (fade_out_ms - remaining_ms) / max(1, fade_out_ms)
            # Smooth cosine interpolation from target_duck up to 1.0
            curve = (1.0 - math.cos(t * math.pi)) / 2.0
            return target_duck + (1.0 - target_duck) * curve

        # Phase 2: Steady ducking during voice
        if elapsed_in_overlay_ms >= fade_in_ms and remaining_ms >= fade_out_ms:
            return target_duck

        # Overlay has completed
        return 1.0
