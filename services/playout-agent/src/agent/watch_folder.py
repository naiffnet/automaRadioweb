"""
═══════════════════════════════════════════════════════════════════════════════
            WATCH FOLDER — Ingestão Automática e Limpeza (P5-8 / H2)
═══════════════════════════════════════════════════════════════════════════════

Monitora uma pasta de ingestão (watch folder), detecta novos arquivos de áudio,
executa análise automática (LUFS + cues via `analyze_file`) e grava no
`MediaIndexService`. Também oferece limpeza de entradas órfãs (arquivos
removidos do disco).
"""

from __future__ import annotations

import os
import sqlite3
from typing import Callable, Dict, List, Optional, Set

AUDIO_EXTENSIONS = (".mp3", ".wav", ".ogg", ".flac", ".m4a", ".aac")


class WatchFolderIngestor:
    """Ingere novos arquivos de áudio de uma pasta com análise LUFS/cues automática."""

    def __init__(
        self,
        folder: str,
        indexer: object,
        analyzer: Optional[Callable[[str], Optional[Dict]]] = None,
    ) -> None:
        self.folder = folder
        self.indexer = indexer
        self._analyzer = analyzer
        self._known_files: Set[str] = set()

    def scan_once(self) -> List[str]:
        """Varre a pasta, ingere e analisa arquivos ainda não processados."""
        if not self.folder or not os.path.isdir(self.folder):
            return []

        from src.audio.analysis import analyze_file

        analyze_fn = self._analyzer or analyze_file
        ingested: List[str] = []

        for root, _, files in os.walk(self.folder):
            for fname in sorted(files):
                if not fname.lower().endswith(AUDIO_EXTENSIONS):
                    continue
                full = os.path.normpath(os.path.join(root, fname))
                if full in self._known_files:
                    continue
                self._known_files.add(full)

                # Garante registro na tabela media
                if hasattr(self.indexer, "update_track_metadata"):
                    self.indexer.update_track_metadata(
                        full,
                        {"title": os.path.splitext(fname)[0], "category": "MUSIC"},
                    )

                # Analisa LUFS e cues
                analysis = analyze_fn(full)
                if analysis and hasattr(self.indexer, "save_analysis"):
                    self.indexer.save_analysis(full, analysis)
                elif analysis and hasattr(self.indexer, "db_path"):
                    with sqlite3.connect(self.indexer.db_path) as conn:
                        conn.execute(
                            """
                            UPDATE media SET
                                lufs = ?, true_peak = ?, cue_in_ms = ?,
                                intro_ms = ?, segue_ms = ?, analysis_version = 1
                            WHERE path = ?
                            """,
                            (
                                analysis.get("lufs"),
                                analysis.get("true_peak_dbtp"),
                                analysis.get("cue_in_ms", 0),
                                analysis.get("intro_ms", 0),
                                analysis.get("segue_ms", 0),
                                full,
                            ),
                        )
                        conn.commit()
                ingested.append(full)

        return ingested


def prune_missing_files(db_path: str) -> int:
    """Remove do índice SQLite entradas cujos arquivos não existem mais no disco."""
    if not os.path.exists(db_path):
        return 0
    removed = 0
    with sqlite3.connect(db_path) as conn:
        rows = conn.execute("SELECT path FROM media").fetchall()
        missing = [r[0] for r in rows if r[0] and not os.path.exists(r[0])]
        for p in missing:
            conn.execute("DELETE FROM media WHERE path = ?", (p,))
            removed += 1
        conn.commit()
    return removed
