"""
═══════════════════════════════════════════════════════════════════════════════
                RDS OUTPUT — Saída de Texto RDS TCP/Serial (P5-4 / G5)
═══════════════════════════════════════════════════════════════════════════════

Envia Program Service (PS, até 8 chars) e RadioText (RT, até 64 chars) para
encoders RDS de transmissor FM via TCP (UECP/ASCII) ou serial.
"""

from __future__ import annotations

import socket
from typing import Callable, Optional


def format_rds_ps(text: str) -> str:
    """Formata PS (máx. 8 caracteres ASCII)."""
    clean = "".join(c for c in (text or "") if 32 <= ord(c) < 127)
    return clean[:8]


def format_rds_rt(artist: str, title: str, template: str = "{artist} - {title}") -> str:
    """Formata RadioText (máx. 64 caracteres ASCII)."""
    raw = template.format(artist=artist or "", title=title or "").strip(" -")
    clean = "".join(c for c in raw if 32 <= ord(c) < 127)
    return clean[:64]


class RdsOutput:
    """Cliente RDS configurável (TCP ou transporte customizado para serial/testes)."""

    def __init__(
        self,
        host: str = "127.0.0.1",
        port: int = 5000,
        station_ps: str = "RADIOHUB",
        transport: Optional[Callable[[bytes], None]] = None,
        timeout_sec: float = 2.0,
    ) -> None:
        self.host = host
        self.port = int(port)
        self.station_ps = format_rds_ps(station_ps)
        self._transport = transport
        self._timeout_sec = float(timeout_sec)

    def send_now_playing(self, artist: str, title: str) -> str:
        rt = format_rds_rt(artist, title)
        payload = f"PS={self.station_ps}\r\nRT={rt}\r\n".encode("ascii", errors="ignore")
        if self._transport is not None:
            self._transport(payload)
        else:
            with socket.create_connection((self.host, self.port), timeout=self._timeout_sec) as s:
                s.sendall(payload)
        return rt
