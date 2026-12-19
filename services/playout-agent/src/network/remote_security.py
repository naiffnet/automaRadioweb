"""
Security policy for the playout agent's remote-control Socket.IO server.

Pure module (no Qt / socketio imports) so it can be unit-tested in isolation.

Rules (docs/PLANO_IMPLEMENTACAO.md, Fase 0.C):
  * Bind to 127.0.0.1 by default. Exposing the server on another interface
    REQUIRES a token; without one we fall back to loopback.
  * Tokens are only accepted from the Socket.IO ``auth`` payload (never the
    query string, which leaks into logs) and compared in constant time.
  * Only commands in an explicit allowlist can be invoked. No dotted paths
    other than the listed ones, no private (``_``) names, no ``getattr`` walk
    over arbitrary backend attributes.
"""

from __future__ import annotations

import hmac
import ipaddress
import os
import re
from typing import Any, Callable, Dict, Optional, Tuple

LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}


def _to_int(v: Any) -> int:
    return int(float(v))


def _same(v: Any) -> Any:
    return v


# command name sent by clients -> (backend attribute path, per-argument coercers)
# ``None`` coercers = pass arguments through unchanged.
ALLOWED_COMMANDS: Dict[str, Tuple[str, Optional[Tuple[Callable[[Any], Any], ...]]]] = {
    # Transport
    "play": ("play", ()),
    "pause": ("pause", ()),
    "stop": ("stop", ()),
    "next": ("next", ()),
    "previous": ("previous", ()),
    "prev": ("previous", ()),  # web panel sends 'prev'
    "setVolume": ("setVolume", (_to_int,)),
    "toggleLocutorMode": ("toggleLocutorMode", ()),
    "setPlayoutMode": ("setPlayoutMode", (str,)),
    "getPlayoutMode": ("getPlayoutMode", ()),
    # Playlist
    "addToPlaylist": ("addToPlaylist", (str,)),
    "removeFromPlaylist": ("removeFromPlaylist", (_to_int,)),
    "playAtIndex": ("playIndex", (_to_int,)),  # panel name -> Backend.playIndex(index)
    "listSavedPlaylists": ("listSavedPlaylists", ()),
    "loadPlaylistByName": ("loadPlaylistByName", (str,)),
    "savePlaylistByName": ("savePlaylistByName", (str,)),
    # Library / browsing
    "searchLibrary": ("searchLibrary", (str,)),
    "listDir": ("listDir", (str, str, str)),  # (path, query, mode)
    "getParentDir": ("getParentDir", (str,)),
    "getRanking": ("ranking.getTopRanking", ()),
    "setRating": ("setRating", (str, _to_int)),
    # History / news
    "getHistory": ("getHistory", ()),
    "clearHistory": ("clearHistory", ()),
    "getFilteredNews": ("getFilteredNews", None),
    # Cartridge
    "getCartridges": ("getCartridges", ()),
    "playSlot": ("playSlot", (_to_int,)),
    "clearSlot": ("clearSlot", (_to_int,)),
    "loadSlot": ("loadSlot", (_to_int, str)),
    "setSlotColor": ("setSlotColor", (_to_int, str)),
    # Events / schedule
    "getEvents": ("getEvents", ()),
    "getDailyQueue": ("getDailyQueue", ()),
    "addEvent": ("addEvent", None),
    "removeEvent": ("removeEvent", (_to_int,)),
    "toggleEvent": ("toggleEvent", (_to_int,)),
    "updateEvent": ("updateEvent", (_to_int, _same)),
    # Settings / presets / station profile
    "getSettings": ("getSettings", ()),
    "updateSettings": ("updateSettings", None),
    "listPresets": ("listPresets", ()),
    "loadPreset": ("loadPreset", (str,)),
    "savePreset": ("savePreset", None),
    "deletePreset": ("deletePreset", (str,)),
    "station_service.saveProfile": ("station_service.saveProfile", None),
    "station_service.updateField": ("station_service.updateField", None),
}

