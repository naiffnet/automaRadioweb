"""
Unified Playout Command Dispatcher & Telemetry Hub.
Processes standardized commands from packages/contracts and translates them
to the internal audio player, playlist manager, and stream engine.
Emits typed telemetry events to WebSocket, Socket.IO, or NATS.
"""

import sys
import os
import uuid
from datetime import datetime, timezone
from typing import Dict, Any, Optional, Callable

# Ensure packages/contracts is resolvable
_workspace_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
if _workspace_root not in sys.path:
    sys.path.insert(0, _workspace_root)

from src.utils.audio_utils import safe_log
from src.agent.dead_air import DeadAirWatchdog
from src.agent.markers import AudioMarkerProcessor, AudioCuePoints
from src.agent.as_run import AsRunRecorder


class UnifiedCommandDispatcher:
    """
    Standardized command dispatcher for RadioHub Playout Agents.
    """

    def __init__(
        self,
        backend_or_player: Any,
        station_id: str,
        agent_id: Optional[str] = None,
        event_sink: Optional[Callable[[Dict[str, Any]], None]] = None,
    ):
        self.backend = backend_or_player
        self.station_id = station_id
        self.agent_id = agent_id or f"agent_{uuid.uuid4().hex[:8]}"
        self.event_sink = event_sink

        # Subsystems
        self.marker_processor = AudioMarkerProcessor()
        self.as_run_recorder = AsRunRecorder(
            station_id=self.station_id,
            on_event_dispatched=self.emit_event,
        )

        # Dead Air Watchdog
        self.dead_air_watchdog = DeadAirWatchdog(
            is_playing_fn=self._is_playing_check,
            get_level_fn=self._get_current_level_check,
            on_failover_fn=self._handle_dead_air_failover,
            on_dead_air_fn=self._handle_dead_air_alert,
            on_recovered_fn=self._handle_dead_air_recovered,
            silence_timeout_sec=5,
        )

        safe_log(f"[UnifiedCommandDispatcher] Initialized for station '{self.station_id}' (Agent: {self.agent_id})")

    def start(self):
        """Starts background monitoring."""
        self.dead_air_watchdog.start()

    def stop(self):
        """Stops background monitoring."""
        self.dead_air_watchdog.stop()

    def emit_event(self, event_data: Dict[str, Any]):
        """Dispatches an event dictionary to the registered event sink."""
        if not event_data.get("id"):
            event_data["id"] = f"evt_{uuid.uuid4().hex[:12]}"
        if not event_data.get("stationId"):
            event_data["stationId"] = self.station_id
        if not event_data.get("timestamp"):
            event_data["timestamp"] = datetime.now(timezone.utc).isoformat()

        if self.event_sink:
            try:
                self.event_sink(event_data)
            except Exception as e:
                safe_log(f"[UnifiedCommandDispatcher] Event sink error: {e}")

    # P5-1: all queue & system commands are now implemented against Backend.
    NOT_IMPLEMENTED = frozenset()

    def dispatch(self, command: Dict[str, Any]) -> Dict[str, Any]:
        """
        Dispatches a standardized command dictionary.
        Supported commands:
          - cmd.playback.play
          - cmd.playback.pause
          - cmd.playback.resume
          - cmd.playback.stop
          - cmd.playback.seek
          - cmd.playback.next
          - cmd.playback.previous
          - cmd.audio.volume
          - cmd.audio.play_overlay
          - cmd.audio.stop_overlay
          - cmd.queue.load_playlist
          - cmd.queue.insert
          - cmd.queue.clear
          - cmd.system.reload_config
        """
        cmd_type = command.get("type", "")
        cmd_id = command.get("id", str(uuid.uuid4()))
        correlation_id = command.get("correlationId")

        safe_log(f"[UnifiedCommandDispatcher] Received command '{cmd_type}' (id: {cmd_id})")

        handler_map = {
            "cmd.playback.play": self._cmd_play,
            "cmd.playback.pause": self._cmd_pause,
            "cmd.playback.resume": self._cmd_resume,
            "cmd.playback.stop": self._cmd_stop,
            "cmd.playback.seek": self._cmd_seek,
            "cmd.playback.next": self._cmd_next,
            "cmd.playback.previous": self._cmd_previous,
            "cmd.audio.volume": self._cmd_volume,
            "cmd.audio.play_overlay": self._cmd_play_overlay,
            "cmd.audio.stop_overlay": self._cmd_stop_overlay,
            "cmd.queue.load_playlist": self._cmd_load_playlist,
            "cmd.queue.insert": self._cmd_insert_queue,
            "cmd.queue.clear": self._cmd_clear_queue,
            "cmd.system.reload_config": self._cmd_reload_config,
        }

        if cmd_type in self.NOT_IMPLEMENTED:
            # Honest answer instead of a fake "ok" (see PLANO_IMPLEMENTACAO Fase 2).
            return {"status": "not_implemented", "error": f"{cmd_type} is not implemented yet", "commandId": cmd_id}

        handler = handler_map.get(cmd_type)
        if not handler:
            err_msg = f"Unknown command type: {cmd_type}"
            safe_log(f"[UnifiedCommandDispatcher] {err_msg}")
            return {"status": "error", "error": err_msg, "commandId": cmd_id}

        try:
            result = handler(command)
            return {"status": "ok", "commandId": cmd_id, "result": result}
        except Exception as e:
            safe_log(f"[UnifiedCommandDispatcher] Failed executing '{cmd_type}': {e}")
            import traceback
            safe_log(traceback.format_exc())
            self.emit_event({
                "type": "evt.agent.error",
                "code": "COMMAND_EXECUTION_FAILED",
                "message": f"Error executing {cmd_type}: {str(e)}",
                "fatal": False,
                "correlationId": correlation_id,
            })
            return {"status": "error", "error": str(e), "commandId": cmd_id}

    # ── Command Handlers ───────────────────────────────────────────────────

    def _cmd_play(self, cmd: Dict[str, Any]) -> Dict[str, Any]:
        fade_ms = cmd.get("fadeMs", 1500)
        track = cmd.get("track")
        if track:
            file_url = track.get("fileUrl")
            title = track.get("title", "Unknown")
            artist = track.get("artist", "Unknown")
            duration_ms = track.get("durationMs", 0)
            track_id = track.get("trackId", str(uuid.uuid4()))
            category = track.get("category", "MUSIC")

            # Record in As-Run
            self.as_run_recorder.on_track_started(
                track_id=track_id,
                title=title,
                artist=artist,
                duration_sec=duration_ms // 1000,
                category=category,
                source="MANUAL",
            )

        if hasattr(self.backend, "play"):
            self.backend.play()
        elif hasattr(self.backend, "player"):
            self.backend.player.play()

        self.emit_event({
            "type": "evt.playback.state_changed",
            "state": "PLAYING",
            "previousState": "STOPPED",
            "positionMs": 0,
            "durationMs": 0,
        })
        return {"action": "play"}

    def _cmd_pause(self, cmd: Dict[str, Any]) -> Dict[str, Any]:
        if hasattr(self.backend, "pause"):
            self.backend.pause()
        elif hasattr(self.backend, "player"):
            self.backend.player.pause()

        self.emit_event({
            "type": "evt.playback.state_changed",
            "state": "PAUSED",
            "previousState": "PLAYING",
            "positionMs": 0,
            "durationMs": 0,
        })
        return {"action": "pause"}

    def _cmd_resume(self, cmd: Dict[str, Any]) -> Dict[str, Any]:
        return self._cmd_play(cmd)

    def _cmd_stop(self, cmd: Dict[str, Any]) -> Dict[str, Any]:
        if hasattr(self.backend, "stop"):
            self.backend.stop()
        elif hasattr(self.backend, "player"):
            self.backend.player.stop()

        self.as_run_recorder.on_track_ended(reason="STOPPED")

        self.emit_event({
            "type": "evt.playback.state_changed",
            "state": "STOPPED",
            "previousState": "PLAYING",
            "positionMs": 0,
            "durationMs": 0,
        })
        return {"action": "stop"}

    def _cmd_next(self, cmd: Dict[str, Any]) -> Dict[str, Any]:
        self.as_run_recorder.on_track_ended(reason="SKIPPED")
        if hasattr(self.backend, "next"):
            self.backend.next()
        elif hasattr(self.backend, "player"):
            self.backend.player.next()
        return {"action": "next"}

    def _cmd_previous(self, cmd: Dict[str, Any]) -> Dict[str, Any]:
        if hasattr(self.backend, "previous"):
            self.backend.previous()
        elif hasattr(self.backend, "player"):
            self.backend.player.previous()
        return {"action": "previous"}

    def _cmd_seek(self, cmd: Dict[str, Any]) -> Dict[str, Any]:
        pos_ms = cmd.get("positionMs", 0)
        if hasattr(self.backend, "seek"):
            self.backend.seek(pos_ms)
        elif hasattr(self.backend, "player") and hasattr(self.backend.player, "seek"):
            self.backend.player.seek(pos_ms)
        return {"action": "seek", "positionMs": pos_ms}

    def _cmd_volume(self, cmd: Dict[str, Any]) -> Dict[str, Any]:
        master = cmd.get("master")  # 0.0 to 1.0
        if master is not None:
            vol_int = int(master * 100)
            if hasattr(self.backend, "setVolume"):
                self.backend.setVolume(vol_int)
            elif hasattr(self.backend, "player") and hasattr(self.backend.player, "setVolume"):
                self.backend.player.setVolume(vol_int)
        return {"action": "volume", "master": master}

    def _cmd_play_overlay(self, cmd: Dict[str, Any]) -> Dict[str, Any]:
        overlay_id = cmd.get("overlayId", str(uuid.uuid4()))
        file_url = cmd.get("fileUrl", "")
        category = cmd.get("category", "VOICE_OVER")
        duck_music = cmd.get("duckMusic", True)
        duck_level = cmd.get("duckLevel", 0.30)

        # Apply ducking to background player
        if duck_music:
            if hasattr(self.backend, "set_ducking"):
                self.backend.set_ducking(True)
            elif hasattr(self.backend, "player") and hasattr(self.backend.player, "set_ducking"):
                self.backend.player.set_ducking(True)

        if hasattr(self.backend, "play_overlay"):
            self.backend.play_overlay(file_url)

        self.emit_event({
            "type": "evt.audio.overlay_started",
            "overlayId": overlay_id,
            "category": category,
            "durationMs": 0,
        })
        return {"action": "play_overlay", "overlayId": overlay_id}

    def _cmd_stop_overlay(self, cmd: Dict[str, Any]) -> Dict[str, Any]:
        overlay_id = cmd.get("overlayId", "")

        # Restore music volume
        if hasattr(self.backend, "set_ducking"):
            self.backend.set_ducking(False)
        elif hasattr(self.backend, "player") and hasattr(self.backend.player, "set_ducking"):
            self.backend.player.set_ducking(False)

        self.emit_event({
            "type": "evt.audio.overlay_ended",
            "overlayId": overlay_id,
            "durationPlayedMs": 0,
        })
        return {"action": "stop_overlay", "overlayId": overlay_id}

    def _cmd_load_playlist(self, cmd: Dict[str, Any]) -> Dict[str, Any]:
        playlist_id = cmd.get("playlistId", "")
        tracks = cmd.get("tracks", [])
        append = bool(cmd.get("append", False))

        if not append:
            if hasattr(self.backend, "clearPlaylist"):
                self.backend.clearPlaylist()
            elif hasattr(self.backend, "playlist") and hasattr(self.backend.playlist, "clear"):
                self.backend.playlist.clear()

        added = 0
        for t in tracks:
            path = t.get("fileUrl") or t.get("path") if isinstance(t, dict) else str(t)
            if not path:
                continue
            if hasattr(self.backend, "addToPlaylist"):
                self.backend.addToPlaylist(path)
                added += 1
            elif hasattr(self.backend, "playlist") and hasattr(self.backend.playlist, "add_file"):
                self.backend.playlist.add_file(path)
                added += 1

        safe_log(f"[UnifiedCommandDispatcher] Loaded playlist {playlist_id} ({added} tracks, append={append})")
        self.emit_event({"type": "evt.queue.updated", "playlistId": playlist_id, "trackCount": added})
        return {"action": "load_playlist", "playlistId": playlist_id, "trackCount": added}

    def _cmd_insert_queue(self, cmd: Dict[str, Any]) -> Dict[str, Any]:
        tracks = cmd.get("tracks", [])
        position = cmd.get("position", "END")
        added = 0
        for t in tracks:
            path = t.get("fileUrl") or t.get("path") if isinstance(t, dict) else str(t)
            if not path:
                continue
            if hasattr(self.backend, "addToPlaylist"):
                self.backend.addToPlaylist(path)
                added += 1
            elif hasattr(self.backend, "playlist") and hasattr(self.backend.playlist, "add_file"):
                self.backend.playlist.add_file(path)
                added += 1
        self.emit_event({"type": "evt.queue.updated", "inserted": added, "position": position})
        return {"action": "insert_queue", "count": added, "position": position}

    def _cmd_clear_queue(self, cmd: Dict[str, Any]) -> Dict[str, Any]:
        if hasattr(self.backend, "clearPlaylist"):
            self.backend.clearPlaylist()
        elif hasattr(self.backend, "playlist") and hasattr(self.backend.playlist, "clear"):
            self.backend.playlist.clear()
        self.emit_event({"type": "evt.queue.updated", "trackCount": 0})
        return {"action": "clear_queue"}

    def _cmd_reload_config(self, cmd: Dict[str, Any]) -> Dict[str, Any]:
        if hasattr(self.backend, "reloadConfig"):
            self.backend.reloadConfig()
        elif hasattr(self.backend, "settings_service") and hasattr(self.backend.settings_service, "load"):
            self.backend.settings_service.load()
        self.emit_event({"type": "evt.system.config_reloaded"})
        return {"action": "reload_config"}

    def _cmd_reload_config(self, cmd: Dict[str, Any]) -> Dict[str, Any]:
        return {"action": "reload_config"}

    # ── Watchdog and Failover Callbacks ────────────────────────────────────

    def _is_playing_check(self) -> bool:
        if hasattr(self.backend, "is_playing"):
            val = self.backend.is_playing
            return val() if callable(val) else bool(val)
        if hasattr(self.backend, "player") and hasattr(self.backend.player, "is_playing"):
            val = self.backend.player.is_playing
            return val() if callable(val) else bool(val)
        return False

    def _get_current_level_check(self) -> Optional[float]:
        if hasattr(self.backend, "get_current_level"):
            val = self.backend.get_current_level
            return float(val() if callable(val) else val)
        if hasattr(self.backend, "player") and hasattr(self.backend.player, "get_current_level"):
            val = self.backend.player.get_current_level
            return float(val() if callable(val) else val)
        # No real meter: return None so the watchdog reports itself as blind instead
        # of seeing a fake "healthy" level (which made dead air undetectable).
        return None

    def _handle_dead_air_alert(self, silent_seconds: int):
        self.emit_event({
            "type": "evt.agent.error",
            "code": "DEAD_AIR_DETECTED",
            "message": f"Continuous silence detected for {silent_seconds} seconds during playback.",
            "fatal": False,
        })

    def _handle_dead_air_failover(self):
        safe_log("[UnifiedCommandDispatcher] TRIGGERING EMERGENCY DEAD AIR FAILOVER!")
        # Try skipping to next track or trigger fallback
        if hasattr(self.backend, "next"):
            try:
                self.backend.next()
            except Exception as e:
                safe_log(f"[UnifiedCommandDispatcher] Failover next() failed: {e}")

    def _handle_dead_air_recovered(self):
        safe_log("[UnifiedCommandDispatcher] Dead air recovered - audio signal restored.")
        self.emit_event({
            "type": "evt.agent.recovered",
            "code": "DEAD_AIR_RECOVERED",
            "message": "Audio signal restored.",
        })
