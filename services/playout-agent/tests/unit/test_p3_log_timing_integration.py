"""
P3-1 / P3-2 integrados ao runtime: horário fixo hard/soft na playlist ao vivo,
projeção de horários pelo TimingEngine e log do dia gravado no LogStore.

Os testes do Backend usam os mixins reais (timing, handlers, navigation) e o
PlaylistManager real; só o player é falso.
"""

import json
import types
from datetime import datetime, timedelta
from unittest.mock import MagicMock

from src.agent.fixed_time import (
    due_items,
    format_hhmmss,
    parse_hhmmss,
    project_playlist_times,
    set_fixed_time,
)
from src.backend.controllers.playlist_manager import PlaylistManager
from src.spec.log_model import LogStore, TimingMode, migrate_mpl_to_log

NOON = datetime(2026, 12, 14, 12, 0, 0)


def _at(h, m=0, s=0.0):
    return datetime(2026, 12, 14, h, m, 0) + timedelta(seconds=s)


def _playlist(*specs):
    """specs: 'a' (plain item) or ('H', 'hard', '12:00:00')."""
    pl = PlaylistManager()
    for spec in specs:
        name = spec if isinstance(spec, str) else spec[0]
        pl.add(f"/m/{name}.mp3", title=name)
        if not isinstance(spec, str):
            set_fixed_time(pl.items[-1], parse_hhmmss(spec[2]), spec[1])
    pl.current_index = 0
    return pl


# ── regras puras ────────────────────────────────────────────────────────────
class TestFixedTimeRules:
    def test_parse_and_format(self):
        assert parse_hhmmss("12") == 43200
        assert parse_hhmmss("12:30") == 45000
        assert parse_hhmmss("23:59:59") == 86399
        for bad in ("24:00", "12:60", "abc", "", "1:2:3:4"):
            assert parse_hhmmss(bad) is None
        assert format_hhmmss(45030) == "12:30:30"

    def test_hard_fires_within_one_second_and_only_once_a_day(self):
        pl = _playlist("a", ("H", "hard", "12:00:00"))
        assert due_items(pl.items, _at(11, 59, 59.6)) == []
        [due] = due_items(pl.items, _at(12, 0, 0.4))  # 500 ms tick: worst case < 1 s
        assert (due.index, due.mode) == (1, "hard")
        pl.items[1]["fired_date"] = "2026-12-14"
        assert due_items(pl.items, _at(12, 0, 5)) == []
        assert len(due_items(pl.items, datetime(2026, 12, 15, 12, 0, 1))) == 1  # next day again

    def test_windows(self):
        pl = _playlist(("H", "hard", "12:00"), ("S", "soft", "12:00"))
        assert [d.mode for d in due_items(pl.items, _at(12, 0, 29))] == ["hard", "soft"]
        assert [d.mode for d in due_items(pl.items, _at(12, 5))] == ["soft"]  # hard missed after 30 s
        assert due_items(pl.items, _at(12, 31)) == []


class TestSequence:
    def test_sequence_never_plays_a_fixed_item_early(self):
        pl = _playlist("a", ("H", "hard", "12:00"), "b")
        assert pl.get_next_index() == 2
        pl.current_index = 2
        assert pl.get_next_index() == 0  # wraps, still skipping H

    def test_anchor_resumes_sequence_and_is_cleared_by_next_play(self):
        pl = _playlist("a", "b", ("H", "hard", "12:00"), "c")
        pl.current_index = 2  # H on air
        pl.set_sequence_anchor(0)  # it interrupted "a"
        assert pl.get_next_index() == 1
        pl.current_index = 1
        assert pl.sequence_anchor is None and pl.get_next_index() == 3

    def test_shuffle_also_skips_fixed(self):
        pl = _playlist("a", ("H", "soft", "12:00"), "b", "c")
        pl.set_playback_mode(2)
        assert all(pl.get_next_index() != 1 for _ in range(20))


