"""
Encoder resilience (P1-5 / P1-6, docs/PLANO_PLAYOUT_PROFISSIONAL.md).

Pure helpers used by StreamingService:
  * ReconnectPolicy   - exponential back-off 1, 2, 4 ... 60 s, switching to the
                        backup server (``url_backup``) after K failed attempts.
  * backup_config     - stream config pointed at the backup server.
  * metadata_request  - Icecast / Shoutcast "now playing" update request.
  * nowplaying_payload- public JSON for sites/apps (no secrets).

Secrets: passwords only travel in the HTTP Authorization header (or in the
Shoutcast v1 query, which that protocol requires); ``describe()`` never shows them.
"""

from __future__ import annotations

import base64
from dataclasses import dataclass
from datetime import datetime
from typing import Optional
from urllib.parse import quote, urlsplit


@dataclass
class ReconnectPolicy:
    base_sec: float = 1.0
    max_sec: float = 60.0
    backup_after: int = 3     # failures on the primary before trying the backup
    stable_after_sec: float = 30.0  # a connection that lasted this long resets the counter

    attempts: int = 0

    def reset(self) -> None:
        self.attempts = 0

    def next_delay(self) -> float:
        delay = min(self.max_sec, self.base_sec * (2 ** self.attempts))
        self.attempts += 1
        return delay

    def use_backup(self, has_backup: bool) -> bool:
        """
        For retry number ``attempts`` (1-based, after ``next_delay``): the first
        ``backup_after`` retries go to the primary; after that, alternate backup /
        primary so the station returns to the main server once it is back.
        """
        if not has_backup or self.attempts <= self.backup_after:
            return False
        return (self.attempts - self.backup_after) % 2 == 1

    def connection_ended(self, lasted_sec: float) -> None:
        if lasted_sec >= self.stable_after_sec:
            self.reset()


def backup_config(config: dict) -> Optional[dict]:
    """
    Copy of ``config`` aimed at ``url_backup``. Accepts a full URL
    (``icecast://user:pass@host:port/mount``) or ``host[:port][/mount]``;
    missing parts keep the primary values. None when no backup is configured.
    """
    raw = (config.get("url_backup") or "").strip()
    if not raw:
        return None
    parsed = urlsplit(raw if "://" in raw else "//" + raw)
    if not parsed.hostname:
        return None
    backup = dict(config)
    backup["servidor_endereco"] = parsed.hostname
    if parsed.port:
        backup["porta"] = parsed.port
    if parsed.path and parsed.path != "/":
        backup["mount_point"] = parsed.path
    if parsed.username:
        backup["usuario"] = parsed.username
    if parsed.password:
        backup["senha_stream"] = parsed.password
    if parsed.scheme in ("icecast", "shoutcast"):
        backup["servidor_tipo"] = parsed.scheme
    return backup


@dataclass
class MetadataRequest:
    url: str
    headers: dict

    def describe(self) -> str:
        """Loggable form: the URL without any password."""
        return self.url.split("&pass=")[0]


def _song(artist: str, title: str) -> str:
    artist, title = (artist or "").strip(), (title or "").strip()
    return f"{artist} - {title}" if artist and title else (title or artist)


def metadata_request(config: dict, artist: str, title: str) -> Optional[MetadataRequest]:
    """Now-playing update for the configured server, or None if not possible."""
    host = (config.get("servidor_endereco") or "").strip()
    song = _song(artist, title)
    if not host or not song:
        return None
    try:
        port = int(float(config.get("porta", 8000)))
    except (TypeError, ValueError):
        port = 8000
    kind = (config.get("servidor_tipo") or "icecast").lower()
    base = f"http://{host}:{port}"
    song_q = quote(song, safe="")

    if kind == "shoutcast":
        password = config.get("senha_admin") or config.get("senha_stream") or ""
        if not password:
            return None
        return MetadataRequest(f"{base}/admin.cgi?mode=updinfo&song={song_q}&pass={quote(password, safe='')}",
                               {"User-Agent": "RadioPlayout/1.0"})

    # Icecast / AzuraCast: source credentials of the mount (or admin credentials).
    mount = config.get("mount_point") or "/live"
    if not mount.startswith("/"):
        mount = "/" + mount
    if config.get("senha_admin"):
        user, password = "admin", config["senha_admin"]
    else:
        user, password = (config.get("usuario") or "source"), (config.get("senha_stream") or "")
    if not password:
        return None
    token = base64.b64encode(f"{user}:{password}".encode("utf-8")).decode("ascii")
    return MetadataRequest(
        f"{base}/admin/metadata?mount={quote(mount, safe='/')}&mode=updinfo&song={song_q}&charset=UTF-8",
        {"Authorization": f"Basic {token}", "User-Agent": "RadioPlayout/1.0"},
    )


def nowplaying_payload(artist: str, title: str, duration_ms: int = 0, next_title: str = "",
                       station: str = "", now: Optional[datetime] = None) -> dict:
    """Public now-playing document (written to data/nowplaying.json)."""
    return {
        "station": station or "",
        "artist": (artist or "").strip(),
        "title": (title or "").strip(),
        "song": _song(artist, title),
        "duration_sec": round((duration_ms or 0) / 1000),
        "next": (next_title or "").strip(),
        "started_at": (now or datetime.now()).isoformat(timespec="seconds"),
    }
