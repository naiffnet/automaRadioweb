"""m4a/aac/wma também são medidos (LUFS) quando o FFmpeg está instalado."""

import os
import sqlite3
import subprocess
import sys
import wave

import numpy as np
import pytest

from src.audio import analysis
from src.backend.mixins import loudness_prep
from src.backend.services.media_index_service import MediaIndexService
from src.config import paths


def _write_tone_wav(path, seconds=6.0, fs=48000, amp=0.1):
    t = np.arange(int(seconds * fs)) / fs
    tone = (amp * np.sin(2 * np.pi * 1000 * t) * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(fs)
        w.writeframes(np.column_stack([tone, tone]).tobytes())


def test_m4a_is_analyzable_only_with_ffmpeg(monkeypatch):
    monkeypatch.setattr(analysis, "ffmpeg_binary", lambda: None)
    assert not loudness_prep.is_analyzable("D:/x/musica.m4a")
    assert loudness_prep.is_analyzable("D:/x/musica.mp3")
    monkeypatch.setattr(analysis, "ffmpeg_binary", lambda: "C:/ffmpeg/bin/ffmpeg.exe")
    for ext in (".m4a", ".aac", ".wma", ".M4A"):
        assert loudness_prep.is_analyzable("D:/x/musica" + ext)
    assert not loudness_prep.is_analyzable("http://stream/x.m4a")


def test_m4a_without_ffmpeg_is_not_invented(monkeypatch, tmp_path):
    f = tmp_path / "a.m4a"
    f.write_bytes(b"not audio")
    monkeypatch.setattr(analysis, "ffmpeg_binary", lambda: None)
    assert analysis.decode_file(str(f)) is None
    assert analysis.analyze_file(str(f)) is None


def test_requeue_reopens_m4a_once(monkeypatch):
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE media (path TEXT PRIMARY KEY, lufs REAL, analysis_version INTEGER)")
    conn.executemany("INSERT INTO media VALUES (?, ?, ?)", [
        ("D:/m/a.m4a", None, 3),     # marcada como "não dá para medir" antes do FFmpeg
        ("D:/m/b.WMA", None, 3),
        ("D:/m/c.m4a", -12.0, 3),    # já medida: fica como está
        ("D:/m/d.mp3", None, 3),     # mp3 quebrado: não é com o FFmpeg
    ])
    monkeypatch.setattr(analysis, "ffmpeg_binary", lambda: None)
    assert MediaIndexService.requeue_ffmpeg_formats(conn) == 0

    monkeypatch.setattr(analysis, "ffmpeg_binary", lambda: "ffmpeg.exe")
    assert MediaIndexService.requeue_ffmpeg_formats(conn) == 2
    rows = dict(conn.execute("SELECT path, analysis_version FROM media"))
    assert rows == {"D:/m/a.m4a": 0, "D:/m/b.WMA": 0, "D:/m/c.m4a": 3, "D:/m/d.mp3": 3}

    conn.execute("UPDATE media SET analysis_version = 3")
    assert MediaIndexService.requeue_ffmpeg_formats(conn) == 0   # só uma vez por banco


def test_finds_winget_ffmpeg_of_this_user(monkeypatch, tmp_path):
    bin_dir = tmp_path / "Microsoft" / "WinGet" / "Packages" / "Gyan.FFmpeg_X" / "ffmpeg-9.1-full_build" / "bin"
    bin_dir.mkdir(parents=True)
    (bin_dir / "ffmpeg.exe").write_bytes(b"")
    monkeypatch.setattr(paths.shutil, "which", lambda name: None)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    assert paths.get_ffmpeg_bin_dir() == str(bin_dir)


@pytest.mark.skipif(not analysis.ffmpeg_binary(), reason="FFmpeg não instalado")
def test_real_m4a_measures_like_the_wav(tmp_path):
    wav = tmp_path / "tom.wav"
    m4a = tmp_path / "tom já.m4a"          # nome com acento, como na biblioteca
    _write_tone_wav(wav)
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if sys.platform == "win32" else 0
    subprocess.run([analysis.ffmpeg_binary(), "-v", "error", "-y", "-i", str(wav),
                    "-c:a", "aac", "-b:a", "192k", str(m4a)], check=True, creationflags=flags)
    ref = analysis.analyze_file(str(wav))
    got = analysis.analyze_file(str(m4a))
    assert got is not None and got["lufs"] is not None
    assert abs(got["lufs"] - ref["lufs"]) < 0.5
    assert abs(got["duration_ms"] - ref["duration_ms"]) < 200
    assert loudness_prep.is_analyzable(str(m4a))
