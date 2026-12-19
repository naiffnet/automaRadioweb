"""
P4-1 — as-run ligado ao runtime.

Cobre o rastreador (AsRunTracker), a fila de envio à API e os pontos de
reprodução REAIS dos mixins do Backend (_start_item, _on_track_ended, stop,
overlays, carimbo, cartucheira), sem placa de som.
"""

import types
from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock

import pytest

from src.agent.as_run import AsRunRecorder
from src.agent.as_run_tracker import AsRunTracker, as_run_category


class _Clock:
    def __init__(self):
        self.t = 1000.0
        self.wall = datetime(2026, 12, 14, 10, 0, tzinfo=timezone.utc)

    def mono(self):
        return self.t

    def now(self):
        return self.wall + timedelta(seconds=self.t - 1000.0)

    def advance(self, sec):
        self.t += sec


def _tracker(tmp_path, meta=None):
    clock = _Clock()
    rec = AsRunRecorder(station_id="rad-1", db_path=str(tmp_path / "as_run.db"))
    meta = meta or {}
    tracker = AsRunTracker(rec, metadata_fn=lambda p: meta.get(p, {}), clock=clock.mono, wall_clock=clock.now)
    return tracker, rec, clock


# ── AsRunTracker ────────────────────────────────────────────────────────────
class TestAsRunTracker:
    def test_category_mapping(self):
        assert as_run_category("musica") == "MUSIC"
        assert as_run_category("vinheta") == "JINGLE"
        assert as_run_category("carimbo") == "SWEEPER"
        assert as_run_category("comercial") == "AD_SPOT"
        assert as_run_category("noticias") == "NEWS"
        assert as_run_category("AD_SPOT") == "AD_SPOT"
        assert as_run_category(None) == "OTHER"
        assert as_run_category("desconhecida") == "OTHER"

    def test_begin_end_records_real_times_and_metadata(self, tmp_path):
        tracker, rec, clock = _tracker(tmp_path, {"/m/a.mp3": {"title": "Canção A", "artist": "Banda", "duration": 200}})
        tracker.begin("main", "/m/a.mp3", "musica")
        clock.advance(180)
        tracker.end("main", "COMPLETED")
        [row] = rec.list_entries()
        assert (row["title"], row["artist"], row["category"]) == ("Canção A", "Banda", "MUSIC")
        assert (row["duration_sec"], row["played_sec"]) == (200, 180)
        assert row["started_at"].startswith("2026-12-14T10:00:00")
        assert row["ended_at"].startswith("2026-12-14T10:03:00")
        assert '"reason": "COMPLETED"' in row["metadata_json"]

    def test_new_item_closes_previous_as_replaced(self, tmp_path):
        tracker, rec, clock = _tracker(tmp_path)
        tracker.begin("main", "/m/a.mp3", "musica")
        clock.advance(20)
        tracker.begin("main", "/m/b.mp3", "musica")
        rows = rec.list_entries()
        assert len(rows) == 1 and '"reason": "REPLACED"' in rows[0]["metadata_json"]
        assert rows[0]["played_sec"] == 20

    def test_paused_time_is_not_counted(self, tmp_path):
        tracker, rec, clock = _tracker(tmp_path)
        tracker.begin("main", "/m/a.mp3", "musica")
        clock.advance(30)
        tracker.pause("main")
        clock.advance(100)
        tracker.resume("main")
        clock.advance(10)
        tracker.end("main")
        assert rec.list_entries()[0]["played_sec"] == 40

    def test_played_never_exceeds_known_duration(self, tmp_path):
        tracker, rec, clock = _tracker(tmp_path, {"/s.mp3": {"duration": 30}})
        tracker.begin("overlay", "/s.mp3", "comercial")
        clock.advance(45)  # crossfade tail / late end signal
        tracker.end("overlay")
        assert rec.list_entries()[0]["played_sec"] == 30

    def test_ad_spot_reconciliation_uses_real_played_time(self, tmp_path):
        tracker, rec, clock = _tracker(tmp_path, {"/s.mp3": {"duration": 30}})
        tracker.begin("overlay", "/s.mp3", "comercial")
        clock.advance(10)
        tracker.end("overlay", "STOPPED")
        row = rec.list_entries(category="AD_SPOT")[0]
        assert row["is_reconciled"] == 0  # 10 s of a 30 s spot is not proof of play

    def test_tick_closes_silent_channel_after_grace(self, tmp_path):
        tracker, rec, clock = _tracker(tmp_path)
        playing = {"v": True}
        tracker.begin("cartridge:2", "/c.mp3", "cartucho", is_active=lambda: playing["v"])
        playing["v"] = False
        clock.advance(1)
        tracker.tick()
        assert tracker.is_open("cartridge:2")  # still in the start grace period
        clock.advance(5)
        tracker.tick()
        assert not tracker.is_open("cartridge:2")
        assert rec.list_entries()[0]["category"] == "CARTRIDGE"

    def test_end_is_idempotent_and_never_raises(self, tmp_path):
        tracker, rec, _ = _tracker(tmp_path)
        assert tracker.end("main") is None
        broken = AsRunTracker(MagicMock(record_immediate=MagicMock(side_effect=OSError("disco cheio"))))
        broken.begin("main", "/x.mp3", "musica")
        assert broken.end("main") is None  # logged, not raised


