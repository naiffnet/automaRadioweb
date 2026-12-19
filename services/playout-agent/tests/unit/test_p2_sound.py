"""Phase P2 (professional sound) - docs/PLANO_PLAYOUT_PROFISSIONAL.md section 5."""

import math
import wave

import numpy as np
import pytest

from src.audio.analysis import (
    analyze_file,
    analyze_samples,
    detect_cues,
    integrated_loudness,
    k_weighting_gain_db,
    level_envelope_db,
    playback_gain_db,
    true_peak_dbtp,
)

FS = 48000


def sine(freq, seconds, amp_dbfs, fs=FS, channels=2, phase=0.0):
    t = np.arange(int(seconds * fs)) / fs
    x = (10 ** (amp_dbfs / 20)) * np.sin(2 * np.pi * freq * t + phase)
    return np.stack([x] * channels, axis=1) if channels > 1 else x


def silence(seconds, fs=FS, channels=2):
    return np.zeros((int(seconds * fs), channels))


# ── P2-1: loudness ──────────────────────────────────────────────────────────
class TestLoudness:
    def test_k_weighting_shape(self):
        assert k_weighting_gain_db(997) == pytest.approx(0.69, abs=0.05)   # spec reference
        assert k_weighting_gain_db(10000) == pytest.approx(4.0, abs=0.3)   # high shelf
        assert k_weighting_gain_db(20) < -3                                 # high-pass

    def test_stereo_sine_minus_20_dbfs_is_minus_20_lufs(self):
        assert integrated_loudness(sine(997, 10, -20), FS) == pytest.approx(-20.0, abs=0.1)

    def test_single_channel_full_scale_is_minus_3_lufs(self):
        x = np.stack([sine(997, 5, 0, channels=1), np.zeros(5 * FS)], axis=1)
        assert integrated_loudness(x, FS) == pytest.approx(-3.01, abs=0.1)

    def test_other_sample_rate(self):
        assert integrated_loudness(sine(997, 6, -23, fs=44100), 44100) == pytest.approx(-23.0, abs=0.1)

    def test_silence_is_gated_out(self):
        x = np.concatenate([silence(20), sine(997, 10, -20)])
        assert integrated_loudness(x, FS) == pytest.approx(-20.0, abs=0.1)
        assert integrated_loudness(silence(5), FS) is None

    def test_relative_gate_ignores_quiet_passage(self):
        loud, quiet = sine(997, 10, -20), sine(997, 10, -45)
        assert integrated_loudness(np.concatenate([loud, quiet]), FS) == pytest.approx(-20.0, abs=0.2)

    def test_true_peak_above_sample_peak(self):
        # fs/4 sine phase-shifted by 45 degrees: samples never hit the crest (-3 dB below it)
        x = sine(FS / 4, 1, 0, channels=1, phase=math.pi / 4)
        assert float(np.max(np.abs(x))) == pytest.approx(10 ** (-3.01 / 20), abs=1e-3)
        assert true_peak_dbtp(x) == pytest.approx(0.0, abs=0.3)

    def test_gain_respects_true_peak_ceiling(self):
        assert playback_gain_db(-20.0, -10.0, target_lufs=-16) == 4.0
        assert playback_gain_db(-20.0, -2.0, target_lufs=-16) == 1.0     # ceiling -1 dBTP
        assert playback_gain_db(-10.0, -0.1, target_lufs=-23) == -13.0
        assert playback_gain_db(None, -3.0) == 0.0                          # unknown: no change


