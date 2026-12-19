"""
VLC audio output module selection (P1-7, docs/PLANO_PLAYOUT_PROFISSIONAL.md).

``--aout=directsound`` used to be hard-coded, which breaks Linux/macOS hosts and
headless servers (no sound card: the station must still feed the encoder).

Precedence: ``PLAYOUT_AOUT`` environment variable > ``audioOutputModule``
setting > per-OS default. ``"auto"`` or empty means the per-OS default.
"""

from __future__ import annotations

import os
import sys
from typing import Optional

OS_DEFAULTS = {
    "win32": "directsound",   # stable device enumeration on Windows (mmdevice is the alternative)
    "darwin": "auhal",
    "linux": "pulse",
}
HEADLESS = "dummy"  # VLC null output: decodes and times audio, plays nothing
KNOWN = {"directsound", "mmdevice", "waveout", "wasapi", "auhal", "pulse", "alsa", "jack", "dummy", "adummy"}


def choose_aout(platform: Optional[str] = None, setting: Optional[str] = None,
                env: Optional[dict] = None) -> str:
    env = os.environ if env is None else env
    platform = platform or sys.platform
    for candidate in (env.get("PLAYOUT_AOUT"), setting):
        value = (candidate or "").strip().lower()
        if value in ("headless", "null", "none"):
            return HEADLESS
        if value and value != "auto":
            return value if value in KNOWN else _default_for(platform)
    return _default_for(platform)


def _default_for(platform: str) -> str:
    for prefix, module in OS_DEFAULTS.items():
        if platform.startswith(prefix):
            return module
    return OS_DEFAULTS["linux"]


def configured_aout() -> str:
    """Reads the saved setting without importing Qt (used before VLC starts)."""
    try:
        from src.utils.storage import load_config
        setting = (load_config("app_settings") or {}).get("audioOutputModule")
    except Exception:
        setting = None
    return choose_aout(setting=setting)
