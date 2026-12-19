"""
═══════════════════════════════════════════════════════════════════════════════
                VOICE TRACKING — Gravação e Envelope (P5-2 / F3)
═══════════════════════════════════════════════════════════════════════════════

Permite gravar fala entre duas faixas (local via microfone/PCM ou upload remoto
pelo painel web), definir o envelope de volume (ducking da música anterior e
entrada na rampa da próxima música) e inserir o item no `DailyLog`.
"""

from __future__ import annotations

import os
import wave
from dataclasses import dataclass
from typing import Optional

from src.spec.log_model import DailyLog, LogItem, LogItemType


@dataclass
class VoiceTrackEnvelope:
    """Define a sobreposição e ducking de um Voice Track entre duas faixas."""
    overlap_out_ms: int = 3000   # quantos ms antes do fim da faixa anterior o VT começa
    overlap_in_ms: int = 4000    # quantos ms de rampa da próxima faixa o VT cobre
    music_duck_db: float = -12.0
    fade_ms: int = 350

    def music_gain_at(self, vt_pos_ms: int, vt_duration_ms: int) -> float:
        """Retorna ganho linear (0..1) da música de fundo durante o VT."""
        duck_linear = 10.0 ** (self.music_duck_db / 20.0)
        if vt_duration_ms <= 0:
            return 1.0
        if vt_pos_ms < 0 or vt_pos_ms > vt_duration_ms:
            return 1.0
        if self.fade_ms > 0 and vt_pos_ms < self.fade_ms:
            t = vt_pos_ms / self.fade_ms
            return 1.0 + (duck_linear - 1.0) * t
        if self.fade_ms > 0 and vt_pos_ms > vt_duration_ms - self.fade_ms:
            t = (vt_duration_ms - vt_pos_ms) / self.fade_ms
            return 1.0 + (duck_linear - 1.0) * t
        return duck_linear


class VoiceTrackManager:
    """Salva gravações locais ou remotas de Voice Track e insere no DailyLog."""

    def __init__(self, storage_dir: str = "data/voice_tracks") -> None:
        self.storage_dir = storage_dir
        os.makedirs(self.storage_dir, exist_ok=True)

    def save_pcm_recording(
        self,
        vt_id: str,
        pcm_bytes: bytes,
        sample_rate: int = 44100,
        channels: int = 1,
        sample_width: int = 2,
    ) -> tuple[str, float]:
        """Grava PCM capturado do microfone em WAV e retorna (path, duration_sec)."""
        path = os.path.join(self.storage_dir, f"{vt_id}.wav")
        with wave.open(path, "wb") as wf:
            wf.setnchannels(channels)
            wf.setsampwidth(sample_width)
            wf.setframerate(sample_rate)
            wf.writeframes(pcm_bytes)
        bytes_per_sec = max(1, sample_rate * channels * sample_width)
        duration_sec = len(pcm_bytes) / bytes_per_sec
        return path, duration_sec

    def save_remote_upload(self, vt_id: str, filename: str, content: bytes) -> str:
        """Salva arquivo de VT enviado remotamente pelo painel web."""
        ext = os.path.splitext(filename)[1].lower() or ".wav"
        if ext not in (".wav", ".mp3", ".ogg", ".flac", ".m4a"):
            ext = ".wav"
        path = os.path.join(self.storage_dir, f"{vt_id}{ext}")
        with open(path, "wb") as f:
            f.write(content)
        return path

    def insert_between_tracks(
        self,
        log: DailyLog,
        after_index: int,
        vt_path: str,
        duration_sec: float,
        title: str = "Voice Track",
        host: str = "Locutor",
        envelope: Optional[VoiceTrackEnvelope] = None,
    ) -> LogItem:
        """Insere o Voice Track no DailyLog logo após `after_index`."""
        env = envelope or VoiceTrackEnvelope()
        item = LogItem(
            item_type=LogItemType.VOICE_TRACK,
            title=title,
            artist=host,
            path=vt_path,
            duration_sec=float(duration_sec),
            category="VOICE_TRACK",
            source="VOICE_TRACK",
            metadata={
                "overlap_out_ms": env.overlap_out_ms,
                "overlap_in_ms": env.overlap_in_ms,
                "music_duck_db": env.music_duck_db,
                "fade_ms": env.fade_ms,
            },
        )
        pos = max(0, min(len(log.items), after_index + 1))
        log.items.insert(pos, item)
        return item
