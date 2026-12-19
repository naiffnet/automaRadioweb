"""
Fase P1 (docs/PLANO_PLAYOUT_PROFISSIONAL.md): keeping the station on air.
"""

import threading
import time

import pytest
from PyQt6.QtCore import QCoreApplication, QObject, QThread, pyqtSignal

from src.backend.backend import Backend
from src.modules.scheduler.services.dispatcher import EventDispatcher


@pytest.fixture(scope="module")
def qt_app():
    return QCoreApplication.instance() or QCoreApplication([])


class _GuiHost(QObject):
    """Minimal QObject using the Backend's real GUI-thread marshalling."""

    _guiCall = pyqtSignal(object)
    run_on_gui_thread = Backend.run_on_gui_thread
    _exec_gui_call = Backend._exec_gui_call

    def __init__(self):
        super().__init__()
        self._guiCall.connect(self._exec_gui_call)


def _pump_until(app, predicate, timeout=5.0):
    deadline = time.monotonic() + timeout
    while not predicate() and time.monotonic() < deadline:
        app.processEvents()
        time.sleep(0.005)


class TestSchedulerRunsOnGuiThread:
    def test_worker_call_executes_on_qt_thread(self, qt_app):
        host = _GuiHost()
        dispatcher = EventDispatcher(context=None, backend_ref=host)
        main_thread = QThread.currentThread()
        result = {}

        def worker():
            result["thread"] = dispatcher._on_gui_thread(QThread.currentThread, "probe")

        t = threading.Thread(target=worker)
        t.start()
        _pump_until(qt_app, lambda: not t.is_alive())
        t.join(1)
        assert result["thread"] is main_thread

    def test_errors_on_gui_thread_do_not_escape(self, qt_app):
        host = _GuiHost()
        dispatcher = EventDispatcher(context=None, backend_ref=host)

        def boom():
            raise RuntimeError("vlc exploded")

        assert dispatcher._on_gui_thread(boom, "boom") is None  # same thread: runs inline

    def test_without_backend_runs_inline(self):
        dispatcher = EventDispatcher(context=None, backend_ref=None)
        assert dispatcher._on_gui_thread(lambda: 42) == 42

    def test_speech_synthesis_stays_on_worker(self):
        assert "ai_voice.synthesize_and_play" in EventDispatcher.WORKER_SAFE_CALLS


# ── P1-2: honest level meter ────────────────────────────────────────────────
import numpy as np

from src.agent.dead_air import (
    DeadAirSupervisor,
    DeadAirWatchdog,
    emergency_folder_status,
    list_emergency_files,
)
from src.audio.level_meter import LevelMeter, pcm_peak
from src.player.engine import AudioEngine


class _Clock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


class TestLevelMeter:
    def test_stopped_is_zero(self):
        assert LevelMeter().sample(is_playing=False, position_ms=0) == (0.0, 0.0)

    def test_no_measurement_is_unknown_not_silent(self):
        assert LevelMeter().sample(is_playing=True, position_ms=100) is None

    def test_mixer_peak_wins_over_content(self):
        meter = LevelMeter()
        levels = meter.sample(is_playing=True, position_ms=100, content_levels=[0.2, 0.2], mixer_peak=(0.7, 0.6))
        assert levels == (0.7, 0.6) and meter.last_source == "mixer"

    def test_frozen_player_counts_as_silence(self):
        clock = _Clock()
        meter = LevelMeter(stall_after_sec=3.0, clock=clock)
        assert meter.sample(is_playing=True, position_ms=5000, content_levels=[0.5, 0.5]) == (0.5, 0.5)
        clock.t = 3.5  # position never moved
        assert meter.sample(is_playing=True, position_ms=5000, content_levels=[0.5, 0.5]) == (0.0, 0.0)
        assert meter.last_source == "stalled"

    def test_pcm_peak_per_channel(self):
        pcm = np.array([16384, -8192, -32768, 0], dtype=np.int16)  # L,R,L,R
        left, right = pcm_peak(pcm, np)
        assert left == pytest.approx(1.0) and right == pytest.approx(0.25)

    def test_engine_without_analysis_reports_unknown(self):
        engine = types_ns(is_playing=lambda: True, _audio_levels=[])
        assert AudioEngine.get_content_levels(engine) is None
        assert AudioEngine.get_live_levels(types_ns(get_content_levels=lambda: None)) == [0.0, 0.0]