# ── Fila offline → API ──────────────────────────────────────────────────────
class TestAsRunSync:
    def _rec(self, tmp_path, n=3):
        rec = AsRunRecorder(station_id="rad-1", db_path=str(tmp_path / "as_run.db"))
        for i in range(n):
            rec.record_immediate(title=f"T{i}", category="MUSIC", duration_sec=10, played_sec=10,
                                 started_at=f"2026-12-14T10:0{i}:00+00:00")
        return rec

    def test_permanently_rejected_row_does_not_block_queue(self, tmp_path):
        rec = self._rec(tmp_path)
        answers = iter([201, 400, 201])
        assert rec.sync_pending_to_api("http://api", "tok", sender=lambda u, p, h: next(answers)) == 2
        assert rec.list_unsynced() == []
        states = sorted(r["synced"] for r in rec.list_entries())
        assert states == [1, 1, 2]

    def test_auth_or_server_error_keeps_rows_in_order(self, tmp_path):
        for status in (401, 403, 429, 500, 503):
            rec = self._rec(tmp_path / str(status), n=2)
            assert rec.sync_pending_to_api("http://api", "tok", sender=lambda u, p, h: status) == 0
            assert len(rec.list_unsynced()) == 2

    def test_local_track_id_is_not_sent(self, tmp_path):
        rec = self._rec(tmp_path, n=1)
        sent = []
        rec.sync_pending_to_api("http://api", "tok", sender=lambda u, p, h: sent.append(p) or 201)
        assert "trackId" not in sent[0]  # the API only accepts its own Track ids


# ── Caminhos reais do Backend ───────────────────────────────────────────────
def _host(tmp_path, *, playing=True):
    """Backend parcial com os mixins reais e players falsos."""
    from src.backend.mixins.as_run import BackendAsRunMixin
    from src.backend.mixins.audio_helpers import BackendAudioHelpersMixin
    from src.backend.mixins.handlers import BackendHandlersMixin
    from src.backend.mixins.navigation import BackendNavigationMixin
    from src.backend.mixins.overlay import BackendOverlayMixin

    class Host(BackendAsRunMixin, BackendAudioHelpersMixin, BackendHandlersMixin,
               BackendNavigationMixin, BackendOverlayMixin):
        pass

    clock = _Clock()
    h = Host()
    conf = {"crossfadeMs": 0, "vinhetasEnabled": False, "carimbosEnabled": False}
    h.settings_service = types.SimpleNamespace(get=lambda k, d=None: conf.get(k, d), save=lambda *a: None)
    h.player = types.SimpleNamespace(
        is_playing=playing, is_paused=False, remaining_ms=0,
        crossfade_to=lambda *a: False, set_track_gain_db=lambda g: None,
        play=lambda p, apply_fade=True, start_ms=0: None,
        play_overlay=lambda p, volume=200: True, is_overlay_playing=lambda: True,
        play_tts_aux=lambda p: True, is_tts_aux_playing=lambda: True,
        stop_overlay=lambda: None, stop_bed=lambda: None, stop_tts_aux=lambda: None, stop_bed_aux=lambda: None,
        set_ducking=lambda v: None, is_cartridge_slot_playing=lambda i: True,
    )
    h.indexer = types.SimpleNamespace(get_track_analysis=lambda p: None)
    h.ai_service = MagicMock()
    h.ai_service.handle_track_ended.return_value = True
    h._controls_locked = False
    h._is_news_active = False
    h._is_locutor_mode = False
    h._overlay_timer = MagicMock()
    h._post_news_timer = MagicMock()
    h._audio_ctrl = MagicMock()
    for sig in ("overlayProgress", "overlayTrackFinished", "cartridgeActiveIndexChanged", "cartridgeProgressChanged"):
        setattr(h, sig, MagicMock())
    rec = AsRunRecorder(station_id="rad-1", db_path=str(tmp_path / "ledger.db"))
    h.as_run_recorder = rec
    h.as_run = AsRunTracker(rec, metadata_fn=lambda p: {"title": p.rsplit("/", 1)[-1], "duration": 300},
                            clock=clock.mono, wall_clock=clock.now)
    return h, rec, clock


