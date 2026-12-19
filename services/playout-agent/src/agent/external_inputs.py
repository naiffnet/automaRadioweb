"""
═══════════════════════════════════════════════════════════════════════════════
        EXTERNAL INPUTS & GPIO/TCP TRIGGERS (P5-3 / G4, G6)
═══════════════════════════════════════════════════════════════════════════════

1. ExternalInputSwitcher: troca automática para stream/satélite/linha externa
   (ex.: Voz do Brasil, rede de emissoras) e retorno automático à grade local.
2. GpioTriggerRouter: interpreta comandos de contato seco / serial / TCP
   (ex.: `GPI:START_NETWORK`, `GPI:END_NETWORK`, `GPI:PLAY`, `GPI:STOP`, `GPI:NEXT`).
"""

from __future__ import annotations

import socket
import threading
from dataclasses import dataclass
from typing import Callable, Dict, Optional

from src.utils.audio_utils import safe_log


@dataclass
class ExternalSource:
    id: str
    name: str
    source_type: str  # "stream", "line_in", "satellite"
    uri: str          # URL do stream ou nome do dispositivo de linha


class ExternalInputSwitcher:
    """Gerencia entrada externa agendada ou disparada por GPIO com retorno automático."""

    def __init__(
        self,
        play_stream_fn: Callable[[str], bool],
        resume_local_fn: Callable[[], None],
        on_state_change: Optional[Callable[[bool, Optional[ExternalSource]], None]] = None,
    ) -> None:
        self._play_stream = play_stream_fn
        self._resume_local = resume_local_fn
        self._on_state_change = on_state_change
        self._active_source: Optional[ExternalSource] = None

    @property
    def is_external_active(self) -> bool:
        return self._active_source is not None

    @property
    def active_source(self) -> Optional[ExternalSource]:
        return self._active_source

    def switch_to(self, source: ExternalSource) -> bool:
        ok = self._play_stream(source.uri)
        if ok:
            self._active_source = source
            if self._on_state_change:
                self._on_state_change(True, source)
        return ok

    def return_to_local(self) -> None:
        if self._active_source is None:
            return
        self._active_source = None
        self._resume_local()
        if self._on_state_change:
            self._on_state_change(False, None)


class GpioTriggerRouter:
    """Roteia gatilhos GPIO/Serial/TCP para callbacks do playout."""

    def __init__(self, handlers: Optional[Dict[str, Callable[[str], None]]] = None) -> None:
        self._handlers: Dict[str, Callable[[str], None]] = {}
        for k, v in (handlers or {}).items():
            self._handlers[k.strip().upper()] = v

    def register(self, trigger_name: str, callback: Callable[[str], None]) -> None:
        self._handlers[trigger_name.strip().upper()] = callback

    def handle_line(self, line: str) -> bool:
        """Processa uma linha recebida via TCP ou porta serial (ex.: 'GPI:START_NETWORK')."""
        clean = (line or "").strip()
        if not clean:
            return False
        cmd, _, arg = clean.partition(" ")
        key = cmd.strip().upper()
        cb = self._handlers.get(key)
        if cb is None:
            return False
        cb(arg.strip())
        return True


class TcpGpioServer:
    """Servidor TCP leve que recebe linhas de gatilho GPIO/IP em 127.0.0.1."""

    def __init__(self, router: GpioTriggerRouter, host: str = "127.0.0.1", port: int = 0) -> None:
        self.router = router
        self.host = host
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._sock.bind((host, port))
        self.port = self._sock.getsockname()[1]
        self._sock.listen(5)
        self._sock.settimeout(0.5)
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None

    def start(self) -> None:
        self._thread = threading.Thread(target=self._serve, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        try:
            self._sock.close()
        except Exception:
            pass
        if self._thread:
            self._thread.join(timeout=2.0)

    def _serve(self) -> None:
        while not self._stop.is_set():
            try:
                conn, _ = self._sock.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            with conn:
                try:
                    data = conn.recv(1024).decode("utf-8", errors="ignore")
                    for line in data.splitlines():
                        ok = self.router.handle_line(line)
                        conn.sendall(b"OK\n" if ok else b"ERR\n")
                except Exception as e:
                    safe_log(f"[TcpGpioServer] Erro na conexão: {e}")
