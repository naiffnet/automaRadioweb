"""
Dead Air Watchdog - Silence Detector for Professional Radio Playout.
Ported and evolved from Eldoradio's broadcast-grade DeadAirDetector.cs.
Ensures the radio station never goes silent. Triggers failover when silence
exceeds the configured threshold during active playback.
"""

import threading
import time
from typing import Callable, Optional
from src.utils.audio_utils import safe_log


class DeadAirWatchdog:
    """
    Continuous silence watchdog for audio playout.
    Runs a lightweight 1-second monitoring loop.
    """

    def __init__(
        self,
        is_playing_fn: Callable[[], bool],
        get_level_fn: Callable[[], Optional[float]],
        on_failover_fn: Optional[Callable[[], None]] = None,
        on_dead_air_fn: Optional[Callable[[int], None]] = None,
        on_recovered_fn: Optional[Callable[[], None]] = None,
        silence_threshold: float = 0.001,  # ~ -60 dB amplitude
        silence_timeout_sec: int = 5,
        check_interval_sec: float = 1.0,
    ):
        self.is_playing_fn = is_playing_fn
        self.get_level_fn = get_level_fn
        self.on_failover_fn = on_failover_fn
        self.on_dead_air_fn = on_dead_air_fn
        self.on_recovered_fn = on_recovered_fn

        self.silence_threshold = max(0.0001, min(0.1, silence_threshold))
        self.silence_timeout_sec = max(2, silence_timeout_sec)
        self.check_interval_sec = check_interval_sec

        # Accumulated silence in SECONDS (check_interval_sec per silent check).
        self._silent_time_sec = 0.0
        self._is_alarm_triggered = False
        self._is_enabled = True
        self._running = False
        self._thread: Optional[threading.Thread] = None

    @property
    def consecutive_silent_seconds(self) -> int:
        return int(round(self._silent_time_sec))

    @property
    def is_alarm_triggered(self) -> bool:
        return self._is_alarm_triggered

    @property
    def is_enabled(self) -> bool:
        return self._is_enabled

    @is_enabled.setter
    def is_enabled(self, value: bool):
        self._is_enabled = value
        if not value:
            self.reset()

    def start(self):
        """Starts the watchdog monitoring thread."""
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._monitor_loop, daemon=True, name="DeadAirWatchdog")
        self._thread.start()
        safe_log(f"[DeadAirWatchdog] Started. Timeout: {self.silence_timeout_sec}s, Threshold: {self.silence_threshold}")

    def stop(self):
        """Stops the watchdog thread."""
        self._running = False
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)
        self._thread = None
        self.reset()
        safe_log("[DeadAirWatchdog] Stopped.")

    def reset(self):
        """Resets silence counters and alarm state."""
        self._silent_time_sec = 0.0
        self._is_alarm_triggered = False

    def check_once(self) -> dict:
        """
        Executes a single check cycle. Can be called manually or by the thread loop.
        Returns status dictionary for metrics and telemetry.
        """
        if not self._is_enabled:
            return {"enabled": False, "is_playing": False, "level": 0.0, "dead_air": False}

        is_playing = False
        level = 0.0

        try:
            is_playing = bool(self.is_playing_fn())
            raw_level = self.get_level_fn()
            if raw_level is None:
                # No real meter available: never fake a level (would hide dead air
                # or trigger false alarms). Report the watchdog as blind instead.
                return {
                    "enabled": self._is_enabled,
                    "is_playing": is_playing,
                    "level": None,
                    "meter_available": False,
                    "consecutive_silent_seconds": self.consecutive_silent_seconds,
                    "is_alarm_triggered": self._is_alarm_triggered,
                    "dead_air_event_fired": False,
                }
            level = float(raw_level)
        except Exception as e:
            safe_log(f"[DeadAirWatchdog] Error evaluating audio status: {e}")
            return {"error": str(e)}

        dead_air_event_fired = False

        if is_playing:
            if level <= self.silence_threshold:
                self._silent_time_sec += self.check_interval_sec

                if self._silent_time_sec >= self.silence_timeout_sec and not self._is_alarm_triggered:
                    self._is_alarm_triggered = True
                    dead_air_event_fired = True
                    safe_log(
                        f"[DEAD AIR ALERT] Continuous silence detected for {self.consecutive_silent_seconds}s while playing!"
                    )

                    if self.on_dead_air_fn:
                        try:
                            self.on_dead_air_fn(self.consecutive_silent_seconds)
                        except Exception as e:
                            safe_log(f"[DeadAirWatchdog] Error in on_dead_air_fn: {e}")

                    if self.on_failover_fn:
                        try:
                            self.on_failover_fn()
                        except Exception as e:
                            safe_log(f"[DeadAirWatchdog] Error in on_failover_fn: {e}")
            else:
                # Audio is present
                if self._is_alarm_triggered:
                    self._is_alarm_triggered = False
                    safe_log(
                        f"[DEAD AIR RECOVERED] Audio signal restored after {self.consecutive_silent_seconds}s."
                    )
                    if self.on_recovered_fn:
                        try:
                            self.on_recovered_fn()
                        except Exception as e:
                            safe_log(f"[DeadAirWatchdog] Error in on_recovered_fn: {e}")

                self._silent_time_sec = 0.0
        else:
            # Playback is intentionally stopped
            self.reset()

        return {
            "enabled": self._is_enabled,
            "is_playing": is_playing,
            "level": level,
            "meter_available": True,
            "consecutive_silent_seconds": self.consecutive_silent_seconds,
            "is_alarm_triggered": self._is_alarm_triggered,
            "dead_air_event_fired": dead_air_event_fired,
        }

    def _monitor_loop(self):
        while self._running:
            self.check_once()
            time.sleep(self.check_interval_sec)


