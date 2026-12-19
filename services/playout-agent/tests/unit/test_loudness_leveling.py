"""Todas as músicas no mesmo volume, puxando para cima sem distorcer (15/12/2026).

Problemas encontrados:
1. O VLC aplica o volume em curva cúbica (medido: 50 % = -18 dB, 126 % = +6 dB),
   mas o ganho era passado como linear: -6 dB virava -18 dB.
2. Reforço de música baixa travava em 100 %: baixa nunca subia.
3. Só 12 das 26 mil músicas da pasta tinham medição: a fila agora mede as
   próximas faixas antes de tocar (e a que entrou sem medição é ajustada no ar).
"""

import math
import os
import threading
import time
import types
import wave

import numpy as np
import pytest

from src.audio.analysis import analyze_file
from src.backend.controllers.playlist_manager import PlaylistManager
from src.backend.mixins.loudness_prep import (
    BackendLoudnessPrepMixin,
    loudness_gain_db,
    upcoming_indices,
)
from src.backend.services.media_index_service import MediaIndexService
from src.player.mixins.vlc_mixer import EngineVLCMixerMixin, vlc_volume

SETTINGS = {"loudnessNormalization": True, "loudnessTarget": -14.0, "truePeakCeiling": -1.0}


def _settings(extra=None):
    conf = dict(SETTINGS, **(extra or {}))
    return types.SimpleNamespace(get=lambda k, d=None: conf.get(k, d))


