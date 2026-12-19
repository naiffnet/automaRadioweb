"""
═══════════════════════════════════════════════════════════════════════════════
                LOG MODEL — Modelo de Log Diário Tipado (P3-1 / C1)
═══════════════════════════════════════════════════════════════════════════════

Define os contratos formais do log diário de transmissão:
- LogItemType: música, vinheta, comercial, bloco comercial, locução/VT,
  notícia, clima, evento, stream externo, filler, Voz do Brasil.
- TimingMode: normal (sequencial), soft_fixed (espera terminar), hard_fixed (corta).
- PlayoutMode: AUTO (contínuo), ASSIST (para ao fim da faixa), MANUAL.
- LogStore: persistência em SQLite.
- migrate_mpl_to_log: migra arquivos .mpl legados sem perda de dados.
"""

from __future__ import annotations

import json
import os
import sqlite3
import uuid
from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class LogItemType(str, Enum):
    MUSIC = "MUSIC"
    JINGLE = "JINGLE"
    COMMERCIAL = "COMMERCIAL"
    COMMERCIAL_BREAK = "COMMERCIAL_BREAK"
    VOICE_TRACK = "VOICE_TRACK"
    NEWS = "NEWS"
    WEATHER = "WEATHER"
    EVENT = "EVENT"
    STREAM = "STREAM"
    FILLER = "FILLER"
    VOZ_DO_BRASIL = "VOZ_DO_BRASIL"


class TimingMode(str, Enum):
    NORMAL = "normal"
    SOFT_FIXED = "soft"
    HARD_FIXED = "hard"


class PlayoutMode(str, Enum):
    AUTO = "AUTO"
    ASSIST = "ASSIST"
    MANUAL = "MANUAL"


@dataclass
class LogItem:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    item_type: LogItemType = LogItemType.MUSIC
    title: str = ""
    artist: str = ""
    path: str = ""
    duration_sec: float = 0.0
    category: str = "MUSIC"
    timing_mode: TimingMode = TimingMode.NORMAL
    scheduled_time_sec: Optional[float] = None  # segundos desde 00:00:00 do dia
    cue_in_ms: int = 0
    intro_ms: int = 0
    segue_ms: int = 0
    cue_out_ms: int = 0
    droppable: bool = False  # pode ser removido no back-timing se sobrar tempo
    track_id: Optional[str] = None
    advertiser_id: Optional[str] = None
    source: str = "LOG"
    metadata: Dict[str, Any] = field(default_factory=dict)
    # Campos projetados pelo motor de tempo (P3-2)
    projected_start_sec: Optional[float] = None
    projected_end_sec: Optional[float] = None
    trimmed_duration_sec: Optional[float] = None
    played: bool = False

    def effective_duration(self) -> float:
        """Duração efetiva considerando cue-in e segue/cue-out."""
        if self.trimmed_duration_sec is not None:
            return max(0.0, self.trimmed_duration_sec)
        start_s = max(0.0, self.cue_in_ms / 1000.0)
        if self.segue_ms > self.cue_in_ms:
            return max(0.0, (self.segue_ms - self.cue_in_ms) / 1000.0)
        if self.cue_out_ms > self.cue_in_ms:
            return max(0.0, (self.cue_out_ms - self.cue_in_ms) / 1000.0)
        return max(0.0, self.duration_sec - start_s)

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["item_type"] = self.item_type.value
        d["timing_mode"] = self.timing_mode.value
        return d

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "LogItem":
        raw_type = data.get("item_type", LogItemType.MUSIC.value)
        try:
            item_type = LogItemType(raw_type)
        except ValueError:
            item_type = LogItemType.MUSIC

        raw_timing = data.get("timing_mode", TimingMode.NORMAL.value)
        try:
            timing_mode = TimingMode(raw_timing)
        except ValueError:
            timing_mode = TimingMode.NORMAL

        return cls(
            id=str(data.get("id") or uuid.uuid4()),
            item_type=item_type,
            title=str(data.get("title") or ""),
            artist=str(data.get("artist") or ""),
            path=str(data.get("path") or ""),
            duration_sec=float(data.get("duration_sec") or 0.0),
            category=str(data.get("category") or item_type.value),
            timing_mode=timing_mode,
            scheduled_time_sec=(
                float(data["scheduled_time_sec"])
                if data.get("scheduled_time_sec") is not None
                else None
            ),
            cue_in_ms=int(data.get("cue_in_ms") or 0),
            intro_ms=int(data.get("intro_ms") or 0),
            segue_ms=int(data.get("segue_ms") or 0),
            cue_out_ms=int(data.get("cue_out_ms") or 0),
            droppable=bool(data.get("droppable", False)),
            track_id=data.get("track_id"),
            advertiser_id=data.get("advertiser_id"),
            source=str(data.get("source") or "LOG"),
            metadata=dict(data.get("metadata") or {}),
            projected_start_sec=data.get("projected_start_sec"),
            projected_end_sec=data.get("projected_end_sec"),
            trimmed_duration_sec=data.get("trimmed_duration_sec"),
            played=bool(data.get("played", False)),
        )


