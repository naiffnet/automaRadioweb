"""
MIXER DE MICROFONES — vários microfones ao mesmo tempo, cada um com volume e liga/desliga,
tratados com o "básico de rádio" e somados na mesma placa da saída principal.

Cadeia por microfone (blocos de ~10 ms, numpy):
  passa-alta 80 Hz -> portão de ruído -> volume do canal -> compressor -> limitador (-1 dBFS)
`speaking` fica True enquanto algum microfone ligado tem voz (com 1 s de sustentação):
o backend usa isso para abaixar a música só enquanto o locutor fala.
"""
import collections
import threading
import time

import miniaudio
import numpy as np


SR = 44100
LIMIT = 10 ** (-1 / 20) * 32767      # teto -1 dBFS
HOLD_S = 1.0                          # voz "continua" 1 s depois da última sílaba


def _hp_coefs(fc=80.0, q=0.7071):
    """Passa-alta biquad (RBJ), sem scipy."""
    import math
    w = 2 * math.pi * fc / SR; al = math.sin(w) / (2 * q); c = math.cos(w); a0 = 1 + al
    return ((1 + c) / 2 / a0, -(1 + c) / a0, (1 + c) / 2 / a0, -2 * c / a0, (1 - al) / a0)


def _db(x: float) -> float:
    return 20 * np.log10(max(x, 1e-9))


class _Channel:
    def __init__(self, cfg: dict, clean: bool, gate_db: float):
        self.volume = max(0, int(cfg.get("volume", 100))) / 100.0
        self.clean, self.gate_db = clean, gate_db
        self.coef = _hp_coefs()
        self.hs = [0.0, 0.0, 0.0, 0.0]          # x1, x2, y1, y2
        self.gate_g = 0.0 if clean else 1.0
        self.comp_g = 1.0
        self.last_voice = 0.0
        self.level_db = -90.0
        self.buf = collections.deque()
        self.buffered = 0
        self.lock = threading.Lock()

    def process(self, raw) -> None:
        x = np.frombuffer(raw, dtype=np.int16).astype(np.float32)
        if not x.size: return
        rms = float(np.sqrt(np.mean(x * x))) / 32768
        self.level_db = _db(rms)
        if self.clean:
            x = self._highpass(x)
            now = time.time()
            if self.level_db > self.gate_db: self.last_voice = now
            target = 1.0 if now - self.last_voice < 0.25 else 0.0          # portão fecha 250 ms após a fala
            g = np.linspace(self.gate_g, target, x.size, dtype=np.float32); self.gate_g = target
            x = x * g * self.volume
            lvl = _db(float(np.sqrt(np.mean(x * x))) / 32768)
            red = 10 ** (-max(0.0, lvl + 20) * (1 - 1 / 3) / 20)          # 3:1 acima de -20 dBFS
            c = np.linspace(self.comp_g, red, x.size, dtype=np.float32); self.comp_g = red
            x = x * c * 1.6                                                 # +4 dB de ganho de compensação
            peak = float(np.max(np.abs(x)))
            if peak > LIMIT: x *= LIMIT / peak
        else:
            x = x * self.volume
            if self.level_db > self.gate_db: self.last_voice = time.time()
        with self.lock:
            self.buf.append(x); self.buffered += x.size
            while self.buffered > SR // 5:                                  # no máx. 200 ms de atraso
                self.buffered -= self.buf.popleft().size

    def _highpass(self, x: np.ndarray) -> np.ndarray:
        b0, b1, b2, a1, a2 = self.coef
        x1, x2, y1, y2 = self.hs
        y = np.empty_like(x)
        for i, v in enumerate(x.tolist()):
            o = b0 * v + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2
            x2, x1, y2, y1 = x1, v, y1, o
            y[i] = o
        self.hs = [x1, x2, y1, y2]
        return y

    def pull(self, n: int) -> np.ndarray:
        out = np.zeros(n, dtype=np.float32); pos = 0
        with self.lock:
            while pos < n and self.buf:
                chunk = self.buf[0]; take = min(n - pos, chunk.size)
                out[pos:pos + take] = chunk[:take]; pos += take
                if take < chunk.size: self.buf[0] = chunk[take:]
                else: self.buf.popleft()
                self.buffered -= take
        return out


class MicMixer:
    def __init__(self, mics: list, out_device_id=None, clean=True, gate_db=-45.0, udp_port=0):
        """mics: [{"device_id": ma_device_id|None, "volume": 100}] (só os ligados)."""
        self.mics, self.out_device_id, self.udp_port = mics, out_device_id, udp_port
        self.channels = [_Channel(m, clean, gate_db) for m in mics]
        self.captures, self.playback, self.sock = [], None, None

    @property
    def speaking(self) -> bool:
        now = time.time()
        return any(now - c.last_voice < HOLD_S for c in self.channels)

    def levels(self) -> list:
        return [round(float(c.level_db), 1) for c in self.channels]

    def _cap_gen(self, ch):
        while True:
            data = yield
            if data is not None: ch.process(data)

    def _play_gen(self):
        n = yield b""
        while True:
            mono = sum((c.pull(n) for c in self.channels), np.zeros(n, dtype=np.float32))
            st = np.repeat(np.clip(mono, -32768, 32767).astype(np.int16), 2).tobytes()
            if self.sock:
                try: self.sock.sendto(st, ("127.0.0.1", self.udp_port))
                except OSError: pass
            n = yield st

    def start(self):
        if self.udp_port:
            import socket
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        for m, ch in zip(self.mics, self.channels):
            dev = miniaudio.CaptureDevice(input_format=miniaudio.SampleFormat.SIGNED16, nchannels=1, sample_rate=SR,
                                          buffersize_msec=10, device_id=m.get("device_id"))
            g = self._cap_gen(ch); next(g); dev.start(g)
            self.captures.append(dev)
        self.playback = miniaudio.PlaybackDevice(output_format=miniaudio.SampleFormat.SIGNED16, nchannels=2, sample_rate=SR,
                                                 buffersize_msec=20, device_id=self.out_device_id)
        g = self._play_gen(); next(g); self.playback.start(g)

    def stop(self):
        for d in self.captures + ([self.playback] if self.playback else []):
            try: d.stop(); d.close()
            except Exception: pass
        self.captures, self.playback = [], None
        if self.sock:
            try: self.sock.close()
            except OSError: pass
            self.sock = None