def types_ns(**kw):
    import types
    return types.SimpleNamespace(**kw)


# ── P1-3: dead-air escalation ───────────────────────────────────────────────
class _Scenario:
    def __init__(self, alert_after=5):
        self.level = 0.0
        self.playing = True
        self.events = []
        wd = DeadAirWatchdog(lambda: self.playing, lambda: self.level,
                             silence_timeout_sec=alert_after, check_interval_sec=1.0)
        self.sup = DeadAirSupervisor(
            wd, alert_after_sec=alert_after,
            on_alert=lambda s: self.events.append(("alert", s)),
            on_skip=lambda: self.events.append("skip"),
            on_emergency=lambda: self.events.append("emergency"),
            on_recovered=lambda: self.events.append("recovered"),
            on_blind=lambda: self.events.append("blind"),
        )

    def run(self, seconds):
        for _ in range(seconds):
            self.sup.tick()


class TestDeadAirEscalation:
    def test_alert_then_skip_then_emergency(self):
        sc = _Scenario(alert_after=5)
        sc.run(4)
        assert sc.events == []
        sc.run(1)
        assert sc.events == [("alert", 5)]
        sc.run(5)
        assert sc.events[-1] == "skip"
        sc.run(5)
        assert sc.events[-1] == "emergency"
        sc.run(10)
        assert sc.events.count("emergency") == 1  # never repeats while still silent

    def test_recovery_resets(self):
        sc = _Scenario(alert_after=5)
        sc.run(6)
        sc.level = 0.4
        sc.run(1)
        assert sc.events[-1] == "recovered" and sc.sup.stage == 0

    def test_intentional_stop_is_not_dead_air(self):
        sc = _Scenario(alert_after=5)
        sc.playing = False
        sc.run(30)
        assert sc.events == []

    def test_blind_meter_reports_once_and_never_skips(self):
        sc = _Scenario(alert_after=5)
        sc.level = None
        sc.run(60)
        assert sc.events == ["blind"]

    def test_disabled_does_nothing(self):
        sc = _Scenario(alert_after=5)
        sc.sup.enabled = False
        sc.run(60)
        assert sc.events == []

    def test_failing_reaction_does_not_stop_supervision(self):
        sc = _Scenario(alert_after=5)
        sc.sup.on_skip = lambda: (_ for _ in ()).throw(RuntimeError("vlc"))
        sc.run(15)
        assert sc.events[-1] == "emergency"


# ── P1-4: emergency folder ──────────────────────────────────────────────────
class TestEmergencyFolder:
    def test_lists_only_real_audio(self, tmp_path):
        (tmp_path / "a.mp3").write_bytes(b"x" * 2048)
        (tmp_path / "sub").mkdir()
        (tmp_path / "sub" / "b.wav").write_bytes(b"x" * 2048)
        (tmp_path / "empty.mp3").write_bytes(b"")
        (tmp_path / "notes.txt").write_bytes(b"x" * 2048)
        files = list_emergency_files(str(tmp_path))
        assert sorted(p.rsplit("/", 1)[-1] for p in files) == ["a.mp3", "b.wav"]

    def test_status_messages(self, tmp_path):
        assert emergency_folder_status("")[0] is False
        assert emergency_folder_status(str(tmp_path))[0] is False
        (tmp_path / "a.mp3").write_bytes(b"x" * 2048)
        assert emergency_folder_status(str(tmp_path))[0] is True


# ── P1-5 / P1-6: encoder resilience ─────────────────────────────────────────
import base64
import json
import threading as _threading
from http.server import BaseHTTPRequestHandler, HTTPServer

from src.backend.services.encoder_resilience import (
    ReconnectPolicy,
    backup_config,
    metadata_request,
    nowplaying_payload,
)
from src.backend.services.streaming_service import StreamingService

PRIMARY = {"servidor_endereco": "main.example", "porta": 8000, "mount_point": "/live",
           "usuario": "source", "senha_stream": "s3cret", "servidor_tipo": "icecast"}


