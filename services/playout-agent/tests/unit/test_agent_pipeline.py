"""
Unit Tests for RadioHub Playout Agent Pipeline:
- DeadAirWatchdog (silence detection and failover)
- AudioMarkerProcessor (cue points and ducking curves)
- AsRunRecorder (immutable broadcast ledger)
- UnifiedCommandDispatcher (standardized command routing)
"""

import pytest
import sqlite3
import os
import time
from unittest.mock import MagicMock

from src.agent.dead_air import DeadAirWatchdog
from src.agent.markers import AudioMarkerProcessor, AudioCuePoints
from src.agent.as_run import AsRunRecorder
from src.agent.dispatcher import UnifiedCommandDispatcher


class TestDeadAirWatchdog:
    def test_normal_playback_no_alarm(self):
        is_playing = True
        level = 0.5
        failover_mock = MagicMock()
        alarm_mock = MagicMock()

        watchdog = DeadAirWatchdog(
            is_playing_fn=lambda: is_playing,
            get_level_fn=lambda: level,
            on_failover_fn=failover_mock,
            on_dead_air_fn=alarm_mock,
            silence_timeout_sec=3,
        )

        res = watchdog.check_once()
        assert res["consecutive_silent_seconds"] == 0
        assert not res["is_alarm_triggered"]
        assert not failover_mock.called

    def test_silence_triggers_alarm_and_failover(self):
        is_playing = True
        level = 0.0  # Silent
        failover_mock = MagicMock()
        alarm_mock = MagicMock()

        watchdog = DeadAirWatchdog(
            is_playing_fn=lambda: is_playing,
            get_level_fn=lambda: level,
            on_failover_fn=failover_mock,
            on_dead_air_fn=alarm_mock,
            silence_timeout_sec=2,
        )

        # 1st second: silent count = 1
        res1 = watchdog.check_once()
        assert res1["consecutive_silent_seconds"] == 1
        assert not res1["is_alarm_triggered"]
        assert not failover_mock.called

        # 2nd second: timeout reached!
        res2 = watchdog.check_once()
        assert res2["consecutive_silent_seconds"] == 2
        assert res2["is_alarm_triggered"]
        assert failover_mock.called
        assert alarm_mock.called

    def test_audio_recovery_clears_alarm(self):
        is_playing = True
        level = 0.0
        recovered_mock = MagicMock()

        watchdog = DeadAirWatchdog(
            is_playing_fn=lambda: is_playing,
            get_level_fn=lambda: level,
            on_recovered_fn=recovered_mock,
            silence_timeout_sec=2,
        )

        watchdog.check_once()
        watchdog.check_once()
        assert watchdog.is_alarm_triggered

        # Audio returns
        level = 0.7
        res3 = watchdog.check_once()
        assert not res3["is_alarm_triggered"]
        assert res3["consecutive_silent_seconds"] == 0
        assert recovered_mock.called

    def test_stopped_playback_resets_silence(self):
        watchdog = DeadAirWatchdog(
            is_playing_fn=lambda: False,
            get_level_fn=lambda: 0.0,
            silence_timeout_sec=2,
        )
        res = watchdog.check_once()
        assert res["consecutive_silent_seconds"] == 0
        assert not res["is_alarm_triggered"]


class TestAudioMarkerProcessor:
    def test_transition_window_calculation(self):
        processor = AudioMarkerProcessor(default_crossfade_ms=3000)
        current = AudioCuePoints(cue_in_ms=500, cue_out_ms=180000, duration_ms=185000, outro_ms=5000)
        next_track = AudioCuePoints(cue_in_ms=200, duration_ms=200000)

        window = processor.calculate_transition_window(current, next_track)
        # Outro is 5000ms before cue_out (180000 - 5000 = 175000)
        assert window["transition_start_ms"] == 175000
        assert window["fade_duration_ms"] == 3000
        assert window["next_start_offset_ms"] == 200

    def test_duck_multiplier_curve(self):
        processor = AudioMarkerProcessor(default_duck_level=0.30)
        total_duration = 10000  # 10s voice overlay

        # At start (0ms), music is at full volume (1.0)
        start_vol = processor.compute_duck_multiplier(0, total_duration, duck_level=0.30, fade_in_ms=300)
        assert pytest.approx(start_vol, abs=0.05) == 1.0

        # In steady voice state (2000ms), music is ducked to 0.30
        steady_vol = processor.compute_duck_multiplier(2000, total_duration, duck_level=0.30)
        assert pytest.approx(steady_vol, abs=0.01) == 0.30

        # After overlay finishes (10001ms), music returns to 1.0
        after_vol = processor.compute_duck_multiplier(10050, total_duration, duck_level=0.30)
        assert pytest.approx(after_vol, abs=0.01) == 1.0


