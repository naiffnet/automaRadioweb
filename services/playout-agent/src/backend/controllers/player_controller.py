"""
═══════════════════════════════════════════════════════════════════════════════
                    PLAYER CONTROLLER - Controle de Áudio
═══════════════════════════════════════════════════════════════════════════════

Gerencia a reprodução de áudio, estados do motor e volume.
"""

from typing import List, Optional, Tuple

from PyQt6.QtCore import QObject, QTimer, pyqtProperty, pyqtSignal, pyqtSlot

from src.player.engine import AudioEngine
from src.utils.audio_utils import safe_log


class PlayerController(QObject):
    """Controlador de reprodução e motor de áudio"""

    stateChanged = pyqtSignal()
    positionChanged = pyqtSignal()
    trackEnded = pyqtSignal()
    overlayStarted = pyqtSignal()
    overlayEnded = pyqtSignal()
    cartridgeEnded = pyqtSignal()
    prelistenEnded = pyqtSignal()
    ttsAuxEnded = pyqtSignal()
    bedAuxEnded = pyqtSignal()
    outputDevicesChanged = pyqtSignal()
    inputDevicesChanged = pyqtSignal()

    def __init__(self, engineer=None, parent: Optional[QObject] = None) -> None:
        super().__init__(parent)
        self._audio_engine = AudioEngine(engineer=engineer)
        self._is_paused = False

        # Timer para atualizar posição
        self._position_timer = QTimer()
        self._position_timer.timeout.connect(self.positionChanged.emit)
        self._position_timer.start(100)

        # Conecta sinal de fim de faixa do motor
        self._audio_engine.trackEnded.connect(self.trackEnded.emit)
        self._audio_engine.overlayEnded.connect(self.overlayEnded.emit)
        self._audio_engine.cartridgeEnded.connect(self.cartridgeEnded.emit)
        self._audio_engine.prelistenEnded.connect(self.prelistenEnded.emit)
        self._audio_engine.ttsAuxEnded.connect(self.ttsAuxEnded.emit)
        self._audio_engine.bedAuxEnded.connect(self.bedAuxEnded.emit)
        self._audio_engine.outputDevicesChanged.connect(self.outputDevicesChanged.emit)
        self._audio_engine.inputDevicesChanged.connect(self.inputDevicesChanged.emit)

        # Monitoramento automático de mudança de estado interno
        self._last_playing_state = False
        self._position_timer.timeout.connect(self._check_state_sync)

    def _check_state_sync(self):
        """Monitora mudanças de estado do motor para emitir stateChanged automaticamente"""
        current_state = self.is_playing
        if current_state != self._last_playing_state:
            self._last_playing_state = current_state
            self.stateChanged.emit()
            status_str = "PLAYING" if current_state else "STOPPED/PAUSED"
            safe_log(f"[PlayerController] Estado sincronizado: {status_str}")

    @property
    def is_playing(self) -> bool:
        return self._audio_engine.is_playing() if self._audio_engine else False

    @property
    def is_paused(self) -> bool:
        return self._is_paused

    @property
    def position(self) -> int:
        return self._audio_engine.get_position() if self._audio_engine else 0

    @property
    def duration(self) -> int:
        return self._audio_engine.get_duration() if self._audio_engine else 0

    @property
    def volume(self) -> int:
        # Nota: vlc_mixer mixin usa get_volume()
        return self._audio_engine.get_volume() if self._audio_engine else 100

    @property
    def overlay_player(self):
        """Acesso direto ao player de overlay (VLC)"""
        return self._audio_engine.overlay_player if self._audio_engine else None

    def play(self, path: Optional[str] = None, apply_fade: bool = True, start_ms: int = 0) -> None:
        """Inicia ou retoma a reprodução (start_ms: cue-in)"""
        if path:
            self._audio_engine.load(path, start_ms=start_ms)
            self._audio_engine.play(apply_fade=apply_fade)
            self._is_paused = False
        elif self._is_paused:
            self._audio_engine.play()
            self._is_paused = False
        self.stateChanged.emit()
        # Delay de 200ms para garantir que o VLC mudou o estado interno antes de emitir novamente
        QTimer.singleShot(200, self.stateChanged.emit)

    def play_direct(self, path: str) -> None:
        """Reproduz áudio SEM fade - ideal para locuções de IA"""
        self._audio_engine.load(path)
        self._audio_engine.play_direct()
        self._is_paused = False
        self.stateChanged.emit()
        QTimer.singleShot(200, self.stateChanged.emit)

    def pause(self) -> None:
        """Pausa a reprodução"""
        self._audio_engine.pause()
        self._is_paused = True
        self.stateChanged.emit()

    def stop(self) -> None:
        """Para a reprodução"""
        self._audio_engine.stop()
        self._is_paused = False
        self.stateChanged.emit()
        self.positionChanged.emit()

    def seek(self, position: int) -> None:
        """Busca posição no áudio"""
        self._audio_engine.seek(position)
        self.positionChanged.emit()

    def set_volume(self, value: int) -> None:
        """Define o volume"""
        self._audio_engine.set_volume(value)
        self.stateChanged.emit()

    def set_ducking(self, active: bool) -> None:
        """Ativa ou desativa o ducking no player principal"""
        self._audio_engine.set_ducking(active)

    def play_overlay(self, path: str, volume: int = 200) -> bool:
        """Toca áudio em sobreposição (cartucheira)"""
        if self._audio_engine.play_overlay(path, volume):
            self.overlayStarted.emit()
            return True
        return False

    def is_overlay_playing(self) -> bool:
        """Verifica se overlay está tocando"""
        return self._audio_engine.is_overlay_playing()

    def stop_overlay(self) -> None:
        """Para o áudio de sobreposição"""
        self._audio_engine.stop_overlay()

    # ═══════════════════════════════════════════════════════════════════════════
    # CARTRIDGE ENGINE (VLC Independente)
    # ═══════════════════════════════════════════════════════════════════════════

    def play_cartridge(self, path: str, volume: int = 100) -> bool:
        """Toca áudio na cartucheira usando o motor VLC Independente (Alta Potência)"""
        return self._audio_engine.play_cartridge(path, volume)

    def stop_cartridge(self) -> None:
        """Para a cartucheira Miniaudio"""
        self._audio_engine.stop_cartridge()

    def is_cartridge_playing(self) -> bool:
        """Verifica se a cartucheira está tocando"""
        return self._audio_engine.is_cartridge_playing()

    def is_cartridge_slot_playing(self, slot_index: int) -> bool:
        """True while the player assigned to ``slot_index`` is playing (P4-1 as-run)."""
        target = getattr(self._audio_engine, "_cartridge_slot_map", {}).get(slot_index)
        try:
            return bool(target) and target.is_playing() == 1
        except Exception:
            return False

    def get_cartridge_position(self) -> tuple:
        """Retorna (current_seconds, total_seconds) do arquivo da cartucheira"""
        return self._audio_engine.get_cartridge_position()

    def pause_overlay(self) -> None:
        """Pausa o áudio de sobreposição (VLC e Miniaudio)"""
        self._audio_engine.pause_overlay()
        self._audio_engine.pause_tts_aux()
        self._audio_engine.pause_bed_aux()

    def resume_overlay(self) -> None:
        """Retoma o áudio de sobreposição (VLC e Miniaudio)"""
        self._audio_engine.resume_overlay()
        self._audio_engine.resume_tts_aux()
        self._audio_engine.resume_bed_aux()

    def play_bed(self, path: str, volume: int = 40) -> None:
        """Toca trilha de fundo (news bed)"""
        self._audio_engine.play_bed(path, volume)

    def stop_bed(self) -> None:
        """Para a trilha de fundo"""
        self._audio_engine.stop_bed()

    def get_live_levels(self) -> Tuple[float, float]:
        """Retorna níveis de áudio em tempo real"""
        return self._audio_engine.get_live_levels()

    def get_content_levels(self):
        """Level of the playing file at the current position, or None if not analysed."""
        return self._audio_engine.get_content_levels() if self._audio_engine else None

    # ── P2-3 / P2-5 ─────────────────────────────────────────────────────────
    def crossfade_to(self, path: str, transition, gain_db: float = 0.0, start_ms: int = 0) -> bool:
        """Overlaps ``path`` (free deck) with the item on air; False if not possible."""
        ok = self._audio_engine.crossfade_to(path, transition, gain_db, start_ms)
        if ok:
            self._is_paused = False
            self.stateChanged.emit()
            QTimer.singleShot(200, self.stateChanged.emit)
        return ok

    def set_track_gain_db(self, gain_db: float, ramp_ms: int = 0) -> None:
        """Loudness normalisation gain of the track on air (``ramp_ms``: chega aos poucos)."""
        if ramp_ms:
            self._audio_engine.set_track_gain_db(gain_db, ramp_ms=ramp_ms)
        else:
            self._audio_engine.set_track_gain_db(gain_db)

    def configure_ducking(self, depth_db: float, attack_ms: int, release_ms: int) -> None:
        self._audio_engine.configure_ducking(depth_db, attack_ms, release_ms)

    def set_deck_gain_sink(self, sink) -> None:
        """Where per-deck gains go when the internal encoder mixer is used."""
        self._audio_engine.deck_gain_sink = sink

    @property
    def remaining_ms(self) -> int:
        """Time left in the item on air (0 when unknown)."""
        duration, position = self.duration, self.position
        return max(0, duration - position) if duration > 0 else 0

    def set_processing_mode(self, mode: str) -> None:
        """Alterna entre auto e manual"""
        self._audio_engine.set_processing_mode(mode)

    def is_tts_aux_playing(self) -> bool:
        """Verifica se áudio auxiliar (Voz IA) está tocando"""
        return self._audio_engine.is_tts_aux_playing()

    def get_tts_aux_position(self) -> int:
        """Retorna posição atual do TTS auxiliar em ms"""
        return self._audio_engine.get_tts_aux_position()

    def get_tts_aux_duration(self) -> int:
        """Retorna duração total do TTS auxiliar em ms"""
        return self._audio_engine.get_tts_aux_duration()

    def seek_tts_aux(self, position_ms: int) -> None:
        """Busca posição no TTS auxiliar"""
        self._audio_engine.seek_tts_aux(position_ms)

    def seek_overlay(self, position_ms: int) -> None:
        """Busca posição no overlay (VLC)"""
        if self.overlay_player:
            self._audio_engine.seek_overlay(position_ms)

    def set_manual_eq_bands(self, bands: List[float]) -> None:
        """Define todas as bandas do EQ"""
        self._audio_engine.set_manual_eq_bands(bands)

    def set_manual_eq_band(self, index: int, value: float) -> None:
        """Define uma banda específica"""
        self._audio_engine.set_manual_eq_band(index, value)

    def set_preamp(self, value: float) -> None:
        """Define o ganho de Pré-amplificação"""
        self._audio_engine.set_preamp(value)

    def set_enhancer(self, level: float) -> None:
        """Define o nível do Harmonic Enhancer"""
        self._audio_engine.set_enhancer(level)

    def set_desser(self, level: float) -> None:
        """Define o nível do De-Esser"""
        self._audio_engine.set_desser(level)

    def set_lowcut(self, enabled: bool) -> None:
        """Ativa/Desativa o Low-Cut"""
        self._audio_engine.set_lowcut(enabled)

    def set_fade_in_duration(self, duration_ms: int) -> None:
        """Define a duração do fade-in no motor"""
        self._audio_engine.set_fade_in_duration(duration_ms)

    def set_fade_out_duration(self, duration_ms: int) -> None:
        """Define a duração do fade-out no motor"""
        self._audio_engine.set_fade_out_duration(duration_ms)

    # ═══════════════════════════════════════════════════════════════════════════
    # AUDIO OUTPUT DEVICES
    # ═══════════════════════════════════════════════════════════════════════════

    def get_audio_devices(self) -> list:
        """Lista dispositivos de saída de áudio disponíveis"""
        return self._audio_engine.get_audio_devices()

    def set_audio_output_device(self, device_id: str) -> bool:
        """Define dispositivo de saída para a playlist principal"""
        self._audio_engine.set_output_device(device_id)
        return True

    @pyqtProperty(list, notify=outputDevicesChanged)
    def outputDevices(self) -> list:
        """Retorna lista de dispositivos de saída de áudio do VLC"""
        return self._audio_engine.outputDevices

    @pyqtProperty(list, notify=inputDevicesChanged)
    def inputDevices(self) -> list:
        """Retorna lista de dispositivos de entrada (Microfone)"""
        return self._audio_engine.inputDevices

    @pyqtSlot(result=list)
    def get_prelisten_devices(self) -> list:
        """Lista dispositivos de saída disponíveis para pré-escuta (Miniaudio)"""
        return self._audio_engine.get_prelisten_devices()

    @pyqtSlot()
    def refresh_input_devices(self) -> None:
        """Força a atualização da lista de microfones"""
        self._audio_engine.refresh_input_devices()

    @pyqtSlot()
    def refresh_output_devices(self) -> None:
        """Força a atualização da lista de saídas (VLC)"""
        self._audio_engine.refresh_output_devices()
        self._audio_engine.refresh_input_devices()

    def set_prelisten_device(self, device_id: str) -> bool:
        """Define dispositivo de saída para pré-escuta"""
        return self._audio_engine.set_prelisten_device(device_id)

    def play_prelisten(self, path: str) -> bool:
        """Reproduz um arquivo no dispositivo de pré-escuta"""
        return self._audio_engine.play_prelisten(path)

    def stop_prelisten(self) -> None:
        """Para a pré-escuta"""
        self._audio_engine.stop_prelisten()

    def pause_prelisten(self) -> None:
        """Pausa a pré-escuta"""
        self._audio_engine.pause_prelisten()

    def resume_prelisten(self) -> None:
        """Retoma a pré-escuta"""
        self._audio_engine.resume_prelisten()

    @pyqtSlot(str)
    def set_microphone_device(self, device_name: str) -> bool:
        """Define dispositivo de microfone"""
        self._audio_engine.set_microphone_device(device_name)
        return True

    @pyqtSlot(bool)
    def set_internal_streaming(self, enabled: bool) -> bool:
        """Ativa/Desativa duplicação para portas UDP internas"""
        self._audio_engine.set_internal_streaming(enabled)
        return True

    @pyqtSlot(bool)
    def set_microphone_enabled(self, enabled: bool) -> bool:
        """Ativa/Desativa o microfone"""
        self._audio_engine.set_microphone_enabled(enabled)
        return True

    # ═══════════════════════════════════════════════════════════════════════════
    # AUXILIARY PLAYERS (Miniaudio)
    # ═══════════════════════════════════════════════════════════════════════════

    def play_tts_aux(self, path: str, volume: int = 100) -> bool:
        """Reproduz voz no player auxiliar Miniaudio"""
        return self._audio_engine.play_tts_aux(path, volume)

    def stop_tts_aux(self) -> None:
        """Para a voz auxiliar"""
        self._audio_engine.stop_tts_aux()

    def play_bed_aux(self, path: str, volume: int = 30) -> bool:
        """Reproduz trilha no player auxiliar Miniaudio"""
        return self._audio_engine.play_bed_aux(path, volume)

    def stop_bed_aux(self) -> None:
        """Para a trilha auxiliar"""
        self._audio_engine.stop_bed_aux()

    def get_tts_aux_position(self) -> int:
        """Retorna posição do TTS auxiliar em ms"""
        return self._audio_engine.get_tts_aux_position()

    def get_tts_aux_duration(self) -> int:
        """Retorna duração do TTS auxiliar em ms"""
        return self._audio_engine.get_tts_aux_duration()

    def get_prelisten_position(self) -> int:
        """Retorna posição da pré-escuta em ms"""
        return self._audio_engine.get_prelisten_position()

    def get_prelisten_duration(self) -> int:
        """Retorna duração da pré-escuta em ms"""
        return self._audio_engine.get_prelisten_duration()

    def seek_prelisten(self, position_ms: int) -> None:
        """Busca posição na pré-escuta"""
        self._audio_engine.seek_prelisten(position_ms)

    def is_prelisten_playing(self) -> bool:
        """Verifica se pré-escuta está tocando"""
        return self._audio_engine.is_prelisten_playing()

    def get_prelisten_file(self) -> str:
        """Retorna arquivo atual da pré-escuta"""
        return self._audio_engine.get_prelisten_file()

    def close(self):
        """Libera todos os recursos do motor de áudio"""
        self._audio_engine.close()