@dataclass
class DailyLog:
    log_date: str  # YYYY-MM-DD
    station_id: str = "default"
    items: List[LogItem] = field(default_factory=list)
    source: str = "LOCAL"  # API, LOCAL, CONTINGENCY, MPL_MIGRATED

    def to_dict(self) -> Dict[str, Any]:
        return {
            "log_date": self.log_date,
            "station_id": self.station_id,
            "source": self.source,
            "items": [item.to_dict() for item in self.items],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DailyLog":
        return cls(
            log_date=str(data.get("log_date") or ""),
            station_id=str(data.get("station_id") or "default"),
            source=str(data.get("source") or "LOCAL"),
            items=[LogItem.from_dict(i) for i in (data.get("items") or [])],
        )


class LogStore:
    """Persistência SQLite para logs diários do agente (P3-1)."""

    def __init__(self, db_path: str = "data/daily_logs.db") -> None:
        self._db_path = db_path
        os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS daily_logs (
                    log_date TEXT NOT NULL,
                    station_id TEXT NOT NULL,
                    source TEXT NOT NULL DEFAULT 'LOCAL',
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (log_date, station_id)
                );
                CREATE TABLE IF NOT EXISTS log_items (
                    id TEXT PRIMARY KEY,
                    log_date TEXT NOT NULL,
                    station_id TEXT NOT NULL,
                    position INTEGER NOT NULL,
                    payload_json TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_log_items_date
                    ON log_items (log_date, station_id, position);
                """
            )

    def save_log(self, log: DailyLog) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO daily_logs (log_date, station_id, source, updated_at)
                VALUES (?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(log_date, station_id) DO UPDATE SET
                    source = excluded.source,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (log.log_date, log.station_id, log.source),
            )
            conn.execute(
                "DELETE FROM log_items WHERE log_date = ? AND station_id = ?",
                (log.log_date, log.station_id),
            )
            for idx, item in enumerate(log.items):
                conn.execute(
                    """
                    INSERT INTO log_items (id, log_date, station_id, position, payload_json)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        item.id,
                        log.log_date,
                        log.station_id,
                        idx,
                        json.dumps(item.to_dict(), ensure_ascii=False),
                    ),
                )

    def load_log(self, log_date: str, station_id: str = "default") -> Optional[DailyLog]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT log_date, station_id, source FROM daily_logs WHERE log_date = ? AND station_id = ?",
                (log_date, station_id),
            ).fetchone()
            if not row:
                return None
            item_rows = conn.execute(
                "SELECT payload_json FROM log_items WHERE log_date = ? AND station_id = ? ORDER BY position ASC",
                (log_date, station_id),
            ).fetchall()
            items = [LogItem.from_dict(json.loads(r["payload_json"])) for r in item_rows]
            return DailyLog(
                log_date=row["log_date"],
                station_id=row["station_id"],
                source=row["source"],
                items=items,
            )

    def list_dates(self, station_id: str = "default") -> List[str]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT log_date FROM daily_logs WHERE station_id = ? ORDER BY log_date DESC",
                (station_id,),
            ).fetchall()
            return [r["log_date"] for r in rows]