class TestBackendWiring:
    def test_song_then_natural_end_writes_one_music_row(self, tmp_path):
        h, rec, clock = _host(tmp_path)
        h._start_item("/m/song.mp3", "musica")
        clock.advance(200)
        h._on_track_ended()
        [row] = rec.list_entries()
        assert (row["category"], row["played_sec"]) == ("MUSIC", 200)
        assert '"reason": "COMPLETED"' in row["metadata_json"]

    def test_jingle_between_songs_and_skip(self, tmp_path):
        h, rec, clock = _host(tmp_path)
        h._start_item("/m/song.mp3", "musica")
        clock.advance(100)
        h._on_track_ended()
        h._start_item("/v/vinheta.mp3", "vinheta", apply_fade=False)
        clock.advance(5)
        h._start_item("/m/next.mp3", "musica")  # operator skipped / next item
        cats = [r["category"] for r in rec.list_entries()]
        assert cats == ["MUSIC", "JINGLE"]
        assert '"reason": "REPLACED"' in rec.list_entries()[1]["metadata_json"]

    def test_stop_closes_main_as_stopped(self, tmp_path):
        h, rec, clock = _host(tmp_path)
        h._carimbo_timer = None
        h._start_item("/m/song.mp3", "musica")
        clock.advance(42)
        h.stop()
        [row] = rec.list_entries()
        assert row["played_sec"] == 42 and '"reason": "STOPPED"' in row["metadata_json"]

    def test_pause_via_player_state_is_excluded(self, tmp_path):
        h, rec, clock = _host(tmp_path)
        h._start_item("/m/song.mp3", "musica")
        clock.advance(10)
        h.player.is_paused = True
        h._as_run_on_player_state()
        clock.advance(60)
        h.player.is_paused = False
        h._as_run_on_player_state()
        clock.advance(5)
        h._on_track_ended()
        assert rec.list_entries()[0]["played_sec"] == 15

    def test_scheduled_commercial_overlay_is_ad_spot(self, tmp_path):
        h, rec, clock = _host(tmp_path)
        h.playOverlayFile("/ads/padaria.mp3", "comercial")
        clock.advance(30)
        h._on_overlay_ended()
        [row] = rec.list_entries()
        assert (row["category"], row["source"], row["played_sec"]) == ("AD_SPOT", "OVERLAY", 30)

    def test_carimbo_overlay_is_sweeper(self, tmp_path):
        h, rec, clock = _host(tmp_path)
        h._resolve_carimbo_path = lambda: "/c/carimbo.mp3"
        h._play_carimbo()
        clock.advance(4)
        h._on_overlay_ended()
        assert rec.list_entries()[0]["category"] == "SWEEPER"

    def test_stop_overlay_closes_overlay(self, tmp_path):
        h, rec, clock = _host(tmp_path)
        h.playOverlayFile("/ads/spot.mp3", "comercial")
        clock.advance(3)
        h.stopOverlay()
        [row] = rec.list_entries()
        assert '"reason": "STOPPED"' in row["metadata_json"] and row["is_reconciled"] == 0

    def test_cartridge_slot_is_recorded(self, tmp_path):
        h, rec, clock = _host(tmp_path)
        h._cartridge_ctrl = types.SimpleNamespace(_active_slots=[3])
        h.cartridge = types.SimpleNamespace(get_path=lambda i: "/cart/aplausos.mp3")
        h._as_run_cartridge_started(3)
        assert h.as_run.is_open("cartridge:3")
        h._as_run_cartridge_started(7)  # empty slot: nothing opened
        assert not h.as_run.is_open("cartridge:7")

    def test_partial_hosts_without_as_run_still_play(self):
        """Hooks are optional: a Backend without the mixin must not fail."""
        from src.backend.mixins.as_run import as_run_hook
        as_run_hook(object(), "_as_run_end", "main")  # no AttributeError


def test_backend_class_includes_as_run_mixin():
    """The runtime Backend really carries the as-run wiring (not just the module)."""
    import ast
    import pathlib
    src = pathlib.Path(__file__).resolve().parents[2] / "src" / "backend"
    backend = ast.parse((src / "backend.py").read_text(encoding="utf-8"))
    bases = next(n for n in backend.body if isinstance(n, ast.ClassDef) and n.name == "Backend").bases
    assert "BackendAsRunMixin" in {getattr(b, "id", None) for b in bases}
    assert "self._setup_as_run()" in (src / "mixins" / "lifecycle.py").read_text(encoding="utf-8")
    assert "_as_run_cartridge_started" in (src / "backend.py").read_text(encoding="utf-8")


def test_scheduler_waits_for_each_spot_of_a_block(monkeypatch):
    """D12 de verdade: o 2º spot só entra depois que o 1º para de tocar."""
    from src.modules.scheduler.services import dispatcher as mod

    monkeypatch.setattr(mod.time, "sleep", lambda s: None)
    states = iter([False, True, True, False])  # still loading, playing, playing, ended
    d = mod.EventDispatcher(context=None, backend_ref=None)
    d._call = lambda key, *a: next(states) if key == "core.is_overlay_playing" else None
    d._wait_for_overlay_or_track_end()
    with pytest.raises(StopIteration):
        next(states)  # every state was consumed: it waited for start AND end
