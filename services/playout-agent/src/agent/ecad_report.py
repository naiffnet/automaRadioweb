"""
═══════════════════════════════════════════════════════════════════════════════
                ECAD REPORT — Relatório Mensal ECAD (P4-5 / L3)
═══════════════════════════════════════════════════════════════════════════════

Gera o relatório mensal de programação musical para o ECAD a partir do ledger
As-Run SQLite combinado aos metadados da biblioteca (título, intérprete,
compositores, ISRC, data, hora, duração, tipo de execução).

Nota: O esquema de colunas (`ECAD_COLUMNS`) é configurável para alinhamento 1:1
caso a emissora utilize uma variação específica da planilha oficial do ECAD.
"""

from __future__ import annotations

import csv
import io
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional, Tuple

from src.agent.as_run import AsRunRecorder

# Colunas padrão ECAD para radiodifusão (separador ';', UTF-8 BOM para Excel BR)
DEFAULT_ECAD_COLUMNS: List[Tuple[str, str]] = [
    ("DATA", "date"),
    ("HORA_INICIO", "start_time"),
    ("TITULO", "title"),
    ("INTERPRETE", "performer"),
    ("COMPOSITORES", "composers"),
    ("ISRC", "isrc"),
    ("GRAVADORA", "record_label"),
    ("DURACAO_SEG", "played_sec"),
    ("TIPO_EXECUCAO", "execution_type"),
]


def _format_date_time(iso_str: str) -> Tuple[str, str]:
    try:
        dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        return dt.strftime("%d/%m/%Y"), dt.strftime("%H:%M:%S")
    except ValueError:
        return iso_str[:10], iso_str[11:19]


def generate_ecad_rows(
    as_run: AsRunRecorder,
    year: int,
    month: int,
    metadata_lookup: Optional[Callable[[str, str], Dict[str, Any]]] = None,
) -> List[Dict[str, Any]]:
    """
    Coleta todas as execuções musicais do mês (year, month) no ledger As-Run
    e enriquece com ISRC, compositores, intérprete e gravadora.
    """
    start_iso = f"{year:04d}-{month:02d}-01T00:00:00"
    if month == 12:
        end_iso = f"{year + 1:04d}-01-01T00:00:00"
    else:
        end_iso = f"{year:04d}-{month + 1:02d}-01T00:00:00"

    entries = as_run.list_entries(start_iso=start_iso, end_iso=end_iso, category="MUSIC")
    rows: List[Dict[str, Any]] = []

    for e in entries:
        # Exclui exatamente o primeiro segundo do mês seguinte
        if e["started_at"] >= end_iso:
            continue
        date_br, time_br = _format_date_time(e["started_at"])
        meta = metadata_lookup(e["track_id"], e["title"]) if metadata_lookup else {}
        rows.append(
            {
                "date": date_br,
                "start_time": time_br,
                "title": e["title"],
                "performer": meta.get("performer") or e["artist"] or "",
                "composers": meta.get("composers") or "",
                "isrc": meta.get("isrc") or "",
                "record_label": meta.get("record_label") or "",
                "played_sec": int(e["played_sec"]),
                "execution_type": "FONOGRAMA",
            }
        )
    return rows


def export_ecad_csv(
    as_run: AsRunRecorder,
    year: int,
    month: int,
    metadata_lookup: Optional[Callable[[str, str], Dict[str, Any]]] = None,
    columns: Optional[List[Tuple[str, str]]] = None,
    delimiter: str = ";",
) -> str:
    """Exporta o relatório mensal ECAD em CSV (UTF-8 com delimitador ';')."""
    cols = columns or DEFAULT_ECAD_COLUMNS
    rows = generate_ecad_rows(as_run, year, month, metadata_lookup=metadata_lookup)
    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=delimiter, lineterminator="\n")
    writer.writerow([header for header, _ in cols])
    for r in rows:
        writer.writerow([r.get(key, "") for _, key in cols])
    return buf.getvalue()