class TestReconnectPolicy:
    def test_exponential_backoff_capped(self):
        p = ReconnectPolicy()
        assert [p.next_delay() for _ in range(9)] == [1, 2, 4, 8, 16, 32, 60, 60, 60]

    def test_backup_after_k_failures_then_alternates(self):
        p = ReconnectPolicy(backup_after=3)
        choices = []
        for _ in range(7):
            p.next_delay()
            choices.append(p.use_backup(True))
        assert choices == [False, False, False, True, False, True, False]
        assert ReconnectPolicy(attempts=10).use_backup(False) is False

    def test_stable_connection_resets(self):
        p = ReconnectPolicy(attempts=5)
        p.connection_ended(5)
        assert p.attempts == 5
        p.connection_ended(31)
        assert p.attempts == 0


class TestBackupConfig:
    def test_none_without_backup(self):
        assert backup_config(PRIMARY) is None

    def test_host_port_mount(self):
        cfg = backup_config({**PRIMARY, "url_backup": "reserva.example:9000/radio"})
        assert (cfg["servidor_endereco"], cfg["porta"], cfg["mount_point"]) == ("reserva.example", 9000, "/radio")
        assert cfg["senha_stream"] == "s3cret"  # inherited

    def test_full_url_with_credentials(self):
        cfg = backup_config({**PRIMARY, "url_backup": "icecast://bk:pw2@10.0.0.9:8010/bk"})
        assert (cfg["usuario"], cfg["senha_stream"], cfg["porta"]) == ("bk", "pw2", 8010)


class TestMetadataRequest:
    def test_icecast_uses_basic_auth_not_url(self):
        req = metadata_request(PRIMARY, "Artista", "Música & Cia")
        assert "s3cret" not in req.url
        assert "mode=updinfo" in req.url and "mount=/live" in req.url
        assert "Artista%20-%20M%C3%BAsica%20%26%20Cia" in req.url
        assert base64.b64decode(req.headers["Authorization"].split()[1]) == b"source:s3cret"

    def test_admin_password_preferred(self):
        req = metadata_request({**PRIMARY, "senha_admin": "adm"}, "A", "B")
        assert base64.b64decode(req.headers["Authorization"].split()[1]) == b"admin:adm"

    def test_shoutcast_password_hidden_in_log(self):
        req = metadata_request({**PRIMARY, "servidor_tipo": "shoutcast"}, "A", "B")
        assert "pass=" in req.url and "s3cret" not in req.describe()

    def test_nothing_without_password_or_song(self):
        assert metadata_request({**PRIMARY, "senha_stream": ""}, "A", "B") is None
        assert metadata_request(PRIMARY, "", "") is None

    def test_sent_to_real_http_server(self):
        seen = {}

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                seen["path"], seen["auth"] = self.path, self.headers.get("Authorization")
                self.send_response(200)
                self.end_headers()

            def log_message(self, *a):
                pass

        server = HTTPServer(("127.0.0.1", 0), Handler)
        t = _threading.Thread(target=server.handle_request, daemon=True)
        t.start()
        cfg = {**PRIMARY, "servidor_endereco": "127.0.0.1", "porta": server.server_address[1]}
        assert StreamingService._send_metadata(metadata_request(cfg, "A", "B")) is True
        t.join(5)
        server.server_close()
        assert seen["path"].startswith("/admin/metadata?mount=/live&mode=updinfo&song=A%20-%20B")
        assert seen["auth"].startswith("Basic ")

    def test_unreachable_server_never_raises(self):
        cfg = {**PRIMARY, "servidor_endereco": "127.0.0.1", "porta": 1}
        assert StreamingService._send_metadata(metadata_request(cfg, "A", "B")) is False


class TestNowPlaying:
    def test_payload_has_no_secrets(self):
        doc = nowplaying_payload("A", "B", 185000, "C", "Rádio X")
        assert doc["song"] == "A - B" and doc["duration_sec"] == 185 and doc["next"] == "C"
        assert not any("senha" in k or "pass" in k for k in doc)

    def test_written_atomically(self, tmp_path, monkeypatch):
        svc = StreamingService.__new__(StreamingService)
        svc._is_connected, svc._active_config = False, None
        monkeypatch.setattr(StreamingService, "NOWPLAYING_PATH", str(tmp_path / "np.json"))
        svc.update_now_playing("A", "B")
        assert json.loads((tmp_path / "np.json").read_text(encoding="utf-8"))["title"] == "B"