class TestProjection:
    def _items(self, mode):
        pl = _playlist("cur", "b", ("H", mode, "12:01:00"), "c")
        return pl, [100, 300, 120, 200]

    def test_hard_start_cuts_the_item_on_air(self):
        pl, durs = self._items("hard")
        proj = project_playlist_times(pl.items, durs, 0, None, 100, NOON)
        assert proj[0] == (0, 60)  # current trimmed at 12:01:00
        assert proj[2] == (60, 180)  # H exactly on time
        assert proj[1] == (180, 480) and proj[3] == (480, 680)

    def test_soft_start_waits_for_the_item_on_air(self):
        pl, durs = self._items("soft")
        proj = project_playlist_times(pl.items, durs, 0, None, 100, NOON)
        assert proj[0] == (0, 100) and proj[2] == (100, 220)

    def test_no_overlaps_over_a_long_list(self):
        pl = PlaylistManager()
        for i in range(60):
            pl.add(f"/m/{i}.mp3")
        for i, hhmm in ((10, "12:15"), (25, "12:47:30"), (40, "13:00")):
            set_fixed_time(pl.items[i], parse_hhmmss(hhmm), "hard")
        pl.current_index = 0
        proj = project_playlist_times(pl.items, [210] * 60, 0, None, 210, NOON)
        spans = sorted(proj.values())
        assert all(a_end <= b_start + 1e-6 for (_, a_end), (b_start, _) in zip(spans, spans[1:]))
        for i, hhmm in ((10, "12:15"), (25, "12:47:30"), (40, "13:00")):
            assert abs(proj[i][0] - (parse_hhmmss(hhmm) - 43200)) <= 1.0

    def test_formatted_rows_show_fixed_time_and_projected_start(self):
        pl = PlaylistManager()
        pl.add("ai_task://weather", item_type="ai_task", title="Clima")
        pl.add("ai_task://news", item_type="ai_task", title="Jornal")
        set_fixed_time(pl.items[1], parse_hhmmss("23:59:00"), "soft")
        pl.current_index = 0
        player = types.SimpleNamespace(is_playing=False, duration=0, position=0)
        rows = pl.get_playlist_formatted(player)
        assert (rows[1]["fixedTime"], rows[1]["timingMode"]) == ("23:59:00", "soft")
        assert rows[0]["fixedTime"] == "" and rows[1]["startTime"] != "--:--:--"


# ── Backend real (mixins) ───────────────────────────────────────────────────
def _host(tmp_path, *specs, playing=True, mode="AUTO"):
    from src.backend.mixins.handlers import BackendHandlersMixin
    from src.backend.mixins.navigation import BackendNavigationMixin
    from src.backend.mixins.timing import BackendTimingMixin

    class Host(BackendTimingMixin, BackendHandlersMixin, BackendNavigationMixin):
        def _start_item(self, path, category, apply_fade=True):
            self.started.append(path.rsplit("/", 1)[-1][:-4])

    h = Host()
    h.started = []
    h.playlist = _playlist(*specs)
    conf = {"vinhetasEnabled": False, "carimbosEnabled": False}
    h.settings_service = types.SimpleNamespace(get=lambda k, d=None: conf.get(k, d))
    h.player = types.SimpleNamespace(is_playing=playing, is_paused=False)
    h.ai_service = MagicMock()
    h.ai_service.handle_track_ended.return_value = False
    h._controls_locked = False
    h._playout_mode = mode
    h._fetch_elite_markers = lambda p: None
    h._update_info = lambda p: None
    h._sync_playlist_model = lambda: None
    h.playlistChanged = MagicMock()
    h.log_store = LogStore(str(tmp_path / "logs.db"))
    h._timing_now = lambda: NOON
    h.playIndex(0)
    h.started.clear()
    return h


