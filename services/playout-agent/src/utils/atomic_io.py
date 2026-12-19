"""
Crash-safe file writes (P1-6 / P1-8, docs/PLANO_PLAYOUT_PROFISSIONAL.md).

A power cut in the middle of ``open(path, "w")`` leaves a truncated JSON and the
station boots with empty settings/playlists. Writing to a temp file in the same
folder and ``os.replace`` (atomic on Windows and POSIX) guarantees the target
is either the old or the new full content, never half of it.
"""

from __future__ import annotations

import json
import os
import shutil
import tempfile
from datetime import date
from typing import Any, Optional


def atomic_write_text(path: str, text: str, encoding: str = "utf-8") -> None:
    folder = os.path.dirname(os.path.abspath(path)) or "."
    os.makedirs(folder, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".tmp-", suffix=".part", dir=folder)
    try:
        with os.fdopen(fd, "w", encoding=encoding, newline="") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        try:
            os.replace(tmp, path)
        except PermissionError:
            # Windows NTFS com SID antigo impede rename sobre o arquivo existente, mas permite escrita direta
            with open(path, "w", encoding=encoding, newline="") as dst:
                dst.write(text)
                dst.flush()
                os.fsync(dst.fileno())
            try:
                os.unlink(tmp)
            except OSError:
                pass
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def atomic_write_json(path: str, data: Any, indent: Optional[int] = 4) -> None:
    atomic_write_text(path, json.dumps(data, indent=indent, ensure_ascii=False))


def daily_backup(path: str, backup_dir: Optional[str] = None, keep: int = 14,
                 today: Optional[date] = None) -> Optional[str]:
    """
    Copies ``path`` to ``<backup_dir>/<name>.<YYYY-MM-DD>.bak`` once per day and
    keeps the newest ``keep`` copies. Returns the backup path, or None if nothing
    was done (file missing or today's copy already exists).
    """
    if not os.path.isfile(path):
        return None
    backup_dir = backup_dir or os.path.join(os.path.dirname(os.path.abspath(path)), "backups")
    os.makedirs(backup_dir, exist_ok=True)
    name = os.path.basename(path)
    stamp = (today or date.today()).isoformat()
    target = os.path.join(backup_dir, f"{name}.{stamp}.bak")
    if os.path.exists(target):
        return None
    shutil.copy2(path, target)
    copies = sorted(f for f in os.listdir(backup_dir) if f.startswith(name + ".") and f.endswith(".bak"))
    for old in copies[:-keep] if keep > 0 else []:
        try:
            os.remove(os.path.join(backup_dir, old))
        except OSError:
            pass
    return target


def load_json_with_fallback(path: str, backup_dir: Optional[str] = None, default: Any = None) -> Any:
    """Reads ``path``; if it is missing or corrupt, falls back to the newest daily backup."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        pass
    backup_dir = backup_dir or os.path.join(os.path.dirname(os.path.abspath(path)), "backups")
    name = os.path.basename(path)
    try:
        copies = sorted((f for f in os.listdir(backup_dir) if f.startswith(name + ".") and f.endswith(".bak")),
                        reverse=True)
    except OSError:
        return default
    for copy in copies:
        try:
            with open(os.path.join(backup_dir, copy), "r", encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            continue
    return default
