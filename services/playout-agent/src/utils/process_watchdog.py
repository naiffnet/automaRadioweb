"""
Process watchdog (P1-9, docs/PLANO_PLAYOUT_PROFISSIONAL.md).

Runs the playout as a child process and restarts it when it dies unexpectedly.
A clean exit (code 0: operator closed the app) ends the watchdog. To avoid a
restart storm on a permanent failure, it backs off and gives up after
``max_restarts`` crashes within ``window_sec``.

Used by ``run_watchdog.py``; the decision logic is pure for unit tests.
"""

from __future__ import annotations

import subprocess
import sys
import time
from collections import deque
from typing import Callable, Deque, List, Optional


class RestartPolicy:
    def __init__(self, max_restarts: int = 5, window_sec: float = 600.0,
                 base_delay_sec: float = 2.0, max_delay_sec: float = 30.0):
        self.max_restarts = max_restarts
        self.window_sec = window_sec
        self.base_delay_sec = base_delay_sec
        self.max_delay_sec = max_delay_sec
        self._crashes: Deque[float] = deque()

    def on_exit(self, exit_code: int, now: float) -> Optional[float]:
        """Delay before restarting, or None to stop (clean exit or crash storm)."""
        if exit_code == 0:
            return None
        self._crashes.append(now)
        while self._crashes and now - self._crashes[0] > self.window_sec:
            self._crashes.popleft()
        if len(self._crashes) > self.max_restarts:
            return None
        return min(self.max_delay_sec, self.base_delay_sec * (2 ** (len(self._crashes) - 1)))


def run(command: List[str], policy: Optional[RestartPolicy] = None,
        log: Callable[[str], None] = print,
        spawn: Callable[[List[str]], int] = lambda cmd: subprocess.call(cmd),
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic) -> int:
    policy = policy or RestartPolicy()
    while True:
        log(f"[Watchdog] Iniciando playout: {' '.join(command)}")
        code = spawn(command)
        delay = policy.on_exit(code, clock())
        if delay is None:
            if code == 0:
                log("[Watchdog] Playout encerrado pelo operador.")
            else:
                log(f"[Watchdog] Playout caiu repetidamente (código {code}). Desistindo; verifique os logs.")
            return code
        log(f"[Watchdog] Playout caiu (código {code}). Reiniciando em {delay:.0f}s...")
        sleep(delay)


if __name__ == "__main__":  # pragma: no cover
    sys.exit(run([sys.executable, *sys.argv[1:]]))
