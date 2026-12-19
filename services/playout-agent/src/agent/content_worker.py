"""
Automated Broadcast Content & Spoken Block Worker.
Fetches news from verified Brazilian sources, compiles broadcast-style spoken blocks,
synthesizes them via UnifiedTTSManager, and packages ready-to-air audio assets with markers.
"""

import os
import re
import uuid
import datetime
from typing import List, Dict, Any, Optional
import xml.etree.ElementTree as ET

from src.utils.audio_utils import safe_log
from src.agent.tts_manager import UnifiedTTSManager, TTSResult
from src.agent.markers import AudioCuePoints


class ContentWorker:
    """
    Automated Content Ingestion and Spoken Audio Production Worker.
    """

    RSS_FEEDS = {
        "G1_BRASIL": "https://g1.globo.com/rss/g1/brasil/",
        "G1_TECNOLOGIA": "https://g1.globo.com/rss/g1/tecnologia/",
        "AGENCIA_BRASIL": "https://agenciabrasil.ebc.com.br/rss/ultimasnoticias/feed.xml",
    }

    def __init__(self, tts_manager: Optional[UnifiedTTSManager] = None):
        self.tts = tts_manager or UnifiedTTSManager()

    def sanitize_text(self, text: str) -> str:
        """Removes HTML tags, multiple spaces, URLs, and noisy symbols."""
        if not text:
            return ""
        # Strip HTML tags
        clean = re.sub(r"<[^>]+>", "", text)
        # Strip URLs
        clean = re.sub(r"https?://\S+|www\.\S+", "", clean)
        # Normalize whitespace
        clean = re.sub(r"\s+", " ", clean).strip()
        return clean

    def fetch_rss_news(self, feed_url: str, max_items: int = 3) -> List[Dict[str, str]]:
        """Fetches and parses news headlines from an RSS feed with timeout resilience."""
        import requests

        items = []
        try:
            resp = requests.get(
                feed_url,
                timeout=5.0,
                headers={"User-Agent": "RadioHub-PlayoutAgent/2.0"},
            )
            if resp.status_code == 200:
                root = ET.fromstring(resp.content)
                for item in root.findall(".//item")[:max_items]:
                    title_elem = item.find("title")
                    desc_elem = item.find("description")

                    title = self.sanitize_text(title_elem.text if title_elem is not None else "")
                    desc = self.sanitize_text(desc_elem.text if desc_elem is not None else "")

                    if title:
                        items.append({"title": title, "summary": desc})
        except Exception as e:
            safe_log(f"[ContentWorker] Error fetching RSS from {feed_url}: {e}")

        # No invented headlines: a station must never air fabricated news.
        # Callers skip the news block when this list is empty.
        return items

    def build_news_script(self, items: List[Dict[str, str]], station_name: str = "RadioHub") -> str:
        """Assembles radio news script."""
        script_parts = [
            f"Atenção ouvintes: giro de notícias {station_name}!"
        ]

        for i, item in enumerate(items, 1):
            title = item.get("title", "")
            summary = item.get("summary", "")
            # Shorten summary for radio cadence
            short_summary = summary.split(".")[0] if "." in summary else summary
            if short_summary and short_summary != title:
                script_parts.append(f"Destaque {i}: {title}. {short_summary}.")
            else:
                script_parts.append(f"Destaque {i}: {title}.")

        script_parts.append(f"Mais informações a qualquer momento em nossa sintonia. {station_name}, a rádio que você ouve e confia!")
        return " ".join(script_parts)

    def build_weather_script(
        self,
        city: str = "São Paulo",
        temp_c: int = 24,
        condition: str = "ensolarado com poucas nuvens",
        station_name: str = "RadioHub",
    ) -> str:
        """Assembles weather forecast script."""
        return (
            f"Previsão do tempo {station_name}! "
            f"Agora em {city}, tempo {condition}, com temperatura em torno de {temp_c} graus. "
            f"Tenha um excelente dia e continue na melhor sintonia musical!"
        )

    def build_time_script(self, hours: Optional[int] = None, minutes: Optional[int] = None, station_name: str = "RadioHub") -> str:
        """Assembles time check script."""
        now = datetime.datetime.now()
        h = hours if hours is not None else now.hour
        m = minutes if minutes is not None else now.minute

        min_str = f"{m} minutos" if m > 0 else "em ponto"
        hour_str = f"{h} horas" if h != 1 else "1 hora"

        return f"No relógio {station_name}: {hour_str} e {min_str}. Fique na sintonia!"

    def produce_news_block(
        self,
        station_name: str = "RadioHub",
        max_items: int = 2,
        voice_id: Optional[str] = None,
        allow_fallback_audio: bool = False,
    ) -> Optional[Dict[str, Any]]:
        """
        Full pipeline: Fetch -> Script -> Synthesize -> Cue Points.
        Returns asset dictionary ready for playout, or None when no real
        headline could be fetched from any feed (the block is skipped).
        """
        news_items: List[Dict[str, str]] = []
        for feed in ("G1_BRASIL", "AGENCIA_BRASIL"):
            news_items = self.fetch_rss_news(self.RSS_FEEDS[feed], max_items=max_items)
            if news_items:
                break
        if not news_items:
            safe_log("[ContentWorker] No news available from any feed — news block skipped.")
            return None
        script = self.build_news_script(news_items, station_name=station_name)

        out_path = os.path.join("data", "cache", "news", f"news_block_{uuid.uuid4().hex[:8]}.mp3")

        tts_res: TTSResult = self.tts.synthesize_sync(
            text=script,
            preferred_provider="EDGE_TTS",
            voice_id=voice_id,
            output_path=out_path,
        )

        if tts_res.is_fallback and not allow_fallback_audio:
            # Every real TTS provider failed: never air a chime labelled as news/weather.
            safe_log("[ContentWorker] TTS unavailable (fallback chime) — block skipped.")
            return None

        duration_ms = int(tts_res.duration_sec * 1000)
        cue_points = AudioCuePoints(
            cue_in_ms=100,
            cue_out_ms=max(100, duration_ms - 200),
            intro_ms=1500,  # Host begins speaking after initial chime
            outro_ms=2000,  # Fade out tail
            duration_ms=duration_ms,
        )

        return {
            "trackId": f"news_{uuid.uuid4().hex[:12]}",
            "title": "Giro de Notícias da Hora",
            "artist": station_name,
            "category": "NEWS",
            "fileUrl": tts_res.audio_path,
            "durationMs": duration_ms,
            "markers": cue_points.to_dict(),
            "script": script,
            "providerUsed": tts_res.provider_used,
            "isFallback": tts_res.is_fallback,
        }

    def produce_weather_block(
        self,
        city: str = "São Paulo",
        temp_c: int = 25,
        condition: str = "céu aberto e ensolarado",
        station_name: str = "RadioHub",
        voice_id: Optional[str] = None,
        allow_fallback_audio: bool = False,
    ) -> Optional[Dict[str, Any]]:
        """Produces ready-to-air weather forecast audio asset."""
        script = self.build_weather_script(city, temp_c, condition, station_name)

        out_path = os.path.join("data", "cache", "weather", f"weather_block_{uuid.uuid4().hex[:8]}.mp3")

        tts_res: TTSResult = self.tts.synthesize_sync(
            text=script,
            preferred_provider="EDGE_TTS",
            voice_id=voice_id,
            output_path=out_path,
        )

        if tts_res.is_fallback and not allow_fallback_audio:
            # Every real TTS provider failed: never air a chime labelled as news/weather.
            safe_log("[ContentWorker] TTS unavailable (fallback chime) — block skipped.")
            return None

        duration_ms = int(tts_res.duration_sec * 1000)
        cue_points = AudioCuePoints(
            cue_in_ms=100,
            cue_out_ms=max(100, duration_ms - 200),
            intro_ms=1000,
            outro_ms=1500,
            duration_ms=duration_ms,
        )

        return {
            "trackId": f"weather_{uuid.uuid4().hex[:12]}",
            "title": f"Previsão do Tempo - {city}",
            "artist": station_name,
            "category": "WEATHER",
            "fileUrl": tts_res.audio_path,
            "durationMs": duration_ms,
            "markers": cue_points.to_dict(),
            "script": script,
            "providerUsed": tts_res.provider_used,
            "isFallback": tts_res.is_fallback,
        }
