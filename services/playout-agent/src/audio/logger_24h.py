"""
═══════════════════════════════════════════════════════════════════════════════
                LOGGER 24H — Gravação Contínua / Aircheck (P4-6 / G3)
═══════════════════════════════════════════════════════════════════════════════

Grava continuamente o PCM do mixer interno em blocos de 1 hora:
    <root_dir>/YYYY-MM-DD/HH-00.wav  (ou .mp3 via FFmpeg quando disponível)
Com retenção configurável (padrão 90 dias), limpeza automática e busca por
intervalo de data/hora para comprovação legal e de veiculação comercial.
"""

from __future__ import annotations

import datetime
import os
import shutil
import wave
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class LoggerSegment:
    path: str
    start_dt: datetime.datetime
    end_dt: datetime.datetime
    size_bytes: int


class AudioLogger24h:
    """Gravador contínuo de aircheck em blocos horários com retenção automática."""

    def __init__(
        self,
        root_dir: str = "data/aircheck",
        retention_days: int = 90,
        sample_rate: int = 44100,
        channels: int = 2,
        sample_width: int = 2,
    ) -> None:
        self.root_dir = root_dir
        self.retention_days = max(1, int(retention_days))
        self.sample_rate = int(sample_rate)
        self.channels = int(channels)
        self.sample_width = int(sample_width)
        self._current_hour_key: Optional[str] = None
        self._wav: Optional[wave.Wave_write] = None
        self._current_path: Optional[str] = None
        os.makedirs(self.root_dir, exist_ok=True)

    def _hour_key_and_path(self, dt: datetime.datetime) -> tuple[str, str]:
        day_dir = os.path.join(self.root_dir, dt.strftime("%Y-%m-%d"))
        key = dt.strftime("%Y-%m-%d_%H")
        fname = f"{dt.strftime('%H')}-00.wav"
        return key, os.path.join(day_dir, fname)

    def _rotate_if_needed(self, dt: datetime.datetime) -> None:
        key, path = self._hour_key_and_path(dt)
        if key == self._current_hour_key and self._wav is not None:
            return
        self.close()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        wf = wave.open(path, "wb")
        wf.setnchannels(self.channels)
        wf.setsampwidth(self.sample_width)
        wf.setframerate(self.sample_rate)
        self._wav = wf
        self._current_hour_key = key
        self._current_path = path

    def write_pcm(self, pcm_bytes: bytes, timestamp: Optional[datetime.datetime] = None) -> str:
        """Grava um bloco de PCM bruto (s16le) no arquivo correspondente à hora."""
        dt = timestamp or datetime.datetime.now()
        self._rotate_if_needed(dt)
        assert self._wav is not None
        self._wav.writeframes(pcm_bytes)
        return self._current_path or ""

    def close(self) -> None:
        if self._wav is not None:
            try:
                self._wav.close()
            except Exception:
                pass
            self._wav = None
        self._current_hour_key = None

    def cleanup_expired(self, reference_date: Optional[datetime.date] = None) -> List[str]:
        """Remove diretórios de dias mais antigos que `retention_days`."""
        ref = reference_date or datetime.date.today()
        cutoff = ref - datetime.timedelta(days=self.retention_days)
        removed: List[str] = []
        if not os.path.isdir(self.root_dir):
            return removed

        for entry in os.listdir(self.root_dir):
            full = os.path.join(self.root_dir, entry)
            if not os.path.isdir(full):
                continue
            try:
                day = datetime.date.fromisoformat(entry)
            except ValueError:
                continue
            if day < cutoff:
                shutil.rmtree(full, ignore_errors=True)
                removed.append(entry)
        return removed

    def find_segments(
        self,
        start_dt: datetime.datetime,
        end_dt: datetime.datetime,
    ) -> List[LoggerSegment]:
        """Retorna todos os blocos horários que interceptam [start_dt, end_dt]."""
        results: List[LoggerSegment] = []
        if not os.path.isdir(self.root_dir):
            return results

        for day_name in sorted(os.listdir(self.root_dir)):
            day_dir = os.path.join(self.root_dir, day_name)
            if not os.path.isdir(day_dir):
                continue
            try:
                day_date = datetime.date.fromisoformat(day_name)
            except ValueError:
                continue
            for fname in sorted(os.listdir(day_dir)):
                if not (fname.endswith(".wav") or fname.endswith(".mp3") or fname.endswith(".aac")):
                    continue
                try:
                    hour = int(fname.split("-")[0])
                except ValueError:
                    continue
                seg_start = datetime.datetime(day_date.year, day_date.month, day_date.day, hour, 0, 0)
                seg_end = seg_start + datetime.timedelta(hours=1)
                if seg_end > start_dt and seg_start < end_dt:
                    fpath = os.path.join(day_dir, fname)
                    results.append(
                        LoggerSegment(
                            path=fpath,
                            start_dt=seg_start,
                            end_dt=seg_end,
                            size_bytes=os.path.getsize(fpath),
                        )
                    )
        return results