def _infer_type_from_mpl_item(raw: Dict[str, Any]) -> LogItemType:
    item_type = str(raw.get("type", "file")).lower()
    cat = str(raw.get("category", "")).lower()
    if item_type in ("ai_task", "tts"):
        return LogItemType.VOICE_TRACK
    if item_type == "stream":
        return LogItemType.STREAM
    if "vinheta" in cat or "jingle" in cat or "carimbo" in cat:
        return LogItemType.JINGLE
    if "locucao" in cat or "locução" in cat:
        return LogItemType.VOICE_TRACK
    if "comercial" in cat or "spot" in cat or "ad" in cat:
        return LogItemType.COMMERCIAL
    if "noticia" in cat or "news" in cat:
        return LogItemType.NEWS
    if "clima" in cat or "weather" in cat:
        return LogItemType.WEATHER
    return LogItemType.MUSIC


def migrate_mpl_to_log(mpl_path: str, log_date: str, station_id: str = "default") -> DailyLog:
    """Migra um arquivo .mpl legado (JSON ou lista de caminhos) para DailyLog sem perda."""
    items: List[LogItem] = []
    with open(mpl_path, "r", encoding="utf-8") as f:
        content = f.read().strip()

    if not content:
        return DailyLog(log_date=log_date, station_id=station_id, source="MPL_MIGRATED", items=[])

    raw_list: List[Any] = []
    try:
        parsed = json.loads(content)
        if isinstance(parsed, list):
            raw_list = parsed
        elif isinstance(parsed, dict):
            raw_list = parsed.get("items") or parsed.get("tracks") or parsed.get("playlist") or []
    except json.JSONDecodeError:
        # Formato texto linha-a-linha
        for line in content.splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                raw_list.append({"path": line, "type": "file"})

    for entry in raw_list:
        if isinstance(entry, str):
            entry = {"path": entry, "type": "file"}
        if not isinstance(entry, dict):
            continue
        items.append(playlist_item_to_log_item(entry, source="MPL_MIGRATED"))

    return DailyLog(log_date=log_date, station_id=station_id, source="MPL_MIGRATED", items=items)


def playlist_item_to_log_item(entry: Dict[str, Any], source: str = "LOCAL") -> LogItem:
    """Converts a playlist/.mpl item dict into a typed LogItem, keeping the original in metadata."""
    path = str(entry.get("path") or "")
    title = str(entry.get("title") or entry.get("name") or (os.path.basename(path) if path else "Item"))
    artist = str(entry.get("artist") or "")
    duration = float(entry.get("duration") or entry.get("duration_sec") or 0.0)
    if duration > 10_000:
        # Alguns .mpl salvavam duração em ms
        duration = duration / 1000.0
    ltype = _infer_type_from_mpl_item(entry)
    try:
        timing_mode = TimingMode(entry.get("timing_mode") or TimingMode.NORMAL.value)
    except ValueError:
        timing_mode = TimingMode.NORMAL
    scheduled = entry.get("scheduled_time_sec")
    # The playlist item's own id stays in metadata["legacy"]: log_items.id is unique across days
    return LogItem(
        item_type=ltype,
        title=title,
        artist=artist,
        path=path,
        duration_sec=duration,
        category=str(entry.get("category") or ltype.value),
        timing_mode=timing_mode if scheduled is not None else TimingMode.NORMAL,
        scheduled_time_sec=float(scheduled) if scheduled is not None else None,
        source=source,
        metadata={"legacy": entry},
    )
