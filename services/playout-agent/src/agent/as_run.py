"""
As-Run Broadcast Ledger Recorder.
Generates immutable playback proof logs for ECAD, rights holders, and advertiser verification.
Persists locally in append-only format and emits evt.broadcast.as_run events.
"""

import os
import json
import sqlite3
import uuid
from datetime import datetime, timezone
from typing import Optional, Dict, Any, Callable
from dataclasses import dataclass, asdict
from src.utils.audio_utils import safe_log


@dataclass
class AsRunEntry:
    id: str
    station_id: str
    track_id: str
    title: str
    artist: str
    category: str  # MUSIC, AD_SPOT, JINGLE, NEWS, etc.
    source: str    # AUTO_DJ, MANUAL, CLOCK, OVERLAY, FALLBACK
    started_at: str
    ended_at: str
    duration_sec: int
    played_sec: int
    is_reconciled: bool
    advertiser_id: Optional[str] = None
    program_id: Optional[str] = None
    album: Optional[str] = None
    metadata_json: Optional[str] = None


class AsRunRecorder:
    """
    Broadcast As-Run Logger.
    Logs each played item to an immutable local SQLite database
    and dispatches standardized AsRunLogEvent messages.
    """

    def __init__(
        self,
        station_id: str,
        db_path: str = "data/as_run_ledger.db",
        on_event_dispatched: Optional[Callable[[Dict[str, Any]], None]] = None,
    ):
        self.station_id = station_id
        self.db_path = db_path
        self.on_event_dispatched = on_event_dispatched
        self._current_item: Optional[Dict[str, Any]] = None
        self._init_db()

    def _init_db(self):
        os.makedirs(os.path.dirname(os.path.abspath(self.db_path)), exist_ok=True)
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS as_run_logs (
                        id TEXT PRIMARY KEY,
                        station_id TEXT NOT NULL,
                        track_id TEXT NOT NULL,
                        title TEXT NOT NULL,
                        artist TEXT NOT NULL,
                        category TEXT NOT NULL,
                        source TEXT NOT NULL,
                        started_at TEXT NOT NULL,
                        ended_at TEXT NOT NULL,
                        duration_sec INTEGER NOT NULL,
                        played_sec INTEGER NOT NULL,
                        is_reconciled INTEGER NOT NULL,
                        advertiser_id TEXT,
                        program_id TEXT,
                        album TEXT,
                        metadata_json TEXT,
                        synced INTEGER NOT NULL DEFAULT 0,
                        created_at TEXT NOT NULL
                    )
                """)
                # Migração segura para bancos já existentes sem a coluna synced
                cols = {r[1] for r in conn.execute("PRAGMA table_info(as_run_logs)").fetchall()}
                if "synced" not in cols:
                    conn.execute("ALTER TABLE as_run_logs ADD COLUMN synced INTEGER NOT NULL DEFAULT 0")
                conn.execute("CREATE INDEX IF NOT EXISTS idx_asrun_station_date ON as_run_logs(station_id, started_at)")
                conn.execute("CREATE INDEX IF NOT EXISTS idx_asrun_advertiser ON as_run_logs(advertiser_id, started_at)")
                conn.commit()
        except Exception as e:
            safe_log(f"[AsRunRecorder] Error initializing database: {e}")

    def on_track_started(
        self,
        track_id: str,
        title: str,
        artist: str,
        duration_sec: int,
        category: str = "MUSIC",
        source: str = "AUTO_DJ",
        advertiser_id: Optional[str] = None,
        program_id: Optional[str] = None,
        album: Optional[str] = None,
        extra_metadata: Optional[Dict[str, Any]] = None,
    ):
        """Called when a track or spot begins playing."""
        now_iso = datetime.now(timezone.utc).isoformat()
        self._current_item = {
            "track_id": track_id,
            "title": title,
            "artist": artist,
            "duration_sec": duration_sec,
            "category": category,
            "source": source,
            "started_at": now_iso,
            "start_perf": datetime.now(),
            "advertiser_id": advertiser_id,
            "program_id": program_id,
            "album": album,
            "extra_metadata": extra_metadata or {},
        }
        safe_log(f"[AsRunRecorder] Track Started: '{title}' by '{artist}' ({category})")

    def on_track_ended(
        self,
        track_id: Optional[str] = None,
        reason: str = "COMPLETED",
        actual_played_sec: Optional[int] = None,
    ) -> Optional[AsRunEntry]:
        """
        Called when a track or spot ends. Finalizes the entry and saves to immutable ledger.
        """
        if not self._current_item:
            return None

        now_iso = datetime.now(timezone.utc).isoformat()
        start_perf = self._current_item.get("start_perf")
        calc_played_sec = int((datetime.now() - start_perf).total_seconds()) if start_perf else 0
        played_sec = actual_played_sec if actual_played_sec is not None else calc_played_sec
        duration_sec = self._current_item.get("duration_sec", 0)

        # Reconciliation: For AD_SPOT, must have played at least 85% of scheduled duration
        is_reconciled = True
        if self._current_item.get("category") == "AD_SPOT":
            min_required = int(duration_sec * 0.85)
            is_reconciled = played_sec >= min_required and reason != "ERROR"

        entry_id = f"asrun_{uuid.uuid4().hex[:16]}"
        entry = AsRunEntry(
            id=entry_id,
            station_id=self.station_id,
            track_id=self._current_item.get("track_id", "unknown"),
            title=self._current_item.get("title", "Unknown"),
            artist=self._current_item.get("artist", "Unknown"),
            category=self._current_item.get("category", "MUSIC"),
            source=self._current_item.get("source", "AUTO_DJ"),
            started_at=self._current_item.get("started_at", now_iso),
            ended_at=now_iso,
            duration_sec=duration_sec,
            played_sec=played_sec,
            is_reconciled=is_reconciled,
            advertiser_id=self._current_item.get("advertiser_id"),
            program_id=self._current_item.get("program_id"),
            album=self._current_item.get("album"),
            metadata_json=json.dumps({
                "reason": reason,
                **self._current_item.get("extra_metadata", {})
            }),
        )

        self._persist_entry(entry)
        self._current_item = None

        # Dispatch event
        if self.on_event_dispatched:
            try:
                event_dict = {
                    "id": f"evt_{uuid.uuid4().hex[:12]}",
                    "stationId": self.station_id,
                    "type": "evt.broadcast.as_run",
                    "timestamp": now_iso,
                    "trackId": entry.track_id,
                    "assetType": entry.category,
                    "title": entry.title,
                    "artist": entry.artist,
                    "album": entry.album,
                    "startedAt": entry.started_at,
                    "endedAt": entry.ended_at,
                    "durationSec": entry.duration_sec,
                    "playedSec": entry.played_sec,
                    "advertiserId": entry.advertiser_id,
                    "programId": entry.program_id,
                    "source": entry.source,
                    "isReconciliationOk": entry.is_reconciled,
                }
                self.on_event_dispatched(event_dict)
            except Exception as e:
                safe_log(f"[AsRunRecorder] Error dispatching as-run event: {e}")

        safe_log(f"[AsRunRecorder] Track Ended: '{entry.title}' played {entry.played_sec}s / {entry.duration_sec}s (Reconciled: {entry.is_reconciled})")
        return entry

    def _persist_entry(self, entry: AsRunEntry):
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    """
                    INSERT INTO as_run_logs (
                        id, station_id, track_id, title, artist, category, source,
                        started_at, ended_at, duration_sec, played_sec, is_reconciled,
                        advertiser_id, program_id, album, metadata_json, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        entry.id,
                        entry.station_id,
                        entry.track_id,
                        entry.title,
                        entry.artist,
                        entry.category,
                        entry.source,
                        entry.started_at,
                        entry.ended_at,
                        entry.duration_sec,
                        entry.played_sec,
                        1 if entry.is_reconciled else 0,
                        entry.advertiser_id,
                        entry.program_id,
                        entry.album,
                        entry.metadata_json,
                        datetime.now(timezone.utc).isoformat(),
                    ),
                )
                conn.commit()
        except Exception as e:
            safe_log(f"[AsRunRecorder] Failed to persist as-run entry to SQLite: {e}")

    def record_immediate(
        self,
        title: str,
        artist: str = "Unknown",
        category: str = "MUSIC",
        source: str = "AUTO_DJ",
        duration_sec: int = 0,
        played_sec: Optional[int] = None,
        track_id: str = "unknown",
        advertiser_id: Optional[str] = None,
        program_id: Optional[str] = None,
        album: Optional[str] = None,
        started_at: Optional[str] = None,
        ended_at: Optional[str] = None,
        extra_metadata: Optional[Dict[str, Any]] = None,
    ) -> AsRunEntry:
        """
        Registra imediatamente qualquer ponto de reprodução (música, vinheta,
        carimbo, cartucho, spot comercial, locução, evento, entrada externa)
        sem interferir no item ativo do deck principal.
        """
        now_iso = datetime.now(timezone.utc).isoformat()
        p_sec = duration_sec if played_sec is None else int(played_sec)
        is_reconciled = True
        if category == "AD_SPOT" and duration_sec > 0:
            is_reconciled = p_sec >= int(duration_sec * 0.85)

        entry = AsRunEntry(
            id=f"asrun_{uuid.uuid4().hex[:16]}",
            station_id=self.station_id,
            track_id=track_id,
            title=title,
            artist=artist,
            category=category,
            source=source,
            started_at=started_at or now_iso,
            ended_at=ended_at or now_iso,
            duration_sec=int(duration_sec),
            played_sec=int(p_sec),
            is_reconciled=is_reconciled,
            advertiser_id=advertiser_id,
            program_id=program_id,
            album=album,
            metadata_json=json.dumps(extra_metadata or {}, ensure_ascii=False),
        )
        self._persist_entry(entry)
        return entry

    def list_entries(
        self,
        start_iso: Optional[str] = None,
        end_iso: Optional[str] = None,
        category: Optional[str] = None,
        advertiser_id: Optional[str] = None,
    ) -> list[Dict[str, Any]]:
        """Consulta registros do ledger local (para relatórios ECAD, certificados, etc.)."""
        clauses = ["station_id = ?"]
        params: list[Any] = [self.station_id]
        if start_iso:
            clauses.append("started_at >= ?")
            params.append(start_iso)
        if end_iso:
            clauses.append("started_at <= ?")
            params.append(end_iso)
        if category:
            clauses.append("category = ?")
            params.append(category)
        if advertiser_id:
            clauses.append("advertiser_id = ?")
            params.append(advertiser_id)

        sql = f"SELECT * FROM as_run_logs WHERE {' AND '.join(clauses)} ORDER BY started_at ASC"
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            return [dict(r) for r in conn.execute(sql, params).fetchall()]

    def list_unsynced(self, limit: int = 100) -> list[Dict[str, Any]]:
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "SELECT * FROM as_run_logs WHERE synced = 0 ORDER BY started_at ASC LIMIT ?",
                (int(limit),),
            ).fetchall()
            return [dict(r) for r in rows]

    def mark_synced(self, entry_id: str, state: int = 1) -> None:
        """state: 1 = aceito pela API; 2 = recusado de forma permanente (fica só no ledger local)."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("UPDATE as_run_logs SET synced = ? WHERE id = ?", (int(state), entry_id))
            conn.commit()

    def sync_pending_to_api(
        self,
        api_base_url: str,
        agent_token: str,
        sender: Optional[Callable[[str, Dict[str, Any], Dict[str, str]], bool]] = None,
        limit: int = 100,
    ) -> int:
        """
        Envia registros pendentes (fila offline) para POST /api/v1/as-run com
        x-agent-token. Retorna a quantidade sincronizada com sucesso.
        """
        import urllib.request

        pending = self.list_unsynced(limit=limit)
        if not pending:
            return 0

        url = f"{api_base_url.rstrip('/')}/api/v1/as-run"
        headers = {
            "Content-Type": "application/json",
            "x-agent-token": agent_token,
        }

        import urllib.error

        def _default_send(target_url: str, payload: Dict[str, Any], hdrs: Dict[str, str]):
            data = json.dumps(payload).encode("utf-8")
            req = urllib.request.Request(target_url, data=data, headers=hdrs, method="POST")
            try:
                with urllib.request.urlopen(req, timeout=10.0) as resp:
                    return resp.status
            except urllib.error.HTTPError as err:
                return err.code

        send_fn = sender or _default_send
        synced_count = 0

        for row in pending:
            payload = {
                "stationId": row["station_id"],
                "trackId": row["track_id"] if row["track_id"] != "unknown" else None,
                "title": row["title"],
                "artist": row["artist"],
                "category": row["category"],
                "startedAt": row["started_at"],
                "endedAt": row["ended_at"],
                "durationSec": int(row["duration_sec"]),
                "playedSec": int(row["played_sec"]),
                "source": row["source"],
                "isReconciled": bool(row["is_reconciled"]),
                "advertiserId": row["advertiser_id"],
                "programId": row["program_id"],
                "rawMetadata": row["metadata_json"],
            }
            # Remove chaves None para compatibilidade estrita com Zod .optional()
            payload = {k: v for k, v in payload.items() if v is not None}
            try:
                result = send_fn(url, payload, headers)
                # Senders may answer True/False or an HTTP status code
                status = (201 if result else 0) if isinstance(result, bool) else int(result or 0)
                if 200 <= status < 300:
                    self.mark_synced(row["id"])
                    synced_count += 1
                elif status in (400, 404, 409, 422):
                    # The API will never accept this row: keep it locally, don't block the queue
                    safe_log(f"[AsRunRecorder] API recusou {row['id']} (HTTP {status}); mantido só no ledger local.")
                    self.mark_synced(row["id"], state=2)
                else:
                    # 401/403 (token), 429, 5xx or no answer: retry later, in order
                    if status in (401, 403):
                        safe_log(f"[AsRunRecorder] Token de agente recusado pela API (HTTP {status}).")
                    break
            except Exception as e:
                safe_log(f"[AsRunRecorder] Falha ao sincronizar {row['id']} (ficará na fila offline): {e}")
                break

        return synced_count
