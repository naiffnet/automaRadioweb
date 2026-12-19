"""
Regression tests for the remote-control hardening (S3 in RELATORIO_TECNICO.md).
"""

import pytest

from src.network.remote_security import (
    CommandRejected,
    is_loopback,
    is_loopback_peer,
    resolve_bind_host,
    resolve_command,
    resolve_cors,
    token_matches,
)
from src.agent.dead_air import DeadAirWatchdog


class TestCommandAllowlist:
    def test_allowed_command_is_coerced(self):
        path, args = resolve_command("setVolume", [80.0])
        assert path == "setVolume"
        assert args == [80]

    def test_prev_alias_maps_to_previous(self):
        assert resolve_command("prev", [])[0] == "previous"

    @pytest.mark.parametrize(
        "cmd",
        [
            "sync_service.apply_snapshot",       # only via authenticated master channel
            "settings_service.merge_sync",
            "_apply_settings_runtime",
            "__class__",
            "player._engine.stop",
            "os.system",
            "",
            None,
            123,
        ],
    )
    def test_everything_else_is_rejected(self, cmd):
        with pytest.raises(CommandRejected):
            resolve_command(cmd, [])

    def test_bad_arguments_are_rejected(self):
        with pytest.raises(CommandRejected):
            resolve_command("setVolume", ["loud"])
        with pytest.raises(CommandRejected):
            resolve_command("setVolume", [])
        with pytest.raises(CommandRejected):
            resolve_command("play", "not-a-list")
        with pytest.raises(CommandRejected):
            resolve_command("play", list(range(50)))


class TestBindAndAuth:
    def test_default_bind_is_loopback(self, monkeypatch):
        monkeypatch.delenv("SOCKET_HOST", raising=False)
        host, warning = resolve_bind_host(None, token="")
        assert host == "127.0.0.1"
        assert warning is None

    def test_public_bind_without_token_falls_back_to_loopback(self):
        host, warning = resolve_bind_host("0.0.0.0", token="")
        assert host == "127.0.0.1"
        assert warning

    def test_public_bind_with_token_is_allowed(self):
        host, warning = resolve_bind_host("0.0.0.0", token="s3cret-token")
        assert host == "0.0.0.0"
        assert warning is None

    def test_wildcard_cors_is_refused(self):
        assert resolve_cors("*") is None
        assert resolve_cors("") is None
        assert resolve_cors("http://a.local, http://b.local") == ["http://a.local", "http://b.local"]

    def test_token_matching(self):
        assert token_matches("abc123", {"token": "abc123"})
        assert not token_matches("abc123", {"token": "abc124"})
        assert not token_matches("abc123", {})
        assert not token_matches("abc123", None)
        assert not token_matches("", {"token": ""}), "no configured token never authenticates remote peers"

    def test_loopback_detection(self):
        assert is_loopback("127.0.0.1")
        assert is_loopback("::1")
        assert not is_loopback("192.168.0.10")
        assert is_loopback_peer({"REMOTE_ADDR": "127.0.0.1"})
        assert not is_loopback_peer({"REMOTE_ADDR": "10.0.0.5"})


class TestDeadAirHonesty:
    def test_blind_meter_never_fakes_level(self):
        wd = DeadAirWatchdog(is_playing_fn=lambda: True, get_level_fn=lambda: None)
        res = wd.check_once()
        assert res["meter_available"] is False
        assert res["level"] is None
        assert res["dead_air_event_fired"] is False

    def test_silence_counted_in_seconds_not_checks(self):
        fired = []
        wd = DeadAirWatchdog(
            is_playing_fn=lambda: True,
            get_level_fn=lambda: 0.0,
            on_dead_air_fn=fired.append,
            silence_timeout_sec=5,
            check_interval_sec=0.5,
        )
        for _ in range(9):  # 4.5 s of silence
            wd.check_once()
        assert not fired
        wd.check_once()  # 5.0 s
        assert fired == [5]


class TestNoFabricatedNews:
    def test_news_block_skipped_when_feeds_fail(self, monkeypatch):
        from src.agent.content_worker import ContentWorker

        worker = ContentWorker(tts_manager=object())  # TTS must never be reached
        monkeypatch.setattr(worker, "fetch_rss_news", lambda *_a, **_k: [])
        assert worker.produce_news_block() is None
