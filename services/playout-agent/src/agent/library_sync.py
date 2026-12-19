"""
═══════════════════════════════════════════════════════════════════════════════
        LIBRARY SYNC — Sincronização API + Cache Offline (P5-8 / H3)
═══════════════════════════════════════════════════════════════════════════════

Sincroniza faixas (`Track`) da API RadioHub para o índice local e faz cache
dos arquivos de áudio em disco para que a emissora continue tocando offline
mesmo sem internet.
"""

from __future__ import annotations

import json
import os
import urllib.request
from typing import Any, Callable, Dict, List, Optional


class LibrarySyncManager:
    """Sincroniza catálogo da API e mantém cache local offline por track_id."""

    def __init__(
        self,
        cache_dir: str = "data/track_cache",
        indexer: Optional[object] = None,
    ) -> None:
        self.cache_dir = cache_dir
        self.indexer = indexer
        os.makedirs(self.cache_dir, exist_ok=True)
        self._manifest_path = os.path.join(self.cache_dir, "manifest.json")
        self._manifest: Dict[str, Dict[str, Any]] = self._load_manifest()

    def _load_manifest(self) -> Dict[str, Dict[str, Any]]:
        if os.path.exists(self._manifest_path):
            try:
                with open(self._manifest_path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return {}
        return {}

    def _save_manifest(self) -> None:
        from src.utils.atomic_io import atomic_write_json
        atomic_write_json(self._manifest_path, self._manifest)

    def get_local_path(self, track_id: str) -> Optional[str]:
        """Retorna o caminho em cache local se o arquivo existir no disco (offline-ready)."""
        entry = self._manifest.get(track_id)
        if not entry:
            return None
        local = entry.get("local_path")
        if local and os.path.exists(local):
            return local
        return None

    def sync_tracks(
        self,
        api_base_url: str,
        agent_token: str,
        tracks_payload: Optional[List[Dict[str, Any]]] = None,
        downloader: Optional[Callable[[str, str], bool]] = None,
    ) -> List[str]:
        """
        Baixa faixas da API para o cache local e atualiza metadados/cues no índice.
        Retorna a lista de track_ids sincronizados.
        """
        if tracks_payload is None:
            url = f"{api_base_url.rstrip('/')}/api/v1/tracks"
            req = urllib.request.Request(
                url,
                headers={"Accept": "application/json", "x-agent-token": agent_token},
                method="GET",
            )
            with urllib.request.urlopen(req, timeout=15.0) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                tracks_payload = body.get("data", body) if isinstance(body, dict) else body

        def _default_download(file_url: str, dest: str) -> bool:
            full_url = file_url if file_url.startswith("http") else f"{api_base_url.rstrip('/')}/{file_url.lstrip('/')}"
            req = urllib.request.Request(full_url, headers={"x-agent-token": agent_token})
            with urllib.request.urlopen(req, timeout=30.0) as r, open(dest, "wb") as out:
                out.write(r.read())
            return True

        dl_fn = downloader or _default_download
        synced: List[str] = []

        for tr in tracks_payload or []:
            tid = str(tr.get("id") or "")
            file_url = str(tr.get("fileUrl") or "")
            if not tid or not file_url:
                continue
            ext = os.path.splitext(file_url.split("?")[0])[1] or ".mp3"
            local_path = os.path.join(self.cache_dir, f"{tid}{ext}")

            if not os.path.exists(local_path):
                if not dl_fn(file_url, local_path):
                    continue

            self._manifest[tid] = {
                "track_id": tid,
                "local_path": local_path,
                "title": tr.get("title", ""),
                "artist": tr.get("artist", ""),
                "category": tr.get("category", "MUSIC"),
            }

            if self.indexer and hasattr(self.indexer, "update_track_metadata"):
                self.indexer.update_track_metadata(
                    local_path,
                    {
                        "title": tr.get("title", ""),
                        "artist": tr.get("artist", ""),
                        "album": tr.get("album", ""),
                        "category": tr.get("category", "MUSIC"),
                        "genre": tr.get("genre", ""),
                        "isrc": tr.get("isrc", ""),
                        "composers": tr.get("composers", ""),
                        "performer": tr.get("performer", ""),
                        "record_label": tr.get("recordLabel", ""),
                        "language": tr.get("language", ""),
                    },
                )
            synced.append(tid)

        self._save_manifest()
        return synced
