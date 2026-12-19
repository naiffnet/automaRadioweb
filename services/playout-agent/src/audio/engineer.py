"""
═══════════════════════════════════════════════════════════════════════════════
                     AUDIO ENGINEER - Broadcast Processor
═══════════════════════════════════════════════════════════════════════════════

Módulo especialista em processamento de áudio profissional.
Responsável por Normalização, Trim de Silêncio e Análise de Espectro.
"""

import os

from pydub import AudioSegment, effects
from PyQt6.QtCore import QObject, pyqtSignal, pyqtSlot

from src.utils.audio_utils import safe_log


def fast_compress(audio: AudioSegment, threshold: float = -16.0, ratio: float = 3.0,
                  attack: float = 5.0, release: float = 50.0) -> AudioSegment:
    """Compressor com o mesmo efeito do ``effects.compress_dynamic_range`` do pydub.

    O do pydub percorre o áudio amostra por amostra em Python: uma voz de 3 min
    levava minutos e travava a tela. Aqui o nível é medido em blocos de 5 ms com
    numpy, e só a suavização (ataque/soltura) passa bloco a bloco.
    """
    import numpy as np

    if len(audio) == 0 or ratio <= 1.0:
        return audio
    sr = audio.frame_rate
    ch = audio.channels
    width = audio.sample_width
    full_scale = float(1 << (8 * width - 1))
    raw = np.array(audio.get_array_of_samples())
    data = raw.astype(np.float64).reshape(-1, ch)
    n = data.shape[0]
    block = max(1, int(sr * 0.005))
    nblocks = (n + block - 1) // block
    padded = np.zeros((nblocks * block, ch))
    padded[:n] = data
    rms = np.sqrt(np.mean(padded.reshape(nblocks, block * ch) ** 2, axis=1))
    level_db = 20.0 * np.log10(np.maximum(rms, 1e-9) / full_scale)
    target = np.where(level_db > threshold, (level_db - threshold) * (1.0 - 1.0 / ratio), 0.0)

    block_ms = block * 1000.0 / sr
    a_att = np.exp(-block_ms / max(attack, 1e-3))
    a_rel = np.exp(-block_ms / max(release, 1e-3))
    smooth = np.empty(nblocks)
    g = 0.0
    for i in range(nblocks):
        t = target[i]
        coeff = a_att if t > g else a_rel
        g = coeff * g + (1.0 - coeff) * t
        smooth[i] = g

    centers = np.arange(nblocks) * block + block / 2.0
    gain = 10.0 ** (-np.interp(np.arange(n), centers, smooth) / 20.0)
    out = data * gain[:, None]
    limit = full_scale - 1
    out = np.clip(np.round(out), -full_scale, limit).astype(raw.dtype)
    return audio._spawn(out.reshape(-1).tobytes())