class _FakeProcess:
    """Stand-in for the FFmpeg Popen object: dies with ``exit_code``."""
    pid = 4242

    def __init__(self, exit_code):
        self.exit_code = exit_code
        self.stdin = None
        self.stderr = self

    def readline(self):
        return ""

    def poll(self):
        return self.exit_code

    def wait(self, timeout=None):
        return self.exit_code

    def terminate(self):
        pass

    kill = terminate


class TestEncoderReconnectLoop:
    def _service(self, monkeypatch, starts):
        svc = StreamingService.__new__(StreamingService)
        QObject_init = StreamingService.__mro__[1].__init__
        QObject_init(svc)
        svc._is_connected, svc._process, svc._bridge_mixer = False, None, None
        svc._want_connected, svc._primary_config, svc._active_config = True, dict(PRIMARY, url_backup="bk.example"), None
        svc._reconnect = ReconnectPolicy(base_sec=0.01, max_sec=0.02, backup_after=1)
        svc._reconnect_lock, svc._reconnecting, svc._connected_at = _threading.Lock(), False, 0.0
        svc._last_error, svc._config = "", None

        def fake_start(config):
            starts.append(config["servidor_endereco"])
            if len(starts) >= 3:
                svc._is_connected = True
                return True
            return False

        monkeypatch.setattr(svc, "_start_stream", fake_start)
        return svc

    def test_retries_until_connected_switching_to_backup(self, monkeypatch):
        starts = []
        svc = self._service(monkeypatch, starts)
        svc._schedule_reconnect()
        for _ in range(200):
            if svc._is_connected and not svc._reconnecting:
                break
            time.sleep(0.01)
        assert svc._is_connected
        assert starts == ["main.example", "bk.example", "main.example"]

    def test_operator_disconnect_stops_retrying(self, monkeypatch):
        starts = []
        svc = self._service(monkeypatch, starts)
        svc._reconnect = ReconnectPolicy(base_sec=5, max_sec=5)
        svc._schedule_reconnect()
        svc.disconnect_stream()
        time.sleep(0.5)
        assert starts == [] and not svc._want_connected

    def test_crashed_ffmpeg_triggers_reconnect(self, monkeypatch):
        svc = self._service(monkeypatch, [])
        scheduled = []
        monkeypatch.setattr(svc, "_schedule_reconnect", lambda: scheduled.append(True))
        monkeypatch.setattr(svc, "_diag_log", lambda *_: None)
        svc._config = PRIMARY
        svc._process, svc._is_connected = _FakeProcess(exit_code=1), True
        svc._monitor_process()
        assert scheduled == [True] and svc._is_connected is False


# ── P1-7: audio output module ───────────────────────────────────────────────
from src.player.audio_output import choose_aout


class TestAudioOutput:
    def test_per_os_defaults(self):
        assert choose_aout("win32", env={}) == "directsound"
        assert choose_aout("linux", env={}) == "pulse"
        assert choose_aout("darwin", env={}) == "auhal"

    def test_setting_and_env_precedence(self):
        assert choose_aout("win32", setting="mmdevice", env={}) == "mmdevice"
        assert choose_aout("win32", setting="mmdevice", env={"PLAYOUT_AOUT": "headless"}) == "dummy"
        assert choose_aout("linux", setting="auto", env={}) == "pulse"

    def test_unknown_value_falls_back_safely(self):
        assert choose_aout("win32", setting="--evil=1", env={}) == "directsound"


# ── P1-8: atomic persistence ────────────────────────────────────────────────
from datetime import date as _date

from src.utils.atomic_io import atomic_write_json, daily_backup, load_json_with_fallback