class TestAsRunRecorder:
    def test_as_run_logging_and_reconciliation(self, tmp_path):
        db_file = str(tmp_path / "test_asrun.db")
        dispatched_events = []

        recorder = AsRunRecorder(
            station_id="station-alpha",
            db_path=db_file,
            on_event_dispatched=lambda evt: dispatched_events.append(evt),
        )

        # 1. Play standard music track
        recorder.on_track_started(
            track_id="trk-101",
            title="Bohemian Rhapsody",
            artist="Queen",
            duration_sec=354,
            category="MUSIC",
        )
        entry1 = recorder.on_track_ended(reason="COMPLETED", actual_played_sec=354)
        assert entry1 is not None
        assert entry1.is_reconciled
        assert entry1.played_sec == 354
        assert len(dispatched_events) == 1
        assert dispatched_events[0]["type"] == "evt.broadcast.as_run"
        assert dispatched_events[0]["title"] == "Bohemian Rhapsody"

        # 2. Play commercial spot that gets truncated (only played 5s out of 30s)
        recorder.on_track_started(
            track_id="spot-202",
            title="Coca Cola Promo",
            artist="Agency Spot",
            duration_sec=30,
            category="AD_SPOT",
            advertiser_id="adv-01",
        )
        entry2 = recorder.on_track_ended(reason="SKIPPED", actual_played_sec=5)
        assert entry2 is not None
        # Truncated commercial must fail reconciliation!
        assert not entry2.is_reconciled
        assert len(dispatched_events) == 2
        assert not dispatched_events[1]["isReconciliationOk"]

        # Verify SQLite contents
        with sqlite3.connect(db_file) as conn:
            rows = conn.execute("SELECT title, category, played_sec, is_reconciled FROM as_run_logs ORDER BY created_at ASC").fetchall()
            assert len(rows) == 2
            assert rows[0][0] == "Bohemian Rhapsody"
            assert rows[0][3] == 1  # Reconciled = True
            assert rows[1][0] == "Coca Cola Promo"
            assert rows[1][3] == 0  # Reconciled = False


class TestUnifiedCommandDispatcher:
    def test_dispatch_playback_commands(self):
        backend_mock = MagicMock()
        events = []

        dispatcher = UnifiedCommandDispatcher(
            backend_or_player=backend_mock,
            station_id="station-test-1",
            event_sink=lambda e: events.append(e),
        )

        # Test play
        res_play = dispatcher.dispatch({
            "type": "cmd.playback.play",
            "track": {
                "trackId": "trk-999",
                "title": "Song Test",
                "artist": "Artist Test",
                "durationMs": 180000,
                "category": "MUSIC",
                "fileUrl": "/path/to/song.mp3",
            }
        })
        assert res_play["status"] == "ok"
        assert backend_mock.play.called

        # Test pause
        res_pause = dispatcher.dispatch({"type": "cmd.playback.pause"})
        assert res_pause["status"] == "ok"
        assert backend_mock.pause.called

        # Test volume
        res_vol = dispatcher.dispatch({"type": "cmd.audio.volume", "master": 0.85})
        assert res_vol["status"] == "ok"
        backend_mock.setVolume.assert_called_with(85)

        # Test overlay and ducking
        res_overlay = dispatcher.dispatch({
            "type": "cmd.audio.play_overlay",
            "overlayId": "ovl-1",
            "fileUrl": "/audio/voice.mp3",
            "duckMusic": True,
        })
        assert res_overlay["status"] == "ok"
        assert backend_mock.set_ducking.called or backend_mock.player.set_ducking.called

        # Stop overlay
        res_stop_overlay = dispatcher.dispatch({
            "type": "cmd.audio.stop_overlay",
            "overlayId": "ovl-1",
        })
        assert res_stop_overlay["status"] == "ok"
        assert (backend_mock.set_ducking.call_args[0][0] is False or 
                backend_mock.player.set_ducking.call_args[0][0] is False)

        # Check emitted events
        event_types = [e["type"] for e in events]
        assert "evt.playback.state_changed" in event_types
        assert "evt.audio.overlay_started" in event_types
        assert "evt.audio.overlay_ended" in event_types