def _sine_wav(path, peak_dbfs, seconds=3.0, sr=48000):
    amp = 10 ** (peak_dbfs / 20)
    t = np.arange(int(seconds * sr)) / sr
    x = (amp * np.sin(2 * np.pi * 440 * t) * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(np.repeat(x, 2).tobytes())
    return str(path).replace("\\", "/")


# ── Curva do VLC ────────────────────────────────────────────────────────────
def test_vlc_volume_follows_the_cubic_curve():
    assert vlc_volume(100, 1.0) == 100
    assert vlc_volume(100, 10 ** (-18 / 20)) == 50          # -18 dB real = 50 %
    assert vlc_volume(100, 10 ** (6 / 20)) == 126           # +6 dB real = 126 %
    assert vlc_volume(80, 1.0, fade=0.5) == 40              # master e fade na escala do VLC
    assert vlc_volume(100, 100.0) == 200                    # teto do VLC
    assert vlc_volume(100, 0.0) == 0


# ── Ganho: alvo sem passar do pico ──────────────────────────────────────────
def test_quiet_and_loud_tracks_meet_at_the_target(tmp_path):
    quiet = analyze_file(_sine_wav(tmp_path / "baixa.wav", -20))
    loud = analyze_file(_sine_wav(tmp_path / "alta.wav", -4))
    g_quiet = loudness_gain_db(quiet, _settings())
    g_loud = loudness_gain_db(loud, _settings())
    assert g_quiet > 0 > g_loud
    assert quiet["lufs"] + g_quiet == pytest.approx(-14.0, abs=0.1)
    assert loud["lufs"] + g_loud == pytest.approx(-14.0, abs=0.1)


def test_boost_never_pushes_the_peak_over_the_ceiling():
    # Música baixa (-22 LUFS) mas com pico alto (-3 dBTP): só sobe até o teto
    gain = loudness_gain_db({"lufs": -22.0, "true_peak_dbtp": -3.0}, _settings())
    assert gain == pytest.approx(2.0)
    assert -3.0 + gain <= -1.0
    assert loudness_gain_db({"lufs": -22.0, "true_peak_dbtp": -3.0},
                            _settings({"loudnessNormalization": False})) == 0.0
    assert loudness_gain_db(None, _settings()) == 0.0


# ── Rampa quando a medição chega com a música no ar ────────────────────────
class _Deck:
    def __init__(self):
        self.volume = None

    def audio_set_volume(self, v):
        self.volume = v


class _Timer:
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
        self._player_a, self._player_b = _Deck(), _Deck()
        self.player = self._player_a
        self._master_volume, self._fade_multiplier, self._ducking_multiplier = 100, 1.0, 1.0
        self._fade_timer, self._mix_timer = _Timer(), _Timer()
        self._streaming_ports = {}
        self.clock = 0.0

    def _now_ms(self):
        return self.clock


def test_late_gain_ramps_instead_of_jumping():
    eng = _Engine()
    eng.set_track_gain_db(0.0)
    assert eng._player_a.volume == 100
    eng.set_track_gain_db(+6.0, ramp_ms=1000)
    assert eng._player_a.volume == 100 and eng._mix_timer.isActive()
    eng.clock = 500
    eng._mix_tick()
    assert vlc_volume(100, 10 ** (3 / 20)) == eng._player_a.volume   # metade do caminho (+3 dB)
    eng.clock = 1000
    eng._mix_tick()
    assert eng._player_a.volume == 126 and not eng._mix_timer.isActive()


# ── Índice guarda a medição de faixa fora da biblioteca ────────────────────
def test_index_saves_analysis_of_any_file(tmp_path):
    idx = MediaIndexService(str(tmp_path / "media.db"))
    path = _sine_wav(tmp_path / "fora.wav", -10)
    assert idx.get_track_analysis(path) is None
    assert idx.save_analysis(path, analyze_file(path))
    saved = idx.get_track_analysis(path)
    assert saved and saved["lufs"] is not None and saved["true_peak_dbtp"] == pytest.approx(-10.0, abs=0.2)


# ── Preparação das próximas faixas ──────────────────────────────────────────
def test_upcoming_indices_wrap_and_skip_current():
    assert upcoming_indices(0, 5) == [1, 2, 3]
    assert upcoming_indices(4, 5) == [0, 1, 2]
    assert upcoming_indices(0, 2) == [1]
    assert upcoming_indices(-1, 3) == [0, 1, 2]
    assert upcoming_indices(0, 0) == []


class _Prep(BackendLoudnessPrepMixin):
    def __init__(self, tmp_path, items, current=0):
        self.indexer = MediaIndexService(str(tmp_path / "media.db"))
        self.settings_service = _settings()
        self.playlist = PlaylistManager()
        for it in items:
            self.playlist.items.append(it)
        self.playlist.current_index = current
        self.player = types.SimpleNamespace(calls=[])
        self.player.set_track_gain_db = lambda g, ramp_ms=0: self.player.calls.append((g, ramp_ms))
        self.changed = 0

    def run_on_gui_thread(self, fn):
        fn()

    def wait(self, timeout=20):
        deadline = time.time() + timeout
        while time.time() < deadline:
            if not getattr(self, "_loudness_pending", None):
                return
            time.sleep(0.05)
        raise AssertionError("medição não terminou")


def test_next_file_and_random_folder_are_measured_before_playing(tmp_path):
    on_air = _sine_wav(tmp_path / "no_ar.wav", -10)
    nxt = _sine_wav(tmp_path / "proxima.wav", -18)
    folder = tmp_path / "pasta"
    folder.mkdir()
    a = _sine_wav(folder / "a.wav", -12)
    b = _sine_wav(folder / "b.wav", -8)
    random_item = {"type": "random_folder", "path": str(folder).replace("\\", "/"), "title": "Pasta"}
    prep = _Prep(tmp_path, [
        {"type": "file", "path": on_air, "title": "no ar"},
        {"type": "file", "path": nxt, "title": "próxima"},
        random_item,
    ])
    prep.prepare_upcoming_loudness()
    prep.wait()

    assert prep.indexer.get_track_analysis(nxt)["lufs"] is not None
    assert prep.indexer.get_track_analysis(on_air) is None          # item no ar não entra na fila
    chosen = random_item.get("prepicked_path")
    assert chosen in (a, b) and prep.indexer.get_track_analysis(chosen)

    # Na hora de tocar, a pasta usa o sorteio já medido (e só uma vez)
    assert prep.playlist.resolve_path(2) == chosen
    assert "prepicked_path" not in random_item


def test_track_that_started_unmeasured_is_adjusted_on_air(tmp_path):
    quiet = _sine_wav(tmp_path / "baixa.wav", -22)
    prep = _Prep(tmp_path, [{"type": "file", "path": quiet, "title": "x"}])
    prep._loudness_on_air = quiet
    prep._schedule_late_loudness(quiet)
    prep.wait()
    assert len(prep.player.calls) == 1
    gain, ramp = prep.player.calls[0]
    assert gain > 0 and ramp == 3000

    # Se outra faixa já entrou, o ajuste atrasado é descartado
    other = _sine_wav(tmp_path / "outra.wav", -22)
    prep._loudness_on_air = "outra-coisa.mp3"
    prep._schedule_late_loudness(other)
    prep.wait()
    assert len(prep.player.calls) == 1