class TestAtomicPersistence:
    def test_failed_write_keeps_old_file(self, tmp_path):
        target = tmp_path / "cfg.json"
        atomic_write_json(str(target), {"v": 1})
        with pytest.raises(TypeError):
            atomic_write_json(str(target), {"v": object()})  # not serialisable mid-write
        assert json.loads(target.read_text(encoding="utf-8")) == {"v": 1}
        assert [p.name for p in tmp_path.iterdir()] == ["cfg.json"]  # no temp left behind

    def test_corrupt_file_falls_back_to_backup(self, tmp_path):
        target = tmp_path / "cfg.json"
        atomic_write_json(str(target), {"v": 1})
        daily_backup(str(target), today=_date(2026, 1, 1))
        target.write_text('{"v": 2, ', encoding="utf-8")  # truncated by a power cut
        assert load_json_with_fallback(str(target)) == {"v": 1}

    def test_one_backup_per_day_and_retention(self, tmp_path):
        target = tmp_path / "cfg.json"
        atomic_write_json(str(target), {"v": 1})
        assert daily_backup(str(target), keep=2, today=_date(2026, 1, 1))
        assert daily_backup(str(target), keep=2, today=_date(2026, 1, 1)) is None
        daily_backup(str(target), keep=2, today=_date(2026, 1, 2))
        daily_backup(str(target), keep=2, today=_date(2026, 1, 3))
        assert sorted(p.name for p in (tmp_path / "backups").iterdir()) == [
            "cfg.json.2026-01-02.bak", "cfg.json.2026-01-03.bak"]

    def test_storage_uses_atomic_write(self, tmp_path):
        from src.utils.storage import Storage
        st = Storage.__new__(Storage)
        st.config_dir = tmp_path
        assert st.save("x", {"a": 1}) is True
        assert st.load("x") == {"a": 1}
        assert st.save("x", {"a": 2}) is True  # backs up {"a": 1} first (once a day)
        (tmp_path / "x.json").write_text("{", encoding="utf-8")
        assert st.load("x") == {"a": 1}  # corrupt file: falls back to the daily copy


# ── P1-9: crash resume + process watchdog ───────────────────────────────────
from src.utils.process_watchdog import RestartPolicy, run as run_watchdog
from src.utils.resume_state import load_state, resume_point, save_state


class TestResume:
    def test_resumes_same_item_slightly_earlier(self, tmp_path):
        state_file = str(tmp_path / "resume.json")
        save_state("C:/pl/manha.m3u", 4, 63000, True, path=state_file, now=1000.0)
        assert resume_point(load_state(state_file), "C:/pl/manha.m3u", 10, now=1010.0) == (4, 61000)

    def test_ignores_stale_stopped_or_other_playlist(self, tmp_path):
        state_file = str(tmp_path / "resume.json")
        save_state("C:/pl/a.m3u", 4, 63000, True, path=state_file, now=0.0)
        st = load_state(state_file)
        assert resume_point(st, "C:/pl/a.m3u", 10, now=7 * 3600) is None   # too old
        assert resume_point(st, "C:/pl/b.m3u", 10, now=10) is None         # other playlist
        assert resume_point(st, "C:/pl/a.m3u", 3, now=10) is None          # index gone
        save_state("C:/pl/a.m3u", 4, 63000, False, path=state_file, now=0.0)
        assert resume_point(load_state(state_file), "C:/pl/a.m3u", 10, now=10) is None

    def test_missing_or_corrupt_state(self, tmp_path):
        assert load_state(str(tmp_path / "none.json")) is None
        (tmp_path / "bad.json").write_text("{", encoding="utf-8")
        assert load_state(str(tmp_path / "bad.json")) is None


class TestProcessWatchdog:
    def test_restarts_crashes_and_stops_on_clean_exit(self):
        codes = iter([1, -11, 0])
        sleeps, logs = [], []
        result = run_watchdog(["playout"], spawn=lambda c: next(codes), sleep=sleeps.append,
                              log=logs.append, clock=lambda: 0.0)
        assert result == 0 and sleeps == [2.0, 4.0]

    def test_gives_up_on_crash_storm(self):
        policy = RestartPolicy(max_restarts=3, window_sec=600)
        sleeps = []
        result = run_watchdog(["playout"], policy=policy, spawn=lambda c: 1, sleep=sleeps.append,
                              log=lambda m: None, clock=lambda: 0.0)
        assert result == 1 and len(sleeps) == 3

    def test_old_crashes_leave_the_window(self):
        policy = RestartPolicy(max_restarts=1, window_sec=60)
        assert policy.on_exit(1, now=0) is not None
        assert policy.on_exit(1, now=100) is not None  # first crash expired
        assert policy.on_exit(1, now=101) is None
