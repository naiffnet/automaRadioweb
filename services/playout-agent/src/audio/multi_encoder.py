"""
═══════════════════════════════════════════════════════════════════════════════
        MULTI-ENCODER MANAGER — Múltiplos Encoders Simultâneos (P5-4 / G2)
═══════════════════════════════════════════════════════════════════════════════

Permite transmitir simultaneamente em vários formatos/bitrates (ex.: AAC 64k,
MP3 128k, Opus 96k) a partir do mesmo PCM do mixer interno, com política de
reconexão independente por encoder.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Dict, List, Optional


@dataclass
class EncoderProfile:
    id: str
    name: str
    url: str
    codec: str = "mp3"       # mp3, aac, opus
    bitrate_kbps: int = 128
    mount: str = "/live"
    url_backup: str = ""
    enabled: bool = True


class MultiEncoderManager:
    """Orquestra múltiplos encoders simultâneos recebendo o mesmo fluxo PCM."""

    def __init__(
        self,
        factory: Callable[[EncoderProfile], object],
    ) -> None:
        self._factory = factory
        self._profiles: Dict[str, EncoderProfile] = {}
        self._instances: Dict[str, object] = {}

    def add_profile(self, profile: EncoderProfile) -> None:
        self._profiles[profile.id] = profile

    def remove_profile(self, profile_id: str) -> None:
        self.stop_encoder(profile_id)
        self._profiles.pop(profile_id, None)

    def start_all(self) -> List[str]:
        started: List[str] = []
        for pid, prof in self._profiles.items():
            if not prof.enabled:
                continue
            inst = self._factory(prof)
            if hasattr(inst, "start"):
                inst.start()
            self._instances[pid] = inst
            started.append(pid)
        return started

    def stop_encoder(self, profile_id: str) -> None:
        inst = self._instances.pop(profile_id, None)
        if inst and hasattr(inst, "stop"):
            inst.stop()

    def stop_all(self) -> None:
        for pid in list(self._instances.keys()):
            self.stop_encoder(pid)

    def feed_pcm(self, pcm_bytes: bytes) -> int:
        """Distribui o mesmo bloco PCM para todos os encoders ativos."""
        delivered = 0
        for inst in list(self._instances.values()):
            if hasattr(inst, "write_pcm"):
                try:
                    inst.write_pcm(pcm_bytes)
                    delivered += 1
                except Exception:
                    pass
        return delivered

    @property
    def active_ids(self) -> List[str]:
        return list(self._instances.keys())
