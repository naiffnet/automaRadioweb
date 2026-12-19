"""
Testes unitários da Fase P4 — Receita e conformidade (RECEITA, LEGAL).
Cobre P4-1, P4-2, P4-4, P4-5 e P4-6.
"""

import datetime
import os
import pytest

from src.agent.as_run import AsRunRecorder
from src.agent.commercial_break import CommercialBreak, CommercialBreakPlayer, CommercialSpot
from src.agent.ecad_report import export_ecad_csv, generate_ecad_rows
from src.audio.logger_24h import AudioLogger24h
from src.backend.services.media_index_service import MediaIndexService


class TestP41AsRunAllTypesAndOfflineSync:
    def test_records_every_item_type_and_syncs_after_api_returns(self, tmp_path):
        db = str(tmp_path / "as_run.db")
        rec = AsRunRecorder(station_id="rad-1", db_path=db)

        types = [
            ("MUSIC", "Música 1", "Artista 1"),
            ("JINGLE", "Vinheta 1", "Rádio"),
            ("SWEEPER", "Carimbo 1", "Rádio"),
            ("CARTRIDGE", "Cartucho F1", "Estúdio"),
            ("AD_SPOT", "Spot Padaria", "Padaria Central"),
            ("VOICE_TRACK", "Locução VT", "Locutor"),
            ("EVENT", "Evento Hora", "Agendador"),
            ("EXTERNAL_INPUT", "A Voz do Brasil", "EBC"),
        ]
        for cat, title, artist in types:
            rec.record_immediate(
                title=title,
                artist=artist,
                category=cat,
                duration_sec=30,
                played_sec=30,
                source="TEST",
            )

        all_entries = rec.list_entries()
        assert len(all_entries) == len(types)
        assert len(rec.list_unsynced()) == len(types)

        # Simula API fora do ar: nenhum item é marcado como sincronizado
        def failing_sender(url, payload, headers):
            raise ConnectionError("API offline")

        assert rec.sync_pending_to_api("http://api.local", "tok-123", sender=failing_sender) == 0
        assert len(rec.list_unsynced()) == len(types)

        # Simula API voltando: todos os 8 itens são enviados com x-agent-token
        received = []
        def ok_sender(url, payload, headers):
            assert headers["x-agent-token"] == "tok-123"
            assert url.endswith("/api/v1/as-run")
            received.append(payload)
            return True

        synced = rec.sync_pending_to_api("http://api.local", "tok-123", sender=ok_sender)
        assert synced == len(types)
        assert len(received) == len(types)
        assert len(rec.list_unsynced()) == 0


class TestP42CommercialBreak:
    def test_break_with_4_spots_plays_all_and_logs_4_ad_spots(self, tmp_path):
        rec = AsRunRecorder(station_id="rad-1", db_path=str(tmp_path / "as_run.db"))
        played_files = []

        def fake_play(path: str) -> bool:
            played_files.append(path)
            return True

        ad_break = CommercialBreak(
            id="brk-01",
            name="Intervalo 10h",
            opening_jingle="/jingles/open.mp3",
            closing_jingle="/jingles/close.mp3",
            spots=[
                CommercialSpot.from_api({"id": f"sp-{i}", "name": f"Spot {i}", "audioUrl": f"/ads/sp{i}.mp3", "durationSec": 30, "advertiserId": f"adv-{i}"})
                for i in range(1, 5)
            ],
        )

        player = CommercialBreakPlayer(fake_play, as_run=rec)
        entries = player.execute_break(ad_break)

        assert len(entries) == 4
        assert played_files == [
            "/jingles/open.mp3",
            "/ads/sp1.mp3",
            "/ads/sp2.mp3",
            "/ads/sp3.mp3",
            "/ads/sp4.mp3",
            "/jingles/close.mp3",
        ]
        ad_rows = rec.list_entries(category="AD_SPOT")
        assert len(ad_rows) == 4
        assert [r["advertiser_id"] for r in ad_rows] == ["adv-1", "adv-2", "adv-3", "adv-4"]


class TestP44MetadataAndP45Ecad:
    def test_metadata_columns_and_ecad_monthly_export(self, tmp_path):
        idx = MediaIndexService(db_path=str(tmp_path / "media.db"))
        track_path = str(tmp_path / "musica.mp3")
        assert idx.update_track_metadata(
            track_path,
            {
                "title": "Garota de Ipanema",
                "artist": "Tom Jobim",
                "performer": "João Gilberto",
                "composers": "Tom Jobim, Vinícius de Moraes",
                "isrc": "BR-ABC-64-00001",
                "record_label": "Verve",
                "language": "pt-BR",
                "category": "MUSIC",
            },
        )
        meta = idx.get_track_metadata(track_path)
        assert meta["isrc"] == "BR-ABC-64-00001"
        assert meta["composers"] == "Tom Jobim, Vinícius de Moraes"
        assert meta["performer"] == "João Gilberto"
        assert meta["record_label"] == "Verve"
        assert meta["language"] == "pt-BR"

        rec = AsRunRecorder(station_id="rad-1", db_path=str(tmp_path / "as_run.db"))
        rec.record_immediate(
            title="Garota de Ipanema",
            artist="Tom Jobim",
            category="MUSIC",
            duration_sec=210,
            played_sec=205,
            track_id=track_path,
            started_at="2026-12-10T14:30:00+00:00",
            ended_at="2026-12-10T14:33:25+00:00",
        )
        # Spot comercial não deve entrar no relatório musical do ECAD
        rec.record_immediate(
            title="Spot Loja",
            artist="Loja",
            category="AD_SPOT",
            duration_sec=30,
            played_sec=30,
            started_at="2026-12-10T14:35:00+00:00",
        )

        rows = generate_ecad_rows(rec, 2026, 12, metadata_lookup=lambda tid, _: idx.get_track_metadata(tid))
        assert len(rows) == 1
        assert rows[0]["isrc"] == "BR-ABC-64-00001"
        assert rows[0]["performer"] == "João Gilberto"

        csv_out = export_ecad_csv(rec, 2026, 12, metadata_lookup=lambda tid, _: idx.get_track_metadata(tid))
        lines = csv_out.strip().splitlines()
        assert len(lines) == 2
        assert "ISRC" in lines[0]
        assert "BR-ABC-64-00001" in lines[1]


class TestP46Logger24h:
    def test_hourly_blocks_search_and_retention(self, tmp_path):
        logger = AudioLogger24h(root_dir=str(tmp_path / "aircheck"), retention_days=90)
        pcm = b"\x00\x01" * 1024

        p1 = logger.write_pcm(pcm, timestamp=datetime.datetime(2026, 12, 14, 10, 15, 0))
        p2 = logger.write_pcm(pcm, timestamp=datetime.datetime(2026, 12, 14, 11, 5, 0))
        logger.close()

        assert os.path.exists(p1) and os.path.exists(p2)
        assert p1 != p2
        assert "10-00.wav" in p1
        assert "11-00.wav" in p2

        # Busca por intervalo
        found = logger.find_segments(
            datetime.datetime(2026, 12, 14, 10, 30, 0),
            datetime.datetime(2026, 12, 14, 11, 15, 0),
        )
        assert len(found) == 2

        # Retenção: cria pasta antiga (>90 dias) e verifica limpeza
        old_day = tmp_path / "aircheck" / "2026-08-01"
        old_day.mkdir(parents=True)
        (old_day / "00-00.wav").write_bytes(b"old")

        removed = logger.cleanup_expired(reference_date=datetime.date(2026, 12, 14))
        assert "2026-08-01" in removed
        assert not old_day.exists()
        assert os.path.exists(p1)
