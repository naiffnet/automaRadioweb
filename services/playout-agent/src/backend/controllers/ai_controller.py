"""
═══════════════════════════════════════════════════════════════════════════════
                    AI CONTROLLER - Controlador de Inteligência Artificial
═══════════════════════════════════════════════════════════════════════════════

Centraliza toda a lógica de TTS, vozes, anúncios e fatos históricos.
Extraído do monolítico backend.py na Fase 6 da refatoração modular.
"""

from typing import TYPE_CHECKING, Any, Dict, List, Optional

from PyQt6.QtCore import QObject, pyqtSignal, pyqtSlot

if TYPE_CHECKING:
    from src.backend.context import AppContext
    from src.backend.services.ai_service import AIService
    from src.backend.services.player_service import PlayerService
    from src.backend.services.settings_service import SettingsService
    from src.modules.ai_voice.services.voice_service import VoiceEngine


class AIController(QObject):
    """Controlador de IA para TTS, vozes, anúncios e fatos históricos."""

    # Signals
    synthesisComplete = pyqtSignal(str, str)  # path, category
    aiSpeechPitchChanged = pyqtSignal(float)

    def __init__(
        self,
        voice_engine: "VoiceEngine",
        player: "PlayerService",
        ai_service: "AIService",
        settings: "SettingsService",
        context: Optional["AppContext"] = None,
        parent: Optional[QObject] = None
    ):
        super().__init__(parent)
        self.voice_engine = voice_engine
        self.player = player
        self.ai_service = ai_service
        self.settings = settings
        self._context = context

    # ═══════════════════════════════════════════════════════════════════════════
    # VOZES
    # ═══════════════════════════════════════════════════════════════════════════

    @pyqtSlot(result=list)
    def get_voices(self) -> List[Dict[str, Any]]:
        """Retorna lista de vozes disponíveis."""
        return self.voice_engine.getVoices()

    @property
    def speech_pitch(self) -> float:
        return self.voice_engine.speechPitch

    @speech_pitch.setter
    def speech_pitch(self, value: float):
        if self.voice_engine.speechPitch != value:
            self.voice_engine.speechPitch = value
            self.settings.save({"aiSpeechPitch": value})
            self.aiSpeechPitchChanged.emit(value)

    # ═══════════════════════════════════════════════════════════════════════════
    # TESTE DE VOZ
    # ═══════════════════════════════════════════════════════════════════════════

    @pyqtSlot(str, float, float)
    def test_voice(self, voice_id: str, speed: float, pitch: float):
        """Testa uma voz com velocidade e tom específicos (Auxiliar)."""
        test_text = "Olá! Este é um teste da voz com ajuste fino de tom e velocidade na sua rádio."
        print(f"[AIController] Teste: Voz={voice_id}, Velocidade={speed}, Tom={pitch}")

        audio_path = self.voice_engine.synthesizeSync(
            test_text, voice_id, "preview_test",
            bypass_cache=True, speed_override=speed, pitch_override=pitch
        )

        if audio_path:
            print(f"[AIController] Áudio gerado: {audio_path}")
            self.player.play_prelisten(audio_path)
        else:
            print(f"[AIController] ERRO: Falha ao gerar áudio para a voz {voice_id}")

    # ═══════════════════════════════════════════════════════════════════════════
    # ANÚNCIOS
    # ═══════════════════════════════════════════════════════════════════════════

    @pyqtSlot(str, str, result=str)
    def preview_announcement(self, artist: str, title: str) -> str:
        """Gera preview de anúncio de música."""
        return self.ai_service.song_announcer.generate(artist, title)

    # ═══════════════════════════════════════════════════════════════════════════
    # FATO HISTÓRICO
    # ═══════════════════════════════════════════════════════════════════════════

    @pyqtSlot()
    def play_history_fact(self):
        """Gera e toca um fato histórico aleatório para teste."""
        print("[AIController] Iniciando teste de Fato Histórico...")
        try:
            text = self.ai_service.history.getGenericFact()
            voice_id = self.settings.get("historyVoice", "locutor1")
            speed = self.settings.get("historySpeed", 1.0)

            audio_path = self.voice_engine.synthesizeSync(
                text, voice_id, "history_test",
                bypass_cache=True, speed_override=speed
            )

            if audio_path:
                print(f"[AIController] Fato Histórico gerado: {audio_path}")
                self.player.play_prelisten(audio_path)
            else:
                print("[AIController] ERRO: Falha ao gerar áudio do Fato Histórico")
        except Exception as e:
            print(f"[AIController] Erro no playHistoryFact: {e}")

    # ═══════════════════════════════════════════════════════════════════════════
    # SÍNTESE TTS
    # ═══════════════════════════════════════════════════════════════════════════

    @pyqtSlot(str)
    def generate_tts(self, text: str):
        """Gera TTS com a voz padrão."""
        self.voice_engine.synthesize(text)
