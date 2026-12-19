"""
═══════════════════════════════════════════════════════════════════════════════
                LOG I/O — Importação e Exportação de Logs (P3-4 / C5)
═══════════════════════════════════════════════════════════════════════════════

Importa logs da API RadioHub (`GET /api/v1/radios/:id/logs/:date`) e dos
formatos padrão de mercado: M3U/M3U8, PLS, CSV e XSPF. Exporta para M3U.
"""

from __future__ import annotations

import configparser
import csv
import io
import json
import os
import urllib.request
import xml.etree.ElementTree as ET
from typing import Any, Dict, List, Optional

from src.spec.log_model import DailyLog, LogItem, LogItemType, TimingMode


def parse_api_log(payload: Dict[str, Any], log_date: str = "", station_id: str = "default") -> DailyLog:
    """Converte o JSON retornado por GET /api/v1/radios/:id/logs/:date em DailyLog."""
    date_str = str(payload.get("date") or payload.get("log_date") or log_date)
    radio_id = str(payload.get("radioId") or payload.get("station_id") or station_id)
    raw_items = payload.get("items") or []
    items: List[LogItem] = []

    for raw in raw_items:
        cat = str(raw.get("category") or "MUSIC").upper()
        try:
            ltype = LogItemType(cat)
        except ValueError:
            ltype = LogItemType.COMMERCIAL if cat == "AD_SPOT" else LogItemType.MUSIC

        timing = TimingMode.NORMAL
        if raw.get("isExactTiming") or raw.get("timingMode") == "hard":
            timing = TimingMode.HARD_FIXED
        elif raw.get("timingMode") == "soft":
            timing = TimingMode.SOFT_FIXED

        sched_sec = raw.get("scheduledTimeSec")
        if sched_sec is None and raw.get("scheduledTime"):
            sched_sec = _parse_hhmmss(str(raw["scheduledTime"]))

        items.append(
            LogItem(
                id=str(raw.get("id") or ""),
                item_type=ltype,
                title=str(raw.get("title") or ""),
                artist=str(raw.get("artist") or ""),
                path=str(raw.get("fileUrl") or raw.get("path") or ""),
                duration_sec=float(raw.get("durationSec") or raw.get("duration_sec") or 0.0),
                category=cat,
                timing_mode=timing,
                scheduled_time_sec=float(sched_sec) if sched_sec is not None else None,
                cue_in_ms=int(raw.get("cueInMs") or 0),
                intro_ms=int(raw.get("introMs") or 0),
                segue_ms=int(raw.get("outroMs") or raw.get("segueMs") or 0),
                cue_out_ms=int(raw.get("cueOutMs") or 0),
                track_id=raw.get("trackId"),
                advertiser_id=raw.get("advertiserId"),
                source="API",
                metadata=dict(raw.get("metadata") or {}),
            )
        )

    return DailyLog(log_date=date_str, station_id=radio_id, source="API", items=items)


