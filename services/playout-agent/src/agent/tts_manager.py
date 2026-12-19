"""
Unified Broadcast TTS (Text-to-Speech) Manager.
Provides an enterprise strategy pattern with resilient cascading fallback:
1. ElevenLabs (if API key present)
2. Microsoft Edge Neural TTS (high quality Portuguese voices, free)
3. Kokoro / Piper (local offline neural models)
4. Mock/Chime generator (guarantees the radio never crashes on TTS failure)
"""

import os
import sys
import asyncio
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional, Dict, Any, List
from src.utils.audio_utils import safe_log


@dataclass
class TTSResult:
    audio_path: str
    duration_sec: float
    provider_used: str
    voice_used: str
    is_fallback: bool
    text: str


class BaseTTSProvider(ABC):
    @abstractmethod
    def is_available(self) -> bool:
        pass

    @abstractmethod
    async def synthesize(self, text: str, voice_id: Optional[str] = None, output_path: Optional[str] = None) -> TTSResult:
        pass


class EdgeTTSProvider(BaseTTSProvider):
    """
    Microsoft Edge Neural TTS Provider.
    Crisp broadcast-quality neural voices in Brazilian Portuguese without API keys.
    """

    DEFAULT_VOICE = "pt-BR-FranciscaNeural"
    AVAILABLE_VOICES = [
        "pt-BR-FranciscaNeural",  # Female, upbeat radio host
        "pt-BR-AntonioNeural",    # Male, warm broadcast anchor
        "pt-BR-ThalitaNeural",    # Female, modern presenter
    ]

    def is_available(self) -> bool:
        try:
            import edge_tts
            return True
        except ImportError:
            return False

    async def synthesize(self, text: str, voice_id: Optional[str] = None, output_path: Optional[str] = None) -> TTSResult:
        import edge_tts
        from pydub import AudioSegment

        voice = voice_id if voice_id in self.AVAILABLE_VOICES else self.DEFAULT_VOICE
        out_file = output_path or os.path.join("data", "cache", "tts", f"edge_{uuid.uuid4().hex[:12]}.mp3")
        os.makedirs(os.path.dirname(os.path.abspath(out_file)), exist_ok=True)

        safe_log(f"[EdgeTTSProvider] Synthesizing {len(text)} chars with voice '{voice}'...")
        communicate = edge_tts.Communicate(text, voice)
        await communicate.save(out_file)

        duration_sec = 0.0
        try:
            audio = AudioSegment.from_file(out_file)
            duration_sec = len(audio) / 1000.0
        except Exception:
            duration_sec = max(2.0, len(text) * 0.065)

        safe_log(f"[EdgeTTSProvider] Successfully synthesized {duration_sec:.1f}s audio to {out_file}")
        return TTSResult(
            audio_path=out_file,
            duration_sec=duration_sec,
            provider_used="EDGE_TTS",
            voice_used=voice,
            is_fallback=False,
            text=text,
        )


class ElevenLabsProvider(BaseTTSProvider):
    """ElevenLabs Cloud TTS Provider."""

    def is_available(self) -> bool:
        return bool(os.getenv("ELEVENLABS_API_KEY"))

    async def synthesize(self, text: str, voice_id: Optional[str] = None, output_path: Optional[str] = None) -> TTSResult:
        import aiohttp
        from pydub import AudioSegment

        api_key = os.getenv("ELEVENLABS_API_KEY")
        if not api_key:
            raise ValueError("ELEVENLABS_API_KEY not configured")

        # Edge-style ids (e.g. 'pt-BR-AntonioNeural') are not ElevenLabs voices.
        if voice_id and not voice_id.endswith("Neural") and "-" not in voice_id:
            voice = voice_id
        else:
            voice = os.getenv("ELEVENLABS_VOICE_ID", "21m00Tcm4TlvDq8ikWAM")
        out_file = output_path or os.path.join("data", "cache", "tts", f"eleven_{uuid.uuid4().hex[:12]}.mp3")
        os.makedirs(os.path.dirname(os.path.abspath(out_file)), exist_ok=True)

        url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice}"
        headers = {"xi-api-key": api_key, "Content-Type": "application/json"}
        payload = {"text": text, "model_id": "eleven_multilingual_v2"}

        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=payload, headers=headers) as resp:
                if resp.status != 200:
                    err_text = await resp.text()
                    raise RuntimeError(f"ElevenLabs error ({resp.status}): {err_text}")
                data = await resp.read()
                with open(out_file, "wb") as f:
                    f.write(data)

        duration_sec = 0.0
        try:
            audio = AudioSegment.from_file(out_file)
            duration_sec = len(audio) / 1000.0
        except Exception:
            duration_sec = max(2.0, len(text) * 0.065)

        return TTSResult(
            audio_path=out_file,
            duration_sec=duration_sec,
            provider_used="ELEVENLABS",
            voice_used=voice,
            is_fallback=False,
            text=text,
        )


