"""
Broadcast track analysis (P2-1 / P2-2, docs/PLANO_PLAYOUT_PROFISSIONAL.md).

Pure numpy, no FFmpeg / scipy needed:
  * integrated loudness, ITU-R BS.1770-4 / EBU R128 (K-weighting, 400 ms blocks
    with 75 % overlap, absolute gate -70 LUFS, relative gate -10 LU);
  * true peak (4x oversampling, BS.1770 Annex 2 approach);
  * cue-in, segue (cue-out) and an intro estimate from a 10 ms level envelope;
  * playback gain = target - LUFS, limited so the true peak stays under a ceiling.

K-weighting is applied in the frequency domain with the exact response of the
two BS.1770 biquads (same parameters as pyloudnorm), chunked with overlap so
memory stays bounded for long programmes.

Decoding uses miniaudio (mp3, flac, wav, ogg/vorbis); m4a/aac/wma/opus go through
FFmpeg when it is installed. Anything that cannot be decoded returns None and the
caller keeps the track un-analysed (never a made-up value).
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from functools import lru_cache
from typing import Optional

import numpy as np

ANALYSIS_VERSION = 2
ANALYSIS_RATE = 48000

# BS.1770 K-weighting stages (analog prototype parameters, valid at any rate)
_SHELF = dict(G=3.999843853973347, Q=0.7071752369554196, fc=1681.974450955533)
_HIGHPASS = dict(Q=0.5003270373238773, fc=38.13547087602444)

ABS_GATE_LUFS = -70.0
REL_GATE_LU = -10.0

CUE_IN_DBFS = -40.0      # first point louder than this = start of programme
SEGUE_DBFS = -30.0       # last point louder than this = where the next item may start
ENVELOPE_MS = 10


@dataclass
class TrackAnalysis:
    duration_ms: int
    lufs: Optional[float]        # None: digital silence (no gated block)
    true_peak_dbtp: float
    cue_in_ms: int
    segue_ms: int
    intro_ms: int
    version: int = ANALYSIS_VERSION

    def to_dict(self) -> dict:
        return asdict(self)


# ── K-weighting ─────────────────────────────────────────────────────────────
def _biquads(fs: int):
    """
    Derivation used by libebur128 (the reference implementation): reproduces the
    BS.1770 48 kHz coefficients exactly and adapts them to any sample rate.
    (The RBJ-cookbook shelf used by pyloudnorm is off by ~0.25 dB at 1 kHz.)
    """
    K = math.tan(math.pi * _SHELF["fc"] / fs)
    Q = _SHELF["Q"]
    Vh = 10 ** (_SHELF["G"] / 20.0)
    Vb = Vh ** 0.4996667741545416
    a0 = 1.0 + K / Q + K * K
    shelf_b = [(Vh + Vb * K / Q + K * K) / a0, 2.0 * (K * K - Vh) / a0, (Vh - Vb * K / Q + K * K) / a0]
    shelf_a = [1.0, 2.0 * (K * K - 1.0) / a0, (1.0 - K / Q + K * K) / a0]

    K = math.tan(math.pi * _HIGHPASS["fc"] / fs)
    Q = _HIGHPASS["Q"]
    a0 = 1.0 + K / Q + K * K
    hp_b = [1.0, -2.0, 1.0]
    hp_a = [1.0, 2.0 * (K * K - 1.0) / a0, (1.0 - K / Q + K * K) / a0]
    return (shelf_b, shelf_a), (hp_b, hp_a)


def k_weighting_response(n_fft: int, fs: int) -> np.ndarray:
    """Complex response of the K-weighting chain on the rfft grid of size n_fft."""
    z1 = np.exp(-1j * 2 * np.pi * np.fft.rfftfreq(n_fft, 1.0 / fs) / fs)
    z2 = z1 * z1
    h = np.ones_like(z1)
    for b, a in _biquads(fs):
        h *= (b[0] + b[1] * z1 + b[2] * z2) / (a[0] + a[1] * z1 + a[2] * z2)
    return h


@lru_cache(maxsize=4)
def _k_response_cached(n_fft: int, fs: int) -> np.ndarray:
    """Mesma resposta, calculada uma vez por tamanho de FFT (era ~1 s por trecho)."""
    h = k_weighting_response(n_fft, fs).astype(np.complex64)
    h.setflags(write=False)
    return h


def k_weighting_gain_db(freq_hz: float, fs: int = ANALYSIS_RATE) -> float:
    z1 = np.exp(-1j * 2 * np.pi * freq_hz / fs)
    h = 1.0
    for b, a in _biquads(fs):
        h *= (b[0] + b[1] * z1 + b[2] * z1 * z1) / (a[0] + a[1] * z1 + a[2] * z1 * z1)
    return 20 * math.log10(abs(h))


def _filter_chunked(x: np.ndarray, fs: int, chunk: Optional[int] = None, warmup: Optional[int] = None) -> np.ndarray:
    """K-weighted copy of mono signal ``x`` (overlap-discard FFT filtering)."""
    warmup = warmup or fs  # the filters' impulse response is far shorter than 1 s
    if chunk is None:
        # trecho + aquecimento cabem exatamente numa FFT de 2^19 (sem desperdício)
        chunk = max(warmup, (1 << 19) - 2 * warmup)
    out = np.empty(len(x), dtype=np.float64)
    pos = 0
    while pos < len(x):
        start = max(0, pos - warmup)
        end = min(len(x), pos + chunk)
        # float32: metade do tempo de FFT, erro desprezível para medir em dB
        seg = np.asarray(x[start:end], dtype=np.float32)
        n = 1 << int(math.ceil(math.log2(len(seg) + warmup)))
        y = np.fft.irfft(np.fft.rfft(seg, n) * _k_response_cached(n, fs), n)[: len(seg)]
        out[pos:end] = y[pos - start:]
        pos = end
    return out


# ── Loudness ────────────────────────────────────────────────────────────────
def integrated_loudness(samples: np.ndarray, fs: int) -> Optional[float]:
    """
    BS.1770-4 integrated loudness of float samples shaped (n,) or (n, channels)
    in [-1, 1]. Channel weights 1.0 (L/R/C); returns None when every block is
    under the absolute gate (silence).
    """
    x = np.asarray(samples, dtype=np.float64)
    if x.ndim == 1:
        x = x[:, None]
    step = int(round(0.1 * fs))           # 100 ms hop
    if x.shape[0] < 4 * step:
        return None
    n_sub = x.shape[0] // step
    # Mean square of the K-weighted signal per 100 ms sub-block, summed over channels
    sub_power = np.zeros(n_sub)
    for ch in range(x.shape[1]):
        y = _filter_chunked(x[:, ch], fs)[: n_sub * step]
        sub_power += (y.reshape(n_sub, step) ** 2).mean(axis=1)
    # 400 ms blocks = 4 consecutive sub-blocks (75 % overlap)
    block_power = np.convolve(sub_power, np.ones(4) / 4.0, mode="valid")
    with np.errstate(divide="ignore"):
        block_lufs = -0.691 + 10 * np.log10(block_power)
    gated = block_power[block_lufs > ABS_GATE_LUFS]
    if gated.size == 0:
        return None
    relative_gate = -0.691 + 10 * math.log10(gated.mean()) + REL_GATE_LU
    final = block_power[(block_lufs > ABS_GATE_LUFS) & (block_lufs > relative_gate)]
    if final.size == 0:
        return None
    return float(-0.691 + 10 * math.log10(final.mean()))


_TP_HALF = 12  # taps on each side of the interpolation point (24 per phase, 96 total)


def _tp_kernel(oversample: int) -> np.ndarray:
    """(2*_TP_HALF, oversample-1) Kaiser-windowed sinc for the fractional phases."""
    m = np.arange(-_TP_HALF + 1, _TP_HALF + 1)            # neighbour offsets
    phases = np.arange(1, oversample) / oversample
    d = phases[None, :] - m[:, None]                       # distance to each neighbour
    window = np.kaiser(2 * _TP_HALF * oversample + 1, 8.0)
    idx = np.clip(np.round((d + _TP_HALF) * oversample).astype(int), 0, len(window) - 1)
    return np.sinc(d) * window[idx]


def true_peak_dbtp(samples: np.ndarray, oversample: int = 4, batch: int = 200_000) -> float:
    """
    True peak (dBTP): 4x polyphase interpolation as in BS.1770 Annex 2. Only
    samples within 6 dB of the sample peak can host the maximum inter-sample
    value, so only their neighbourhoods are interpolated (fast on long files).
    """
    x = np.asarray(samples, dtype=np.float64)
    if x.ndim == 1:
        x = x[:, None]
    if not x.size:
        return -math.inf
    sample_peak = float(np.max(np.abs(x)))
    if sample_peak == 0:
        return -math.inf
    kernel = _tp_kernel(oversample)
    offsets = np.arange(-_TP_HALF + 1, _TP_HALF + 1)
    peak = sample_peak
    threshold = sample_peak * 10 ** (-6 / 20)
    for ch in range(x.shape[1]):
        col = np.pad(x[:, ch], _TP_HALF)
        cand = np.nonzero(np.abs(x[:, ch]) >= threshold)[0] + _TP_HALF
        for s in range(0, len(cand), batch):
            c = cand[s:s + batch]
            # interpolate both sides of each candidate sample
            for base in (c - 1, c):
                neighbours = col[base[:, None] + offsets[None, :]]
                peak = max(peak, float(np.max(np.abs(neighbours @ kernel))))
    return 20 * math.log10(peak)


# ── Cues ────────────────────────────────────────────────────────────────────
def level_envelope_db(samples: np.ndarray, fs: int, window_ms: int = ENVELOPE_MS) -> np.ndarray:
    """RMS level (dBFS, louder channel) per ``window_ms`` window."""
    x = np.asarray(samples, dtype=np.float64)
    if x.ndim == 1:
        x = x[:, None]
    win = max(1, int(fs * window_ms / 1000))
    n = x.shape[0] // win
    if n == 0:
        return np.array([-120.0])
    rms = np.sqrt((x[: n * win].reshape(n, win, x.shape[1]) ** 2).mean(axis=1)).max(axis=1)
    with np.errstate(divide="ignore"):
        return np.maximum(20 * np.log10(rms * math.sqrt(2)), -120.0)  # sine at 0 dBFS -> 0 dB


def detect_cues(envelope_db: np.ndarray, window_ms: int = ENVELOPE_MS) -> tuple:
    """(cue_in_ms, segue_ms, intro_ms) from a level envelope."""
    total = len(envelope_db) * window_ms
    loud = np.nonzero(envelope_db > CUE_IN_DBFS)[0]
    if loud.size == 0:
        return 0, total, 0
    cue_in = int(loud[0] * window_ms)

    above_segue = np.nonzero(envelope_db > SEGUE_DBFS)[0]
    segue = int((above_segue[-1] + 1) * window_ms) if above_segue.size else total
    segue = max(segue, cue_in)

    # Intro estimate: first moment the 1 s average (centred) reaches within 4 dB
    # of the track's typical (median) level - usually where the full arrangement
    # or the vocal comes in. Only an estimate; the cue editor (P2-4) corrects it.
    body = envelope_db[loud[0]: max(loud[0] + 1, segue // window_ms)]
    win = max(1, 1000 // window_ms)
    intro = cue_in
    if body.size > win:
        smooth = np.convolve(body, np.ones(win) / win, mode="valid")
        reach = np.nonzero(smooth >= np.median(body) - 4.0)[0]
        if reach.size:
            intro = cue_in + int((reach[0] + win // 2) * window_ms)
    return cue_in, segue, min(intro, segue)


# ── Gain ────────────────────────────────────────────────────────────────────
def playback_gain_db(lufs: Optional[float], true_peak: float, target_lufs: float = -16.0,
                     ceiling_dbtp: float = -1.0, max_boost_db: float = 12.0) -> float:
    """Gain to reach ``target_lufs`` without pushing the true peak above ``ceiling_dbtp``."""
    if lufs is None or not math.isfinite(lufs):
        return 0.0
    gain = target_lufs - lufs
    if math.isfinite(true_peak):
        gain = min(gain, ceiling_dbtp - true_peak)
    return round(max(-30.0, min(max_boost_db, gain)), 2)


# ── Files ───────────────────────────────────────────────────────────────────
def analyze_samples(samples: np.ndarray, fs: int) -> TrackAnalysis:
    env = level_envelope_db(samples, fs)
    cue_in, segue, intro = detect_cues(env)
    return TrackAnalysis(
        duration_ms=int(len(samples) * 1000 / fs),
        lufs=None if (lufs := integrated_loudness(samples, fs)) is None else round(lufs, 2),
        true_peak_dbtp=round(true_peak_dbtp(samples), 2),
        cue_in_ms=cue_in,
        segue_ms=segue,
        intro_ms=intro,
    )


MINIAUDIO_EXTENSIONS = (".mp3", ".wav", ".ogg", ".flac")
FFMPEG_EXTENSIONS = (".m4a", ".aac", ".wma", ".opus", ".mp4")
FFMPEG_TIMEOUT_S = 120


@lru_cache(maxsize=1)
def ffmpeg_binary() -> Optional[str]:
    """Full path of ffmpeg, or None when it is not installed."""
    import os
    try:
        from src.config.paths import FFMPEG_PATH
    except Exception:
        FFMPEG_PATH = "ffmpeg"
    if FFMPEG_PATH and os.path.isfile(FFMPEG_PATH):
        return FFMPEG_PATH
    import shutil
    return shutil.which("ffmpeg")


def analyzable_extensions() -> tuple:
    """Extensions decode_file can open on this machine."""
    return MINIAUDIO_EXTENSIONS + (FFMPEG_EXTENSIONS if ffmpeg_binary() else ())


def _decode_ffmpeg(path: str, fs: int) -> Optional[np.ndarray]:
    """Decodes any format FFmpeg knows (m4a, aac, wma...) to float stereo at ``fs``."""
    binary = ffmpeg_binary()
    if not binary:
        return None
    import subprocess
    import sys
    cmd = [binary, "-v", "error", "-nostdin", "-i", path, "-vn",
           "-f", "s16le", "-acodec", "pcm_s16le", "-ac", "2", "-ar", str(fs), "pipe:1"]
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if sys.platform == "win32" else 0
    try:
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              timeout=FFMPEG_TIMEOUT_S, creationflags=flags)
    except Exception:
        return None
    if proc.returncode != 0 or len(proc.stdout) < 4:
        return None
    pcm = np.frombuffer(proc.stdout[: len(proc.stdout) // 4 * 4], dtype=np.int16)
    return pcm.reshape(-1, 2).astype(np.float32) / 32768.0


def decode_file(path: str, fs: int = ANALYSIS_RATE) -> Optional[np.ndarray]:
    """Float stereo samples (n, 2) via miniaudio (or FFmpeg for m4a/aac/wma), None if unsupported."""
    if str(path).lower().endswith(FFMPEG_EXTENSIONS):
        return _decode_ffmpeg(path, fs)
    try:
        import miniaudio
        # Decode from memory: miniaudio's file API fails on non-ASCII Windows paths ("acesse já.mp3")
        with open(path, "rb") as f:
            data = f.read()
        decoded = miniaudio.decode(data, output_format=miniaudio.SampleFormat.SIGNED16,
                                   nchannels=2, sample_rate=fs)
    except Exception:
        return None
    pcm = np.frombuffer(decoded.samples, dtype=np.int16)
    return (pcm.reshape(-1, 2).astype(np.float32) / 32768.0)


def vu_levels(path: str, chunk_ms: int = 100, fs: int = 22050) -> Optional[list]:
    """
    Per-chunk (L, R) levels for the VU / dead-air watchdog, same visual scale as
    the legacy pydub analysis (RMS x 8 with soft saturation over 0.8).
    None when the file cannot be decoded (caller may try another decoder).
    """
    if not path or "://" in path:
        return None
    samples = decode_file(path, fs)
    if samples is None:
        return None
    win = max(1, int(fs * chunk_ms / 1000))
    n = len(samples) // win
    if n == 0:
        return []
    rms = np.sqrt((samples[: n * win].astype(np.float64).reshape(n, win, 2) ** 2).mean(axis=1)) * 8.0
    rms = np.where(rms > 0.8, 0.8 + (rms - 0.8) * 0.2, rms)
    rms = np.minimum(rms, 1.0)
    return [(float(l), float(r)) for l, r in rms]


def waveform_peaks(path: str, points: int = 800, fs: int = 11025) -> Optional[list]:
    """Peak (0..1, louder channel) of ``points`` equal slices, for the cue editor (P2-4)."""
    samples = decode_file(path, fs)
    if samples is None or len(samples) == 0:
        return None
    points = max(1, min(int(points), len(samples)))
    usable = (len(samples) // points) * points
    peaks = np.abs(samples[:usable]).max(axis=1).reshape(points, -1).max(axis=1)
    return [round(float(p), 4) for p in peaks]


def analyze_file(path: str) -> Optional[dict]:
    """Full analysis of an audio file, or None when it cannot be decoded."""
    samples = decode_file(path)
    if samples is None or len(samples) == 0:
        return None
    return analyze_samples(samples, ANALYSIS_RATE).to_dict()