def fetch_log_from_api(
    api_base_url: str,
    radio_id: str,
    log_date: str,
    agent_token: str,
    timeout_sec: float = 10.0,
) -> DailyLog:
    """Baixa o log diário da API RadioHub autenticado com x-agent-token."""
    url = f"{api_base_url.rstrip('/')}/api/v1/radios/{radio_id}/logs/{log_date}"
    req = urllib.request.Request(
        url,
        headers={
            "Accept": "application/json",
            "x-agent-token": agent_token,
        },
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return parse_api_log(data, log_date=log_date, station_id=radio_id)


def import_m3u(content: str, log_date: str = "", station_id: str = "default") -> DailyLog:
    """Importa playlist M3U / M3U8 estendido (#EXTINF)."""
    items: List[LogItem] = []
    pending_dur = 0.0
    pending_title = ""
    pending_artist = ""

    for raw_line in content.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("#EXTM3U"):
            continue
        if line.startswith("#EXTINF:"):
            meta = line[len("#EXTINF:"):]
            dur_part, _, label = meta.partition(",")
            try:
                pending_dur = max(0.0, float(dur_part.strip()))
            except ValueError:
                pending_dur = 0.0
            if " - " in label:
                pending_artist, _, pending_title = label.partition(" - ")
                pending_artist = pending_artist.strip()
                pending_title = pending_title.strip()
            else:
                pending_artist = ""
                pending_title = label.strip()
            continue
        if line.startswith("#"):
            continue

        title = pending_title or os.path.basename(line)
        items.append(
            LogItem(
                item_type=LogItemType.MUSIC,
                title=title,
                artist=pending_artist,
                path=line,
                duration_sec=pending_dur,
                source="M3U",
            )
        )
        pending_dur = 0.0
        pending_title = ""
        pending_artist = ""

    return DailyLog(log_date=log_date, station_id=station_id, source="M3U", items=items)


def export_m3u(log: DailyLog) -> str:
    """Exporta um DailyLog para o formato M3U8 estendido."""
    lines = ["#EXTM3U"]
    for item in log.items:
        dur = int(round(item.effective_duration() or item.duration_sec))
        label = f"{item.artist} - {item.title}" if item.artist else item.title
        lines.append(f"#EXTINF:{dur},{label}")
        lines.append(item.path)
    return "\n".join(lines) + "\n"


def import_pls(content: str, log_date: str = "", station_id: str = "default") -> DailyLog:
    """Importa playlist PLS (INI [playlist])."""
    parser = configparser.ConfigParser(interpolation=None)
    parser.read_string(content)
    section = None
    for s in parser.sections():
        if s.lower() == "playlist":
            section = parser[s]
            break
    if section is None:
        return DailyLog(log_date=log_date, station_id=station_id, source="PLS", items=[])

    count = int(section.get("numberofentries", "0"))
    items: List[LogItem] = []
    for i in range(1, count + 1):
        path = section.get(f"file{i}", "").strip()
        if not path:
            continue
        title = section.get(f"title{i}", os.path.basename(path)).strip()
        try:
            length = max(0.0, float(section.get(f"length{i}", "0")))
        except ValueError:
            length = 0.0
        artist = ""
        if " - " in title:
            artist, _, title = title.partition(" - ")
        items.append(
            LogItem(
                item_type=LogItemType.MUSIC,
                title=title.strip(),
                artist=artist.strip(),
                path=path,
                duration_sec=length,
                source="PLS",
            )
        )
    return DailyLog(log_date=log_date, station_id=station_id, source="PLS", items=items)


def import_csv(content: str, log_date: str = "", station_id: str = "default") -> DailyLog:
    """Importa log em CSV (colunas: title, artist, path, duration_sec, category, scheduled_time, timing_mode)."""
    reader = csv.DictReader(io.StringIO(content))
    items: List[LogItem] = []
    for row in reader:
        norm = {k.strip().lower(): (v.strip() if v else "") for k, v in row.items() if k}
        path = norm.get("path") or norm.get("file") or ""
        title = norm.get("title") or os.path.basename(path)
        artist = norm.get("artist") or ""
        try:
            dur = float(norm.get("duration_sec") or norm.get("duration") or 0.0)
        except ValueError:
            dur = 0.0
        cat = (norm.get("category") or "MUSIC").upper()
        try:
            ltype = LogItemType(cat)
        except ValueError:
            ltype = LogItemType.MUSIC
        raw_timing = (norm.get("timing_mode") or "normal").lower()
        try:
            tmode = TimingMode(raw_timing)
        except ValueError:
            tmode = TimingMode.NORMAL
        sched_str = norm.get("scheduled_time") or ""
        sched_sec = _parse_hhmmss(sched_str) if sched_str else None
        items.append(
            LogItem(
                item_type=ltype,
                title=title,
                artist=artist,
                path=path,
                duration_sec=dur,
                category=cat,
                timing_mode=tmode,
                scheduled_time_sec=sched_sec,
                source="CSV",
            )
        )
    return DailyLog(log_date=log_date, station_id=station_id, source="CSV", items=items)


def import_xspf(content: str, log_date: str = "", station_id: str = "default") -> DailyLog:
    """Importa playlist XSPF (XML Shareable Playlist Format)."""
    root = ET.fromstring(content)
    ns = ""
    if root.tag.startswith("{"):
        ns = root.tag.split("}")[0] + "}"

    items: List[LogItem] = []
    track_list = root.find(f"{ns}trackList")
    if track_list is not None:
        for tr in track_list.findall(f"{ns}track"):
            loc = (tr.findtext(f"{ns}location") or "").strip()
            title = (tr.findtext(f"{ns}title") or os.path.basename(loc)).strip()
            artist = (tr.findtext(f"{ns}creator") or "").strip()
            dur_ms_str = (tr.findtext(f"{ns}duration") or "0").strip()
            try:
                dur_sec = max(0.0, float(dur_ms_str) / 1000.0)
            except ValueError:
                dur_sec = 0.0
            items.append(
                LogItem(
                    item_type=LogItemType.MUSIC,
                    title=title,
                    artist=artist,
                    path=loc,
                    duration_sec=dur_sec,
                    source="XSPF",
                )
            )
    return DailyLog(log_date=log_date, station_id=station_id, source="XSPF", items=items)


def _parse_hhmmss(value: str) -> Optional[float]:
    parts = value.strip().split(":")
    try:
        if len(parts) == 2:
            return int(parts[0]) * 3600 + int(parts[1]) * 60
        if len(parts) == 3:
            return int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
    except ValueError:
        return None
    return None
