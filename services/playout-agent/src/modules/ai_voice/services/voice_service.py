"""
VOICE ENGINE - Motor de Síntese de Voz Modular (v5.0)
"""

import tempfile
from pathlib import Path
from typing import Dict, Optional

from PyQt6.QtCore import QObject, pyqtProperty, pyqtSignal, pyqtSlot

from src.audio.engineer import AudioEngineer

from ..utils.cache_manager import CacheManager
from .voice.downloader import VoiceDownloader
from .voice.mixins.kokoro_mixin import KokoroMixin
from .voice.mixins.piper_mixin import PiperMixin
from .voice.models import VoiceConfig
from .voice.worker import SynthesisWorker

# Caminhos dos engines
BASE_DIR = Path(__file__).parent.parent
PIPER_SCRIPT = BASE_DIR / "engines" / "piper" / "piper_subprocess.py"
PIPER_SERVER = BASE_DIR / "engines" / "piper" / "piper_server.py"
KOKORO_SCRIPT = BASE_DIR / "engines" / "kokoro" / "kokoro_subprocess.py"
KOKORO_SERVER = BASE_DIR / "engines" / "kokoro" / "kokoro_server.py"

class VoiceEngine(QObject, PiperMixin, KokoroMixin):
    """
    Motor de síntese de voz modular.
    Suporta Piper e Kokoro com servidores persistentes e cache.
    """

    # Sinais
    synthesisStarted = pyqtSignal()
    synthesisComplete = pyqtSignal(str, str) # Path, Category
    synthesisError = pyqtSignal(str)
    statusChanged = pyqtSignal(str)
    downloadProgress = pyqtSignal(int)
    # Entrega callbacks de threads Python para a thread principal Qt (QTimer.singleShot não dispara em threading.Thread)
    _mainThreadCall = pyqtSignal(object)

    # Exportando caminhos para os Mixins
    PIPER_SERVER = PIPER_SERVER
    KOKORO_SERVER = KOKORO_SERVER

    VOICES: Dict[str, VoiceConfig] = {
        "locutor1": VoiceConfig(id="locutor1", name="Eduardo", description="pt-BR • Grave", model_file="faber_medium", config_file="faber_medium", gender="male"),
        "locutor4": VoiceConfig(id="locutor4", name="Cadu", description="pt-BR • Maduro", model_file="cadu_medium", config_file="cadu_medium", gender="male"),
        "locutor5": VoiceConfig(id="locutor5", name="Jeff", description="pt-BR • Jovem", model_file="jeff_medium", config_file="jeff_medium", gender="male"),
        "helena_hf": VoiceConfig(id="helena_hf", name="Dora", description="pt-BR • High-Fidelity", model_file="kokoro_v1.0", config_file="kokoro_v1.0.bin", gender="female", engine="kokoro", sample_rate=24000),
        "vitoria_hf": VoiceConfig(id="vitoria_hf", name="Alex", description="pt-BR • High-Fidelity", model_file="kokoro_v1.0", config_file="kokoro_v1.0.bin", gender="male", engine="kokoro", sample_rate=24000),
    }

    def __init__(self, parent: Optional[QObject] = None):
        super().__init__(parent)
        self.cache = CacheManager()
        self.downloader = VoiceDownloader()
        self.audio_engineer = AudioEngineer()

        self._is_synthesizing = False
        self._pending_queue = []  # P5-7: fila FIFO para não descartar pedidos concorrentes
        self._current_worker: Optional[SynthesisWorker] = None
        self._speech_speed = 1.0
        self._speech_pitch = 1.0
        # Valores de treino do Piper (0.667/0.8): acima disso a prosódia fica instável
        self._noise_scale = 0.667
        self._noise_w = 0.8
        self._word_spacing = 1.0  # 1.15 deixava tudo 15% mais lento/arrastado
        self._use_server = True
        self._mainThreadCall.connect(self._exec_main_call)

        print("[VoiceEngine] Inicializado.")

    @pyqtSlot(object)
    def _exec_main_call(self, fn):
        if callable(fn):
            fn()

    @pyqtProperty(bool, notify=statusChanged)
    def isSynthesizing(self) -> bool: return self._is_synthesizing

    @pyqtProperty(float, notify=statusChanged)
    def speechSpeed(self) -> float: return self._speech_speed
    @speechSpeed.setter
    def speechSpeed(self, v): self._speech_speed = v

    @pyqtProperty(float, notify=statusChanged)
    def speechPitch(self) -> float: return self._speech_pitch
    @speechPitch.setter
    def speechPitch(self, v): self._speech_pitch = v

    @staticmethod
    def _create_temp_wav() -> str:
        """Cria arquivo temporário seguro (substitui tempfile.mktemp, P5-7)."""
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            return tmp.name

    @pyqtSlot(str, str, str, bool, float, float)
    def synthesize(self, text: str, voice_id: str = "locutor1", category: str = "custom",
                   bypass_cache: bool = False, speed_override: float = 0.0, pitch_override: float = 0.0) -> None:
        if not text.strip():
            return
        if self._is_synthesizing:
            # P5-7 (D21): enfileira em vez de descartar
            self._pending_queue.append((text, voice_id, category, bypass_cache, speed_override, pitch_override))
            return

        v_speed = speed_override if speed_override > 0 else self._speech_speed
        v_pitch = pitch_override if pitch_override > 0 else self._speech_pitch

        if not bypass_cache:
            cached = self.cache.get(f"{text}|s={v_speed}|p={v_pitch}|v2", voice_id, category)
            if cached:
                self.synthesisComplete.emit(cached, category)
                self._drain_queue()
                return

        voice = self.VOICES.get(voice_id, self.VOICES["locutor1"])
        try:
            model_path, _ = self.downloader.get_model_paths(voice.model_file)
        except Exception as e:
            self.synthesisError.emit(f"Erro no modelo: {e}")
            self._drain_queue()
            return

        output_path = self._create_temp_wav()
        self._is_synthesizing = True
        self.synthesisStarted.emit()

        final_length_scale = (v_pitch / max(0.1, v_speed)) * self._word_spacing

        # Tenta Servidores primeiro de forma assíncrona
        if self._use_server:
            import threading
            from PyQt6.QtCore import QTimer

            def _thread_target():
                try:
                    success = False
                    if voice.engine == "kokoro":
                        voices_path = str(self.downloader.voices_dir / "kokoro_v1.0.bin")
                        voice_name = "pf_dora" if voice_id == "helena_hf" else "pm_alex"
                        success = self._synthesize_via_kokoro_server(text, model_path, voices_path, voice_name, output_path, 1.0/final_length_scale)
                    else:
                        success = self._synthesize_via_server(text, model_path, output_path, final_length_scale, voice.speaker_id,
                                                               noise_scale=self._noise_scale, noise_w=self._noise_w)

                    if success:
                        self._mainThreadCall.emit(lambda: self._on_synthesis_complete(output_path, text, voice_id, category, v_speed, v_pitch))
                    else:
                        self._mainThreadCall.emit(lambda: self._start_fallback_worker(text, model_path, output_path, final_length_scale, voice, voice_id, category, v_speed, v_pitch))
                except Exception as e:
                    err_msg = str(e)
                    self._mainThreadCall.emit(lambda m=err_msg: self._on_synthesis_error(m))

            threading.Thread(target=_thread_target, daemon=True).start()
            return

        # Sem servidores: inicia o Worker direto
        self._start_fallback_worker(text, model_path, output_path, final_length_scale, voice, voice_id, category, v_speed, v_pitch)

    def _start_fallback_worker(self, text, model_path, output_path, final_length_scale, voice, voice_id, category, v_speed, v_pitch):
        self._current_worker = SynthesisWorker(
            text, model_path, output_path, final_length_scale,
            speaker_id=voice.speaker_id, engine=voice.engine,
            voices_path=str(self.downloader.voices_dir / "kokoro_v1.0.bin") if voice.engine == "kokoro" else None,
            voice_name=("pf_dora" if voice_id == "helena_hf" else "pm_alex") if voice.engine == "kokoro" else None,
            piper_script=str(PIPER_SCRIPT), kokoro_script=str(KOKORO_SCRIPT)
        )
        self._current_worker.finished.connect(lambda p: self._on_synthesis_complete(p, text, voice_id, category, v_speed, v_pitch))
        self._current_worker.error.connect(self._on_synthesis_error)
        self._current_worker.start()

    def _drain_queue(self):
        if not self._is_synthesizing and self._pending_queue:
            nxt = self._pending_queue.pop(0)
            self.synthesize(*nxt)

    def _on_synthesis_complete(self, path: str, text: str, voice_id: str, category: str, speed: float, pitch: float):
        # Tratamento da voz e cache rodam fora da thread da tela: numa notícia
        # longa isso levava minutos e congelava o app com a música anterior no ar.
        import threading

        def _post():
            try:
                self.audio_engineer.enhance_ai_voice(path, pitch=pitch)
                # Mesma chave da busca em synthesize() (com |v2): sem isso a fala nunca era reaproveitada
                cached_path = self.cache.save(f"{text}|s={speed}|p={pitch}|v2", voice_id, path, category)
            except Exception as e:
                msg = f"Erro ao preparar a voz: {e}"
                self._mainThreadCall.emit(lambda m=msg: self._on_synthesis_error(m))
                return
            self._mainThreadCall.emit(lambda: self._finish_synthesis(cached_path, category))

        threading.Thread(target=_post, name="voice-post", daemon=True).start()

    def _finish_synthesis(self, cached_path: str, category: str):
        self._is_synthesizing = False
        self.synthesisComplete.emit(cached_path, category)
        self._drain_queue()

    def _on_synthesis_error(self, msg):
        self._is_synthesizing = False
        self.synthesisError.emit(msg)
        self._drain_queue()

    @pyqtSlot(str, str, str, bool, float, float, result=str)
    def synthesizeSync(self, text, voice_id="locutor1", category="custom", bypass_cache=False, speed_override=0.0, pitch_override=0.0):
        # Versão síncrona simplificada usando servidores
        v_speed = speed_override if speed_override > 0 else self._speech_speed
        v_pitch = pitch_override if pitch_override > 0 else self._speech_pitch

        voice = self.VOICES.get(voice_id, self.VOICES["locutor1"])
        model_path, _ = self.downloader.get_model_paths(voice.model_file)
        output_path = self._create_temp_wav()
        final_scale = (v_pitch / max(0.1, v_speed)) * self._word_spacing

        success = False
        if voice.engine == "kokoro":
            success = self._synthesize_via_kokoro_server(text, model_path, str(self.downloader.voices_dir/"kokoro_v1.0.bin"),
                                                         "pf_dora" if voice_id=="helena_hf" else "pm_alex", output_path, 1.0/final_scale)
        else:
            success = self._synthesize_via_server(text, model_path, output_path, final_scale, voice.speaker_id,
                                                    noise_scale=self._noise_scale, noise_w=self._noise_w)

        if success:
            self.audio_engineer.enhance_ai_voice(output_path, pitch=v_pitch)
            return self.cache.save(f"{text}|s={v_speed}|p={v_pitch}|v2", voice_id, output_path, category)
        return ""

    @pyqtSlot(result=list)
    def getVoices(self):
        return [{"id": v.id, "name": v.name, "description": v.description} for v in self.VOICES.values()]

    def shutdown(self):
        self._stop_piper_server()
        self._stop_kokoro_server()