# Commands only accepted on the master->slave sync channel (never via 'command').
SYNC_COMMANDS = {"sync_service.apply_snapshot"}

MAX_ARGS = 8


class CommandRejected(Exception):
    """Raised when a remote command is not allowed or its arguments are invalid."""


def resolve_command(cmd: Any, args: Any) -> Tuple[str, list]:
    """Validates a client command. Returns (backend_path, coerced_args).

    Raises CommandRejected for anything outside the allowlist.
    """
    if not isinstance(cmd, str) or cmd not in ALLOWED_COMMANDS:
        raise CommandRejected(f"command not allowed: {cmd!r}")
    if args is None:
        args = []
    if not isinstance(args, list) or len(args) > MAX_ARGS:
        raise CommandRejected("invalid arguments")

    path, coercers = ALLOWED_COMMANDS[cmd]
    if coercers is None:
        return path, list(args)
    # Exact arity: extra arguments could reach optional backend parameters
    # (e.g. playIndex(index, path_override) would play any file on disk).
    if len(args) != len(coercers):
        raise CommandRejected(f"{cmd} expects {len(coercers)} argument(s)")
    try:
        coerced = [fn(a) for fn, a in zip(coercers, args)]
    except (TypeError, ValueError) as exc:
        raise CommandRejected(f"invalid argument for {cmd}: {exc}") from exc
    return path, coerced


# Keys never sent to remote clients (stream/admin passwords, API keys, tokens).
_SECRET_KEY = re.compile(r"senha|passw|secret|token|api_?key|access_?key|private_?key|credential", re.IGNORECASE)


def redact_secrets(value: Any) -> Any:
    """Returns a copy of `value` without any dict entry whose key looks secret.

    Applied to everything the panel receives (full state and command results).
    Keys are dropped rather than masked so a client can never write a mask back.
    """
    if isinstance(value, dict):
        return {
            k: redact_secrets(v)
            for k, v in value.items()
            if not (isinstance(k, str) and _SECRET_KEY.search(k))
        }
    if isinstance(value, (list, tuple)):
        return [redact_secrets(v) for v in value]
    return value


def is_loopback(host: str) -> bool:
    if host in LOOPBACK_HOSTS:
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def resolve_bind_host(requested: Optional[str], token: str) -> Tuple[str, Optional[str]]:
    """Returns (host_to_bind, warning). Never exposes an unauthenticated server."""
    host = requested or os.getenv("SOCKET_HOST", "127.0.0.1")
    if not is_loopback(host) and not token:
        return "127.0.0.1", (
            f"SOCKET_HOST={host} exige REMOTE_CONTROL_TOKEN. "
            "Sem token o controle remoto fica restrito a 127.0.0.1."
        )
    return host, None


def resolve_cors(raw: Optional[str] = None) -> Any:
    """CORS origins. Default: same-origin only (None). '*' is refused."""
    value = (raw if raw is not None else os.getenv("SOCKET_CORS_ORIGINS", "")).strip()
    if not value or value == "*":
        return None
    return [o.strip() for o in value.split(",") if o.strip()]


def token_matches(expected: str, auth: Any) -> bool:
    """Constant-time comparison of the token sent in the Socket.IO auth payload."""
    if not expected:
        return False
    provided = auth.get("token", "") if isinstance(auth, dict) else ""
    if not isinstance(provided, str) or not provided:
        return False
    return hmac.compare_digest(provided.encode("utf-8"), expected.encode("utf-8"))


def is_loopback_peer(environ: Dict[str, Any]) -> bool:
    """True when the connecting client is on this machine."""
    remote = environ.get("REMOTE_ADDR") or ""
    if not remote:
        req = environ.get("aiohttp.request")
        remote = getattr(req, "remote", "") or ""
    return is_loopback(remote)