# ── P2-2: cues ──────────────────────────────────────────────────────────────
class TestCues:
    def _track(self):
        # 1.5 s silence, 2 s quiet intro (-20), 10 s full (-8), 4 s fade to silence, 1 s silence
        fade = sine(440, 4, -8) * np.linspace(1, 0, 4 * FS)[:, None] ** 3
        return np.concatenate([silence(1.5), sine(440, 2, -20), sine(440, 10, -8), fade, silence(1)])

    def test_cue_in_segue_intro(self):
        cue_in, segue, intro = detect_cues(level_envelope_db(self._track(), FS))
        assert cue_in == pytest.approx(1500, abs=20)
        # cube fade: -30 dB relative to -8 dBFS... level is -30 dBFS where (1-t)^3 = 10^(-22/20)
        expected_segue = 13500 + 4000 * (1 - 10 ** (-22 / 60))
        assert segue == pytest.approx(expected_segue, abs=60)
        assert 3000 <= intro <= 4000   # the full arrangement starts at 3.5 s

    def test_silent_file(self):
        assert detect_cues(level_envelope_db(silence(2), FS)) == (0, 2000, 0)

    def test_analyze_samples_bundle(self):
        result = analyze_samples(self._track(), FS)
        assert result.duration_ms == 18500
        assert result.lufs == pytest.approx(-8.0, abs=1.5)
        assert result.true_peak_dbtp <= -7.9

    def test_analyze_real_wav_file(self, tmp_path):
        path = tmp_path / "tone.wav"
        pcm = (sine(997, 4, -20) * 32767).astype("<i2")
        with wave.open(str(path), "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(44100)
            w.writeframes(pcm.tobytes())
        result = analyze_file(str(path))
        assert result["lufs"] == pytest.approx(-20.0, abs=0.2)
        assert analyze_file(str(tmp_path / "missing.mp3")) is None


# ── P2-1 / P2-2: indexer storage ────────────────────────────────────────────
import sqlite3
import types

from src.audio.analysis import ANALYSIS_VERSION, vu_levels
from src.backend.services.media_index_service import MediaIndexService


def _write_wav(path, seconds=2, amp_dbfs=-20, fs=44100):
    pcm = (sine(997, seconds, amp_dbfs, fs=fs) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(fs)
        w.writeframes(pcm.tobytes())


class TestIndexerAnalysis:
    def _index(self, tmp_path):
        idx = MediaIndexService.__new__(MediaIndexService)
        idx.db_path = str(tmp_path / "media.db")
        MediaIndexService._init_db(idx)
        return idx

    def test_pending_store_and_read_back(self, tmp_path):
        idx = self._index(tmp_path)
        with sqlite3.connect(idx.db_path) as conn:
            conn.execute("INSERT INTO media (path, filename) VALUES ('C:/a.mp3', 'a.mp3'), ('C:/b.wma', 'b.wma')")
            assert sorted(idx.pending_analysis(conn)) == ["C:/a.mp3", "C:/b.wma"]
            idx.store_analysis(conn, "C:/a.mp3", {"lufs": -9.5, "true_peak_dbtp": -0.4, "cue_in_ms": 120,
                                                  "segue_ms": 201000, "intro_ms": 8000})
            idx.store_analysis(conn, "C:/b.wma", None)  # not decodable: marked, never retried
            assert idx.pending_analysis(conn) == []
        got = idx.get_track_analysis("C:\\a.mp3")
        assert got == {"lufs": -9.5, "true_peak_dbtp": -0.4, "cue_in_ms": 120, "segue_ms": 201000, "intro_ms": 8000}
        assert idx.get_track_analysis("C:/b.wma")["lufs"] is None
        assert idx.get_track_analysis("C:/none.mp3") is None

    def test_old_database_is_migrated(self, tmp_path):
        db = tmp_path / "media.db"
        with sqlite3.connect(db) as conn:
            conn.execute("CREATE TABLE media (path TEXT PRIMARY KEY, filename TEXT, title TEXT, artist TEXT, "
                         "album TEXT, duration TEXT, last_modified REAL)")
        idx = MediaIndexService.__new__(MediaIndexService)
        idx.db_path = str(db)
        MediaIndexService._init_db(idx)
        cols = {r[1] for r in sqlite3.connect(db).execute("PRAGMA table_info(media)")}
        assert {"lufs", "true_peak", "cue_in_ms", "segue_ms", "analysis_version"} <= cols

    def test_worker_function_on_real_file(self, tmp_path):
        from src.backend.services.media_index_service import _safe_analyze
        _write_wav(tmp_path / "t.wav")
        assert _safe_analyze(str(tmp_path / "t.wav"))["lufs"] == pytest.approx(-20.0, abs=0.2)
        assert _safe_analyze(str(tmp_path / "x.m4a")) is None

    def test_vu_levels_without_ffmpeg(self, tmp_path):
        _write_wav(tmp_path / "t.wav", seconds=1, amp_dbfs=-20)
        levels = vu_levels(str(tmp_path / "t.wav"), 100)
        assert len(levels) == 10
        # RMS of a -20 dBFS sine = 0.0707, x8 = 0.566 (below the saturation knee)
        assert levels[5][0] == pytest.approx(0.566, abs=0.01)
        assert vu_levels("ai_task://news") is None


# ── P2-3 / P2-5: transitions, decks and ducking ─────────────────────────────
from src.audio.transitions import (
    CrossfadeState,
    DuckEnvelope,
    fade_in_gain,
    fade_out_gain,
    plan_transition,
)
from src.player.mixins.vlc_mixer import EngineVLCMixerMixin


class TestCurves:
    def test_equal_power_keeps_energy(self):
        for t in (0.0, 0.25, 0.5, 0.75, 1.0):
            assert fade_out_gain(t) ** 2 + fade_in_gain(t) ** 2 == pytest.approx(1.0)

    def test_endpoints_all_curves(self):
        for curve in ("linear", "equal_power", "s_curve"):
            assert fade_out_gain(0, curve) == pytest.approx(1) and fade_out_gain(1, curve) == pytest.approx(0)
            assert fade_in_gain(0, curve) == pytest.approx(0) and fade_in_gain(1, curve) == pytest.approx(1)


class TestPlanTransition:
    def test_music_to_music_overlaps(self):
        tr = plan_transition("musica", "musica", outgoing_remaining_ms=4000, crossfade_ms=1500)
        assert (tr.fade_out_ms, tr.fade_in_ms, tr.hold_out) == (1500, 1500, False)

    def test_short_tail_limits_fade_out(self):
        tr = plan_transition("musica", "musica", outgoing_remaining_ms=600, crossfade_ms=1500)
        assert tr.fade_out_ms == 600 and tr.fade_in_ms == 600

    def test_jingle_starts_at_full_level(self):
        tr = plan_transition("musica", "vinheta", 5000, 1500)
        assert tr.fade_in_ms == 0 and tr.fade_out_ms == 1500

    def test_jingle_tail_is_not_faded(self):
        assert plan_transition("carimbo", "musica", 800, 1500).hold_out is True

    def test_cut_when_nothing_on_air_or_disabled(self):
        assert plan_transition("musica", "musica", 4000, 1500, outgoing_playing=False).is_cut
        assert plan_transition("musica", "musica", 4000, 0).is_cut
        assert plan_transition(None, "musica", 0, 1500).is_cut

    def test_crossfade_timeline(self):
        st = CrossfadeState(plan_transition("musica", "musica", 4000, 1000))
        assert st.gains(0)[:2] == (pytest.approx(1.0), pytest.approx(0.0))
        out_g, in_g, out_done, in_done = st.gains(500)
        assert out_g == pytest.approx(in_g) and not out_done
        assert st.gains(1000)[2:] == (True, True)


class TestDuckEnvelope:
    def test_attack_and_release_ramps(self):
        env = DuckEnvelope(depth_db=-12, attack_ms=300, release_ms=600)
        env.set_active(True, 0)
        assert env.update(150) == pytest.approx(10 ** (-6 / 20))     # halfway in dB
        assert env.update(300) == pytest.approx(10 ** (-12 / 20)) and env.settled
        env.set_active(False, 300)
        assert env.update(600) == pytest.approx(10 ** (-6 / 20))     # release is slower
        assert env.update(900) == pytest.approx(1.0) and env.settled

    def test_instant_when_no_ramp(self):
        env = DuckEnvelope(depth_db=-9, attack_ms=0, release_ms=0)
        env.set_active(True, 0)
        assert env.update(0) == pytest.approx(10 ** (-9 / 20))


class _FakeDeck:
    def __init__(self, name):
        self.name, self.volume, self.playing, self.stopped = name, None, False, 0

    def audio_set_volume(self, v):
        self.volume = v

    def stop(self):
        self.playing, self.stopped = False, self.stopped + 1

    def play(self):
        self.playing = True


class _FakeTimer:
    def __init__(self):
        self.running = False

    def stop(self):
        self.running = False

    def start(self, *_):
        self.running = True

    def isActive(self):
        return self.running


class _Engine(EngineVLCMixerMixin):
    def __init__(self):
        self._player_a, self._player_b = _FakeDeck("A"), _FakeDeck("B")
        self.player = self._player_a
        self._master_volume, self._fade_multiplier, self._ducking_multiplier = 100, 1.0, 1.0
        self._fade_timer, self._mix_timer = _FakeTimer(), _FakeTimer()
        self._streaming_ports = {"player_a": 12001, "player_b": 12002}
        self.loaded, self.clock, self.sunk = [], 0.0, []
        self.deck_gain_sink = self.sunk.append

    def _now_ms(self):
        return self.clock

    def load(self, path, source_id=None, start_ms=0):
        self.player = self._player_b if source_id == "player_b" else self._player_a
        self.loaded.append((path, source_id, start_ms))
        return True


class TestDecks:
    def test_track_gain_applies_only_to_its_deck(self):
        eng = _Engine()
        eng.set_track_gain_db(-6.0)
        # VLC is cubic: -6 dB of amplitude = 100 x 0.501^(1/3) = 79 %
        assert eng._player_a.volume == 79 and eng._player_b.volume == 100

    def test_boost_goes_above_100_with_cubic_mapping(self):
        eng = _Engine()
        eng.set_track_gain_db(+6.0)
        assert eng._player_a.volume == 126           # +6 dB real (VLC: 126 % = +6.02 dB)
        eng._master_volume = 50
        eng.set_track_gain_db(+6.0)
        assert eng._player_a.volume == 63
        eng._master_volume = 100
        eng.set_track_gain_db(+30.0)
        assert eng._player_a.volume == 200           # VLC maximum

    def test_crossfade_runs_on_free_deck_and_stops_old(self):
        eng = _Engine()
        eng._player_a.playing = True
        tr = plan_transition("musica", "musica", 5000, 1000)
        assert eng.crossfade_to("next.mp3", tr, gain_db=-6.0, start_ms=250)
        assert eng.loaded == [("next.mp3", "player_b", 250)] and eng.player is eng._player_b
        assert eng._player_b.playing and eng._player_b.volume == 0 and eng._player_a.volume == 100
        eng.clock = 500
        eng._mix_tick()
        assert 0 < eng._player_a.volume < 100 and 0 < eng._player_b.volume < 79
        eng.clock = 1000
        eng._mix_tick()
        assert eng._player_a.stopped == 1 and eng._player_b.volume == 79 and not eng.is_crossfading()
        assert eng.sunk[-1] == {12001: 1.0, 12002: pytest.approx(0.501, abs=0.001)}  # encoder mixer gains

    def test_next_crossfade_goes_back_to_deck_a(self):
        eng = _Engine()
        tr = plan_transition("musica", "musica", 5000, 1000)
        eng.crossfade_to("2.mp3", tr)
        eng.clock = 1000
        eng._mix_tick()
        eng.crossfade_to("3.mp3", tr)
        assert eng.loaded[-1][1] == "player_a" and eng.player is eng._player_a

    def test_ramped_ducking_on_decks(self):
        eng = _Engine()
        eng.configure_ducking(-12, attack_ms=300, release_ms=300)
        eng.set_ducking(True)
        eng.clock = 300
        eng._mix_tick()
        assert eng._player_a.volume == round(100 * 10 ** (-12 / 60))  # -12 dB real on VLC's cubic curve
        assert not eng._mix_timer.isActive()  # settled: timer stops


class TestStartItem:
    def _backend(self, analysis, playing=True, crossfade_ok=True, settings=None):
        from src.backend.mixins.audio_helpers import BackendAudioHelpersMixin
        calls = []
        player = types.SimpleNamespace(
            is_playing=playing, remaining_ms=30000,
            crossfade_to=lambda *a: calls.append(("xfade",) + a) or crossfade_ok,
            set_track_gain_db=lambda g: calls.append(("gain", g)),
            play=lambda p, apply_fade=True, start_ms=0: calls.append(("play", p, start_ms)),
        )
        conf = {"crossfadeMs": 1500, **(settings or {})}
        be = types.SimpleNamespace(
            player=player, indexer=types.SimpleNamespace(get_track_analysis=lambda p: analysis),
            settings_service=types.SimpleNamespace(get=lambda k, d=None: conf.get(k, d)),
            _current_category="musica")
        return BackendAudioHelpersMixin._start_item.__get__(be), calls

    def test_crossfade_with_loudness_gain_and_cue_in(self):
        start, calls = self._backend({"lufs": -10.0, "true_peak_dbtp": -8.0, "cue_in_ms": 300})
        assert start("b.mp3", "musica") == "crossfade"
        _, path, tr, gain, cue = calls[0]
        assert (path, gain, cue, tr.fade_out_ms) == ("b.mp3", -4.0, 300, 1500)  # target -14 LUFS

    def test_cut_when_stopped_uses_gain_and_cue(self):
        start, calls = self._backend({"lufs": -10.0, "true_peak_dbtp": -8.0, "cue_in_ms": 300}, playing=False)
        assert start("b.mp3", "musica") == "cut"
        assert calls == [("gain", -4.0), ("play", "b.mp3", 300)]

    def test_unanalysed_track_plays_unchanged(self):
        start, calls = self._backend(None, playing=False)
        start("b.mp3", "musica")
        assert calls == [("gain", 0.0), ("play", "b.mp3", 0)]

    def test_normalisation_can_be_disabled(self):
        start, calls = self._backend({"lufs": -10.0, "true_peak_dbtp": -8.0, "cue_in_ms": 0}, playing=False,
                                     settings={"loudnessNormalization": False})
        start("b.mp3", "musica")
        assert calls[0] == ("gain", 0.0)


# ── P2-4: cue editor backend ────────────────────────────────────────────────
from src.audio.analysis import waveform_peaks


class TestCueEditorBackend:
    def test_waveform_peaks(self, tmp_path):
        _write_wav(tmp_path / "t.wav", seconds=2, amp_dbfs=-6)
        peaks = waveform_peaks(str(tmp_path / "t.wav"), points=100)
        assert len(peaks) == 100 and max(peaks) == pytest.approx(0.5, abs=0.02)
        assert waveform_peaks(str(tmp_path / "missing.wav")) is None

    def test_manual_cues_survive_reanalysis(self, tmp_path):
        idx = TestIndexerAnalysis()._index(tmp_path)
        with sqlite3.connect(idx.db_path) as conn:
            conn.execute("INSERT INTO media (path, filename) VALUES ('C:/a.mp3', 'a.mp3')")
        assert idx.save_manual_cues("C:/a.mp3", 500, 9000, 180000)
        assert not idx.save_manual_cues("C:/a.mp3", 9000, 500, 180000)   # invalid order
        with sqlite3.connect(idx.db_path) as conn:
            idx.store_analysis(conn, "C:/a.mp3", {"lufs": -9.0, "true_peak_dbtp": -1.0, "cue_in_ms": 10,
                                                  "segue_ms": 170000, "intro_ms": 4000})
        got = idx.get_track_analysis("C:/a.mp3")
        assert (got["cue_in_ms"], got["intro_ms"], got["segue_ms"], got["lufs"]) == (500, 9000, 180000, -9.0)


# ── P2-6: imaging rules ─────────────────────────────────────────────────────
from datetime import datetime, timedelta

from src.audio.imaging_rules import ImagingRule, Rotation, in_bands, parse_hour_bands


def _simulate(rule, hours=3, song_min=3.5, start=datetime(2026, 12, 14, 6, 0)):
    """Songs back to back; returns the times a jingle was inserted."""
    now, inserted = start, []
    while now < start + timedelta(hours=hours):
        now += timedelta(minutes=song_min)
        rule.song_finished("musica")
        if rule.is_due(now, "musica"):
            rule.played(now)
            inserted.append(now)
    return inserted


class TestImagingRules:
    def test_default_is_every_song(self):
        assert len(_simulate(ImagingRule(every_songs=1), hours=1, song_min=6)) == 10

    def test_every_three_songs_over_three_hours(self):
        got = _simulate(ImagingRule(every_songs=3))
        assert len(got) == len(range(3, 52, 3))   # 51 songs in 3 h -> 17 jingles
        assert all((b - a) == timedelta(minutes=10.5) for a, b in zip(got, got[1:]))

    def test_every_fifteen_minutes(self):
        got = _simulate(ImagingRule(every_songs=0, every_minutes=15))
        assert all((b - a) >= timedelta(minutes=15) for a, b in zip(got, got[1:]))
        assert 10 <= len(got) <= 12

    def test_min_gap_wins_over_counter(self):
        got = _simulate(ImagingRule(every_songs=1, min_gap_minutes=20))
        assert all((b - a) >= timedelta(minutes=20) for a, b in zip(got, got[1:]))

    def test_hour_bands(self):
        rule = ImagingRule(every_songs=1, hour_bands=parse_hour_bands("07-08"))
        got = _simulate(rule)  # 06:00-09:00
        assert got and all(t.hour == 7 for t in got)
        assert in_bands(23, parse_hour_bands("22-02")) and in_bands(1, parse_hour_bands("22-02"))
        assert not in_bands(12, parse_hour_bands("22-02"))
        assert parse_hour_bands("x, 25-3, 6-10") == [(6, 10)]

    def test_only_before_music(self):
        rule = ImagingRule(every_songs=1)
        rule.song_finished("musica")
        assert not rule.is_due(datetime(2026, 1, 1, 10), "comercial")

    def test_from_settings(self):
        conf = {"vinhetasEveryNSongs": 4, "vinhetasEveryMinutes": 0, "vinhetasHours": "06-10"}
        rule = ImagingRule.from_settings(lambda k, d=None: conf.get(k, d), "vinhetas")
        assert (rule.every_songs, rule.hour_bands) == (4, [(6, 10)])

    def test_rotation_never_repeats_before_cycle(self):
        import random as _r
        rot = Rotation(_r.Random(1))
        files = ["a", "b", "c", "d"]
        picks = [rot.pick(files) for _ in range(40)]
        for i in range(0, 40, 4):
            assert sorted(picks[i:i + 4]) == files
        assert all(a != b for a, b in zip(picks, picks[1:]))
        assert rot.pick([]) is None


# ── P2-7: cartridge ─────────────────────────────────────────────────────────
class TestCartridge:
    def _ctrl(self, tmp_path, path):
        from src.backend.controllers.cartridge_controller import CartridgeController
        played = []
        ctrl = CartridgeController.__new__(CartridgeController)
        QObject_init = CartridgeController.__mro__[1].__init__
        QObject_init(ctrl)
        ctrl.cartridge = types.SimpleNamespace(get_path=lambda i: path, get_slots_info=lambda: [{"path": path}])
        ctrl.player = types.SimpleNamespace(play_cartridge=lambda p, volume: played.append((p, volume)) or True)
        ctrl._active_index, ctrl._progress = -1, 0.0
        ctrl._volume_cache, ctrl._pending, ctrl.target_lufs = {}, set(), -16.0
        return ctrl, played

    def test_click_uses_precomputed_gain_fast(self, tmp_path):
        import time as _t
        path = str(tmp_path / "loud.wav")
        _write_wav(tmp_path / "loud.wav", seconds=3, amp_dbfs=-6)    # about -6 LUFS
        ctrl, played = self._ctrl(tmp_path, path)
        ctrl._prepare(path, background=False)
        t0 = _t.perf_counter()
        ctrl.play_slot(0)
        assert (_t.perf_counter() - t0) < 0.1
        assert played[0][1] == round(100 * 10 ** (-10 / 20))         # -16 target -> -10 dB

    def test_unknown_file_plays_unchanged(self, tmp_path):
        ctrl, played = self._ctrl(tmp_path, str(tmp_path / "x.m4a"))
        ctrl.play_slot(0)
        assert played[0][1] == 100


class TestAnalysisPriority:
    def test_playlist_tracks_first(self, tmp_path):
        idx = TestIndexerAnalysis()._index(tmp_path)
        with sqlite3.connect(idx.db_path) as conn:
            conn.executemany("INSERT INTO media (path, filename) VALUES (?, ?)",
                             [(f"C:/lib/{i}.mp3", f"{i}.mp3") for i in range(50)])
            idx.request_analysis(["C:\\lib\\42.mp3", "C:/lib/7.mp3", "ai_task://news", "C:/lib/none.mp3"])
            assert idx.pending_analysis(conn, limit=20) == ["C:/lib/42.mp3", "C:/lib/7.mp3"]
            assert len(idx.pending_analysis(conn, limit=20)) == 20   # then the library


@pytest.mark.skipif(__import__("sys").platform != "win32", reason="Windows priority classes")
def test_analysis_worker_runs_below_normal_priority():
    import ctypes
    import subprocess
    import sys
    code = ("from src.backend.services.media_index_service import _lower_priority; _lower_priority(); "
            "import ctypes; print(ctypes.windll.kernel32.GetPriorityClass(ctypes.c_void_p(-1)))")
    out = subprocess.run([sys.executable, "-W", "ignore", "-c", code], capture_output=True, text=True, timeout=60)
    assert out.stdout.strip().splitlines()[-1] == str(0x4000)   # BELOW_NORMAL_PRIORITY_CLASS


class TestCartridgeMultiPageAndHook:
    def test_multipage_and_legacy_migration(self, tmp_path):
        import json
        from src.backend.services.cartridge_service import CartridgeService

        path = tmp_path / "cart.json"
        # Legacy single-page file
        path.write_text(json.dumps({"slots": [{"path": "a.mp3", "name": "a.mp3", "color": "#112233"}]}), encoding="utf-8")
        svc = CartridgeService(str(path))
        assert svc.get_path(0) == "a.mp3"
        assert svc.page_count >= 5

        svc.set_page(2)
        assert svc.current_page == 2
        assert svc.get_path(0) == ""
        svc.load(0, "p2_slot0.mp3")
        assert svc.get_path(0) == "p2_slot0.mp3"

        # Reload preserves pages
        svc2 = CartridgeService(str(path))
        assert svc2.current_page == 2
        assert svc2.get_path(0) == "p2_slot0.mp3"
        svc2.set_page(0)
        assert svc2.get_path(0) == "a.mp3"

    def test_four_simultaneous_and_hook_mode(self, tmp_path):
        from unittest.mock import MagicMock
        from src.backend.controllers.cartridge_controller import CartridgeController
        from src.backend.services.cartridge_service import CartridgeService

        svc = CartridgeService(str(tmp_path / "cart.json"))
        for i in range(5):
            svc.load(i, f"jingle_{i}.mp3")

        calls = []
        player = MagicMock()
        def fake_play(path, volume=100, slot_index=-1, hook_start_ms=0, hook_end_ms=0):
            calls.append((path, slot_index, hook_start_ms, hook_end_ms))
            return True
        player.play_cartridge.side_effect = fake_play

        ctrl = CartridgeController(player, svc, MagicMock())
        ctrl.set_hook_mode(True)
        assert ctrl.hook_mode is True

        for i in range(4):
            ctrl.play_slot(i)
        assert len(ctrl.active_slots) == 4
        assert calls[-1][3] > 0  # hook_end_ms passed

        # 5th slot caps simultaneous list at 4
        ctrl.play_slot(4)
        assert len(ctrl.active_slots) == 4
        assert 4 in ctrl.active_slots

        ctrl.stop_slot(4)
        assert 4 not in ctrl.active_slots


def test_cue_editor_qml_present():
    from pathlib import Path
    qml = Path(__file__).resolve().parents[2] / "src" / "qml" / "components" / "CueEditorDialog.qml"
    assert qml.exists()
    text = qml.read_text(encoding="utf-8")
    assert "getWaveform" in text and "saveCuePoints" in text