class DeadAirSupervisor:
    """
    Escalation on top of DeadAirWatchdog (P1-3, docs/PLANO_PLAYOUT_PROFISSIONAL.md).

    Driven by ``tick()`` once per second from the Qt thread (QTimer), so every
    callback may touch Qt/VLC objects safely.

        silence >= 1 x alert_after_sec  -> on_alert(seconds)      (operator + platform)
        silence >= 2 x alert_after_sec  -> on_skip()              (next item)
        silence >= 3 x alert_after_sec  -> on_emergency()         (emergency playlist)
        audio back after any stage      -> on_recovered()
        meter unavailable               -> on_blind() once         (never guesses)
    """

    STAGES = ("ok", "alert", "skip", "emergency")

    def __init__(
        self,
        watchdog: DeadAirWatchdog,
        alert_after_sec: int = 10,
        on_alert: Optional[Callable[[int], None]] = None,
        on_skip: Optional[Callable[[], None]] = None,
        on_emergency: Optional[Callable[[], None]] = None,
        on_recovered: Optional[Callable[[], None]] = None,
        on_blind: Optional[Callable[[], None]] = None,
    ):
        self.watchdog = watchdog
        self.alert_after_sec = max(2, int(alert_after_sec))
        self.on_alert = on_alert
        self.on_skip = on_skip
        self.on_emergency = on_emergency
        self.on_recovered = on_recovered
        self.on_blind = on_blind
        self.stage = 0
        self._blind_reported = False
        self.enabled = True
        self.last_status: dict = {}

    def _fire(self, fn, *args):
        if fn is None:
            return
        try:
            fn(*args)
        except Exception as e:  # a failing reaction must never stop the watchdog
            safe_log(f"[DeadAirSupervisor] Callback error: {e}")

    def reset(self):
        self.stage = 0
        self.watchdog.reset()

    def tick(self) -> dict:
        if not self.enabled:
            self.reset()
            self.last_status = {"enabled": False}
            return self.last_status

        status = self.watchdog.check_once()
        self.last_status = status
        if "error" in status:
            return status

        if status.get("meter_available") is False:
            if status.get("is_playing") and not self._blind_reported:
                self._blind_reported = True
                safe_log("[DeadAirSupervisor] Sem medição de nível: detecção de silêncio indisponível.")
                self._fire(self.on_blind)
            return status
        self._blind_reported = False

        if not status.get("is_playing"):
            self.stage = 0  # intentional stop is not dead air
            return status

        silent = status.get("consecutive_silent_seconds", 0)
        if silent == 0:
            if self.stage > 0:
                safe_log("[DeadAirSupervisor] Áudio restabelecido.")
                self.stage = 0
                self._fire(self.on_recovered)
            return status

        if silent >= self.alert_after_sec and self.stage < 1:
            self.stage = 1
            self._fire(self.on_alert, silent)
        if silent >= 2 * self.alert_after_sec and self.stage < 2:
            self.stage = 2
            self._fire(self.on_skip)
        if silent >= 3 * self.alert_after_sec and self.stage < 3:
            self.stage = 3
            self._fire(self.on_emergency)
        status["stage"] = self.STAGES[self.stage]
        return status


AUDIO_EXTENSIONS = (".mp3", ".wav", ".ogg", ".flac", ".m4a", ".aac", ".opus", ".wma")


def list_emergency_files(folder: str, limit: int = 30, rng=None) -> list:
    """Audio files of the emergency folder, shuffled, at most ``limit`` (P1-4)."""
    import os
    import random

    if not folder or not os.path.isdir(folder):
        return []
    files = []
    for root, _dirs, names in os.walk(folder):
        for name in names:
            if name.lower().endswith(AUDIO_EXTENSIONS):
                path = os.path.join(root, name)
                try:
                    if os.path.getsize(path) > 1024:
                        files.append(path.replace("\\", "/"))
                except OSError:
                    continue
    (rng or random).shuffle(files)
    return files[:limit]


def emergency_folder_status(folder: str) -> tuple:
    """(ok, message) for the startup health report."""
    if not folder:
        return False, "Pasta de emergência não configurada (Configurações > emergencyFolder)."
    files = list_emergency_files(folder, limit=1)
    if not files:
        return False, f"Pasta de emergência sem áudio utilizável: {folder}"
    return True, f"Pasta de emergência OK: {folder}"