class MockTTSProvider(BaseTTSProvider):
    """
    Deterministic Offline Fallback Generator.
    Creates a clean audio tone/jingle file so the broadcast pipeline never stalls.
    """

    def is_available(self) -> bool:
        return True

    async def synthesize(self, text: str, voice_id: Optional[str] = None, output_path: Optional[str] = None) -> TTSResult:
        from pydub import AudioSegment
        from pydub.generators import Sine

        out_file = output_path or os.path.join("data", "cache", "tts", f"mock_{uuid.uuid4().hex[:12]}.wav")
        # The chime is WAV: keep the extension truthful even if the caller asked for .mp3.
        out_file = os.path.splitext(out_file)[0] + ".wav"
        os.makedirs(os.path.dirname(os.path.abspath(out_file)), exist_ok=True)

        # Generate a gentle double broadcast chime (440Hz -> 880Hz)
        tone1 = Sine(440).to_audio_segment(duration=250).apply_gain(-12.0).fade_in(20).fade_out(50)
        tone2 = Sine(880).to_audio_segment(duration=350).apply_gain(-10.0).fade_in(20).fade_out(100)
        silence = AudioSegment.silent(duration=100)
        chime = tone1 + silence + tone2

        chime.export(out_file, format="wav")
        duration_sec = len(chime) / 1000.0

        safe_log(f"[MockTTSProvider] Generated mock chime audio ({duration_sec}s) at {out_file}")
        return TTSResult(
            audio_path=out_file,
            duration_sec=duration_sec,
            provider_used="MOCK_CHIME",
            voice_used="chime",
            is_fallback=True,
            text=text,
        )


class UnifiedTTSManager:
    """
    Main TTS Coordinator.
    Tries requested providers in order with automatic fallback.
    """

    def __init__(self):
        self.providers: Dict[str, BaseTTSProvider] = {
            "ELEVENLABS": ElevenLabsProvider(),
            "EDGE_TTS": EdgeTTSProvider(),
            "MOCK": MockTTSProvider(),
        }

    def get_available_providers(self) -> List[str]:
        return [name for name, p in self.providers.items() if p.is_available()]

    async def synthesize(
        self,
        text: str,
        preferred_provider: Optional[str] = None,
        voice_id: Optional[str] = None,
        output_path: Optional[str] = None,
    ) -> TTSResult:
        """
        Synthesizes text, cascading through providers until one succeeds.
        Order: preferred -> ELEVENLABS -> EDGE_TTS -> MOCK
        """
        clean_text = text.strip()
        if not clean_text:
            raise ValueError("Cannot synthesize empty text")

        chain = []
        if preferred_provider and preferred_provider.upper() in self.providers:
            chain.append(preferred_provider.upper())

        for p in ["ELEVENLABS", "EDGE_TTS", "MOCK"]:
            if p not in chain:
                chain.append(p)

        last_error = None
        for prov_name in chain:
            provider = self.providers.get(prov_name)
            if not provider or not provider.is_available():
                continue

            try:
                safe_log(f"[UnifiedTTSManager] Trying provider: {prov_name}")
                result = await provider.synthesize(clean_text, voice_id=voice_id, output_path=output_path)
                return result
            except Exception as e:
                safe_log(f"[UnifiedTTSManager] Provider {prov_name} failed: {e}. Falling back to next...")
                last_error = e

        # If everything failed, call mock directly
        mock_prov = self.providers["MOCK"]
        return await mock_prov.synthesize(clean_text, voice_id=voice_id, output_path=output_path)

    def synthesize_sync(
        self,
        text: str,
        preferred_provider: Optional[str] = None,
        voice_id: Optional[str] = None,
        output_path: Optional[str] = None,
    ) -> TTSResult:
        """Synchronous wrapper for thread-based and non-async callers."""
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                import concurrent.futures
                with concurrent.futures.ThreadPoolExecutor() as pool:
                    return pool.submit(
                        asyncio.run,
                        self.synthesize(text, preferred_provider, voice_id, output_path)
                    ).result()
            return loop.run_until_complete(
                self.synthesize(text, preferred_provider, voice_id, output_path)
            )
        except RuntimeError:
            return asyncio.run(
                self.synthesize(text, preferred_provider, voice_id, output_path)
            )
