"""
═══════════════════════════════════════════════════════════════════════════════
            COMMERCIAL BREAK — Bloco Comercial Contêiner (P4-2 / E1, E2)
═══════════════════════════════════════════════════════════════════════════════

Executa blocos comerciais completos na ordem exata do log:
    vinheta de abertura → spot 1 → spot 2 → ... → spot N → vinheta de encerramento
Cada spot veiculado gera sua própria linha imutável no ledger As-Run com
`advertiser_id` e `category="AD_SPOT"`.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

from src.agent.as_run import AsRunEntry, AsRunRecorder


@dataclass
class CommercialSpot:
    id: str
    name: str
    path: str
    duration_sec: int
    advertiser_id: Optional[str] = None
    advertiser_name: str = "Anunciante"

    @classmethod
    def from_api(cls, data: Dict[str, Any]) -> "CommercialSpot":
        return cls(
            id=str(data.get("id") or ""),
            name=str(data.get("name") or "Spot"),
            path=str(data.get("audioUrl") or data.get("path") or ""),
            duration_sec=int(data.get("durationSec") or data.get("duration_sec") or 30),
            advertiser_id=data.get("advertiserId"),
            advertiser_name=str(
                (data.get("advertiser") or {}).get("name")
                or data.get("advertiserName")
                or "Anunciante"
            ),
        )


@dataclass
class CommercialBreak:
    id: str
    name: str = "Intervalo Comercial"
    opening_jingle: Optional[str] = None
    closing_jingle: Optional[str] = None
    spots: List[CommercialSpot] = field(default_factory=list)


class CommercialBreakPlayer:
    """Reproduz todos os arquivos de um bloco comercial e registra cada spot no As-Run."""

    def __init__(
        self,
        play_file_fn: Callable[[str], bool],
        as_run: Optional[AsRunRecorder] = None,
    ) -> None:
        self._play_file = play_file_fn
        self._as_run = as_run

    def execute_break(self, ad_break: CommercialBreak) -> List[AsRunEntry]:
        entries: List[AsRunEntry] = []

        if ad_break.opening_jingle:
            ok = self._play_file(ad_break.opening_jingle)
            if ok and self._as_run:
                self._as_run.record_immediate(
                    title=f"Abertura: {ad_break.name}",
                    artist="Comercial",
                    category="JINGLE",
                    source="COMMERCIAL_BREAK",
                    duration_sec=5,
                    played_sec=5,
                    extra_metadata={"break_id": ad_break.id, "role": "opening"},
                )

        for idx, spot in enumerate(ad_break.spots):
            ok = self._play_file(spot.path)
            if ok and self._as_run:
                entry = self._as_run.record_immediate(
                    title=spot.name,
                    artist=spot.advertiser_name,
                    category="AD_SPOT",
                    source="COMMERCIAL_BREAK",
                    duration_sec=spot.duration_sec,
                    played_sec=spot.duration_sec,
                    track_id=spot.id or os.path.basename(spot.path),
                    advertiser_id=spot.advertiser_id,
                    extra_metadata={"break_id": ad_break.id, "spot_index": idx},
                )
                entries.append(entry)

        if ad_break.closing_jingle:
            ok = self._play_file(ad_break.closing_jingle)
            if ok and self._as_run:
                self._as_run.record_immediate(
                    title=f"Encerramento: {ad_break.name}",
                    artist="Comercial",
                    category="JINGLE",
                    source="COMMERCIAL_BREAK",
                    duration_sec=5,
                    played_sec=5,
                    extra_metadata={"break_id": ad_break.id, "role": "closing"},
                )

        return entries