class TestBackendFixedTime:
    def test_hard_cuts_on_time_then_sequence_resumes(self, tmp_path):
        h = _host(tmp_path, "a", ("H", "hard", "12:00"), "b")
        h._timing_tick(_at(11, 59, 59.5))
        assert h.started == []
        h._timing_tick(_at(12, 0, 0.3))
        assert h.started == ["H"]
        h._timing_tick(_at(12, 0, 1))  # fires once
        h._on_track_ended()  # H ends
        assert h.started == ["H", "b"]

    def test_soft_waits_for_the_item_on_air(self, tmp_path):
        h = _host(tmp_path, "a", ("S", "soft", "12:00"), "b")
        h._timing_tick(_at(12, 0, 0.2))
        assert h.started == [] and h.playlist.pending_fixed_ids
        h._on_track_ended()  # "a" ends -> S
        h._on_track_ended()  # S ends -> sequence resumes after "a"
        assert h.started == ["S", "b"]

    def test_hard_never_cuts_another_hard(self, tmp_path):
        h = _host(tmp_path, "a", ("H1", "hard", "12:00"), ("H2", "hard", "12:00:20"), "b")
        h._timing_tick(_at(12, 0, 0.1))
        h._timing_tick(_at(12, 0, 20.1))
        assert h.started == ["H1"]
        h._on_track_ended()
        h._on_track_ended()
        assert h.started == ["H1", "H2", "b"]

    def test_manual_mode_and_stopped_playout_do_not_start_audio(self, tmp_path):
        h = _host(tmp_path, "a", ("H", "hard", "12:00"), mode="MANUAL")
        h._timing_tick(_at(12, 0, 0.1))
        h2 = _host(tmp_path, "a", ("H", "hard", "12:00"), playing=False)
        h2._timing_tick(_at(12, 0, 0.1))
        assert h.started == [] and h2.started == []
        assert h2.playlist.items[1]["fired_date"] == "2026-12-14"

    def test_set_and_clear_fixed_time_slots(self, tmp_path):
        h = _host(tmp_path, "a", "b")
        assert h.setItemFixedTime(1, "25:00", "hard") is False
        assert h.setItemFixedTime(1, "18:00", "nope") is False
        assert h.setItemFixedTime(1, "18:00", "soft") is True
        assert h.isItemFixedTime(1) and h.playlist.get_next_index() == 0
        h.clearItemFixedTime(1)
        assert not h.isItemFixedTime(1) and h.playlist.get_next_index() == 1


class TestDailyLog:
    def test_playlist_is_saved_as_typed_daily_log(self, tmp_path):
        h = _host(tmp_path, "a", ("H", "hard", "12:00"))
        h.playlist.items[0]["category"] = "vinheta"
        h._save_daily_log()
        log = h.log_store.load_log("2026-12-14", "default")
        assert [i.item_type.value for i in log.items] == ["JINGLE", "MUSIC"]
        assert log.items[1].timing_mode == TimingMode.HARD_FIXED
        assert log.items[1].scheduled_time_sec == 43200
        # next day: same playlist items must not collide in log_items
        h._timing_now = lambda: NOON + timedelta(days=1)
        h._save_daily_log()
        assert h.log_store.list_dates("default") == ["2026-12-15", "2026-12-14"]

    def test_mpl_with_fixed_times_migrates_without_loss(self, tmp_path):
        mpl = tmp_path / "dia.mpl"
        mpl.write_text(json.dumps({"version": "2.0", "items": [
            {"path": "/m/a.mp3", "type": "file", "title": "a", "category": "musica"},
            {"path": "/v/voz.mp3", "type": "file", "title": "Voz", "category": "locucao",
             "timing_mode": "soft", "scheduled_time_sec": 68400, "id": "x1"},
        ]}), encoding="utf-8")
        log = migrate_mpl_to_log(str(mpl), "2026-12-14")
        voz = log.items[1]
        assert (voz.item_type.value, voz.timing_mode, voz.scheduled_time_sec) == ("VOICE_TRACK", TimingMode.SOFT_FIXED, 68400)
        assert voz.metadata["legacy"]["id"] == "x1"


def test_backend_class_includes_timing_mixin():
    import ast
    import pathlib
    src = pathlib.Path(__file__).resolve().parents[2] / "src" / "backend"
    backend = ast.parse((src / "backend.py").read_text(encoding="utf-8"))
    bases = next(n for n in backend.body if isinstance(n, ast.ClassDef) and n.name == "Backend").bases
    assert "BackendTimingMixin" in {getattr(b, "id", None) for b in bases}
    assert "self._setup_timing()" in (src / "mixins" / "lifecycle.py").read_text(encoding="utf-8")
    assert "_timing_on_track_ended" in (src / "mixins" / "handlers.py").read_text(encoding="utf-8")