class AudioEngineer(QObject):
    """
    Engenheiro de Áudio Virtual.
    Manipula arquivos para garantir padrão de transmissão.
    """

    deadAirDetected = pyqtSignal()          # Emitido se houver silêncio prolongado

    def __init__(self, parent=None):
        super().__init__(parent)
        self._target_dbfs = -14.0  # Alinhamento LUFS padrão
        self._silence_thresh = -40.0 # dBFS — padrão broadcast (era -60, muito tolerante)
        self._min_silence_len = 100 # ms
        self._is_closing = False
        safe_log(f"[AudioEngineer] Inicializado. Target: {self._target_dbfs} dBFS")

    @pyqtSlot(str, result=dict)
    def analyze_track_elite(self, file_path: str) -> dict:
        if not os.path.exists(file_path): return {}
        try:
            audio = AudioSegment.from_file(file_path)
            intro_point = self._detect_leading_silence(audio)
            outro_point = len(audio) - self._detect_leading_silence(audio.reverse())
            return {
                "intro_ms": intro_point,
                "outro_ms": outro_point,
                "duration_ms": len(audio),
                "loudness": audio.dBFS
            }
        except Exception as e:
            safe_log(f"[AudioEngineer] Erro na análise elite: {e}")
            return {}

    def apply_broadcast_chain(self, audio: AudioSegment) -> AudioSegment:
        return effects.compress_dynamic_range(audio, threshold=-18.0, ratio=4.0, attack=5.0, release=50.0)

    @pyqtSlot(str, result=str)
    def process_file(self, file_path: str) -> str:
        if not os.path.exists(file_path): return file_path
        try:
            cache_dir = os.path.join("data", "cache", "processed")
            os.makedirs(cache_dir, exist_ok=True)
            import hashlib
            file_hash = hashlib.md5(file_path.encode()).hexdigest()
            cache_path = os.path.join(cache_dir, f"pro_{file_hash}.wav")
            if os.path.exists(cache_path): return cache_path
            
            audio = AudioSegment.from_file(file_path)
            audio = self._apply_trim(audio)
            audio = self._apply_normalization(audio)
            audio = self.apply_broadcast_chain(audio)
            audio.export(cache_path, format="wav")
            return cache_path
        except Exception as e:
            safe_log(f"[AudioEngineer] Erro no processamento: {e}")
            return file_path

    def _apply_trim(self, audio: AudioSegment) -> AudioSegment:
        start_trim = self._detect_leading_silence(audio)
        end_trim = self._detect_leading_silence(audio.reverse())
        return audio[start_trim:len(audio)-end_trim]

    def _detect_leading_silence(self, sound, chunk_size=50):
        """Detecta silêncio no início do áudio com chunks de 50ms (broadcast-grade)."""
        iterate = 0
        while iterate < len(sound) and sound[iterate:iterate+chunk_size].dBFS < self._silence_thresh:
            iterate += chunk_size
        return iterate

    def analyze_energy_map(self, file_path: str, chunk_ms: int = 500) -> list:
        """
        Mapeia a energia (RMS/dBFS) da música por segmentos.
        Retorna lista de {start_ms, end_ms, energy} para cada chunk.
        """
        if not os.path.exists(file_path): return []
        try:
            audio = AudioSegment.from_file(file_path)
            energy_map = []
            for i in range(0, len(audio), chunk_ms):
                chunk = audio[i:i+chunk_ms]
                energy_map.append({
                    "start_ms": i,
                    "end_ms": min(i + chunk_ms, len(audio)),
                    "energy": chunk.dBFS if chunk.dBFS > -120 else -120
                })
            return energy_map
        except Exception as e:
            safe_log(f"[AudioEngineer] Erro no mapa de energia: {e}")
            return []

    @pyqtSlot(str, int, int, result=str)
    def generate_teaser(self, file_path: str, duration_s: int = 20, fade_ms: int = 500) -> str:
        """
        Gera um teaser da música extraindo o trecho mais energético.
        Encontra o ponto de maior energia (refrão/clímax) e extrai.
        """
        if not os.path.exists(file_path): return ""
        try:
            import hashlib
            cache_dir = os.path.join("data", "cache", "teasers")
            os.makedirs(cache_dir, exist_ok=True)
            file_hash = hashlib.md5(file_path.encode()).hexdigest()
            cache_path = os.path.join(cache_dir, f"teaser_{file_hash}.mp3")
            if os.path.exists(cache_path): return cache_path

            audio = AudioSegment.from_file(file_path)
            duration_ms = duration_s * 1000

            if len(audio) <= duration_ms:
                # Música curta — usa inteira com fades
                teaser = audio.fade_in(fade_ms).fade_out(fade_ms)
            else:
                # Analisa energia em chunks de 500ms
                chunk_ms = 500
                energies = []
                for i in range(0, len(audio) - duration_ms, chunk_ms):
                    segment = audio[i:i+duration_ms]
                    energies.append((i, segment.dBFS))

                # Encontra o segmento mais energético (refrão/clímax)
                best_start = max(energies, key=lambda x: x[1])[0] if energies else 0
                teaser = audio[best_start:best_start+duration_ms]
                teaser = teaser.fade_in(fade_ms).fade_out(fade_ms)

            # Normaliza e exporta
            teaser = self._apply_normalization(teaser)
            teaser.export(cache_path, format="mp3", bitrate="192k")
            safe_log(f"[AudioEngineer] Teaser gerado: {cache_path}")
            return cache_path
        except Exception as e:
            print(f"[AudioEngineer] Erro ao gerar teaser: {e}")
            return ""

    def _apply_normalization(self, audio: AudioSegment) -> AudioSegment:
        change_in_dbfs = self._target_dbfs - audio.dBFS
        return audio.apply_gain(change_in_dbfs)

    def enhance_ai_voice(self, audio_path: str, pitch: float = 1.0) -> bool:
        """
        Aplica processamento 'Broadcast' na voz da IA.
        Filtra graves excessivos, comprime a dinâmica e normaliza.
        O pitch é controlado diretamente pelo motor TTS (Piper/Kokoro).
        """
        if not os.path.exists(audio_path):
            return False

        try:
            if audio_path.lower().endswith(".wav"):
                audio = AudioSegment.from_wav(audio_path)
            else:
                audio = AudioSegment.from_file(audio_path)

            # 1. Filtro High-Pass (80Hz) — Remove graves indesejados
            audio = audio.high_pass_filter(100)

            # 2. Compressão Dinâmica — Voz broadcast consistente
            audio = fast_compress(audio, threshold=-16.0, ratio=3.0, attack=5.0, release=50.0)

            # 3. Normalização Final + teto de pico (-1 dBFS) para não clipar
            audio = self._apply_normalization(audio)
            if audio.max_dBFS > -1.0:
                audio = audio.apply_gain(-1.0 - audio.max_dBFS)

            # 4. Sobrescreve
            audio.export(audio_path, format="wav")
            return True
        except Exception as e:
            safe_log(f"[AudioEngineer] Erro ao turbinar voz IA: {e}")
            return False

    def close(self):
        self._is_closing = True
