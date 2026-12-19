"""
Unit Tests for AI & Media Worker Subsystem:
- UnifiedTTSManager (provider cascading, Edge TTS, Mock fallback)
- ContentWorker (news scraping, sanitization, weather block production)
"""

import pytest
import os
from unittest.mock import MagicMock, patch

from src.agent.tts_manager import UnifiedTTSManager, MockTTSProvider, TTSResult
from src.agent.content_worker import ContentWorker


class TestUnifiedTTSManager:
    def test_mock_tts_provider_generates_valid_audio(self, tmp_path):
        mock_provider = MockTTSProvider()
        assert mock_provider.is_available()

        out_file = str(tmp_path / "test_chime.wav")
        res = mock_provider.synthesize_sync = None  # test async directly
        import asyncio

        res = asyncio.run(
            mock_provider.synthesize("Texto de teste", output_path=out_file)
        )
        assert res.provider_used == "MOCK_CHIME"
        assert res.is_fallback is True
        assert res.duration_sec > 0.4
        assert os.path.exists(out_file)

    def test_unified_tts_manager_cascades_on_failure(self, tmp_path):
        manager = UnifiedTTSManager()
        # Mock failing primary provider
        failing_provider = MagicMock()
        failing_provider.is_available.return_value = True

        async def fail_synth(*args, **kwargs):
            raise ConnectionError("Simulated API Down")

        failing_provider.synthesize = fail_synth
        manager.providers["FAILING"] = failing_provider

        out_file = str(tmp_path / "fallback.wav")
        import asyncio

        res = asyncio.run(
            manager.synthesize(
                "Teste de resiliência",
                preferred_provider="FAILING",
                output_path=out_file,
            )
        )
        # Should gracefully cascade to MOCK or EDGE_TTS without throwing
        assert res is not None
        assert res.duration_sec > 0
        assert os.path.exists(res.audio_path)

    def test_empty_text_raises_value_error(self):
        manager = UnifiedTTSManager()
        import asyncio

        with pytest.raises(ValueError, match="Cannot synthesize empty text"):
            asyncio.run(manager.synthesize("   "))


class TestContentWorker:
    def test_text_sanitization(self):
        worker = ContentWorker()
        raw = "  <p>Notícia urgente: <b>Confira aqui</b> https://site.com/link</p> \n\n"
        cleaned = worker.sanitize_text(raw)
        assert cleaned == "Notícia urgente: Confira aqui"
        assert "<p>" not in cleaned
        assert "http" not in cleaned

    def test_build_news_script(self):
        worker = ContentWorker()
        items = [
            {"title": "Vacinação avança na capital", "summary": "Mais de 10 mil doses foram aplicadas."},
            {"title": "Trânsito normal na Marginal", "summary": "Sem pontos de lentidão registrados."},
        ]
        script = worker.build_news_script(items, station_name="Radio Mega")
        assert "Radio Mega" in script
        assert "Vacinação avança na capital" in script
        assert "Trânsito normal na Marginal" in script

    def test_build_weather_script(self):
        worker = ContentWorker()
        script = worker.build_weather_script(city="Curitiba", temp_c=18, condition="nublado com garoa")
        assert "Curitiba" in script
        assert "18 graus" in script
        assert "nublado com garoa" in script

    def test_build_time_script(self):
        worker = ContentWorker()
        script = worker.build_time_script(hours=14, minutes=30, station_name="RadioHub")
        assert "14 horas" in script
        assert "30 minutos" in script

    def test_produce_weather_block_with_mock_tts(self, tmp_path):
        # Inject mock TTS into worker for fast test
        manager = UnifiedTTSManager()
        manager.providers["EDGE_TTS"].synthesize = manager.providers["MOCK"].synthesize
        worker = ContentWorker(tts_manager=manager)

        block = worker.produce_weather_block(city="Rio de Janeiro", temp_c=31, allow_fallback_audio=True)
        assert block["category"] == "WEATHER"
        assert "Rio de Janeiro" in block["title"]
        assert block["durationMs"] > 0
        assert "markers" in block
        assert block["markers"]["cueInMs"] >= 0
        assert os.path.exists(block["fileUrl"])
