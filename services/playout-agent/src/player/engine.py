"""
AudioEngine - Motor de reprodução de áudio modular (v5.0)
Arquitetura baseada em Mixins para facilitar manutenção e testabilidade.
"""


import threading

import vlc
from PyQt6.QtCore import QObject, QTimer, pyqtProperty, pyqtSignal, pyqtSlot

from src.utils.audio_utils import safe_log

# Mixins Especializados
from .mixins import (
    EngineEqualizerMixin,
    EngineEventsMixin,
    EngineMiniaudioMixin,
    EngineVLCBaseMixin,
    EngineVLCMixerMixin,
    EngineVLCOverlayMixin,
)


class AudioEngine(
    QObject,
    EngineVLCBaseMixin, EngineVLCMixerMixin, EngineVLCOverlayMixin,
    EngineMiniaudioMixin, EngineEqualizerMixin, EngineEventsMixin
):
    """
    Motor central de áudio (Agregador).
    Orquestra VLC (Música/Vídeo) e Miniaudio (Auxiliares/Pré-escuta).
    """

    # Sinais de Integração (CamelCase para compatibilidade com Backend/QML)
    trackEnded = pyqtSignal()
    overlayEnded = pyqtSignal()
    cartridgeEnded = pyqtSignal()
    prelistenEnded = pyqtSignal()
    ttsAuxEnded = pyqtSignal()
    bedAuxEnded = pyqtSignal()
    deadAirDetected = pyqtSignal()
    outputDevicesChanged = pyqtSignal()
    inputDevicesChanged = pyqtSignal()

    def __init__(self, engineer=None):
        super().__init__()

        # 1. Instâncias de Players (VLC)
        self.instance = None
        self._hw_lock = threading.Lock() # Trava para evitar concorrência em detecção de hardware
        self._player_a = None
        self._player_b = None
        self.player = None
        self.overlay_player = None
        self.bed_player = None

        # 2. Instâncias de Players (Miniaudio)
        self.prelisten_player = None
        self._prelisten_stream = None
        self._prelisten_file = ""
        self._prelisten_device_id = None
        self._prelisten_is_paused = False

        self.tts_aux_player = None
        self._tts_aux_stream = None
        self._tts_aux_file = ""
        self._tts_aux_duration = 0
        self._tts_aux_start_time = 0
        self._tts_aux_pause_time = 0
        self._tts_aux_is_paused = False
        self._tts_aux_sample_rate = 44100

        self.bed_aux_player = None
        self._bed_aux_stream = None
        self._bed_aux_file = ""
        self._bed_aux_duration = 0
        self._bed_aux_start_time = 0
        self._bed_aux_pause_time = 0
        self._bed_aux_is_paused = False

        # 2.1 Microfone e Captura (Virtual Mixer)
        self.mic_capture = None
        self.mic_output = None
        self._mic_device_id = None

        # 3. Cartucheira Dedicada (VLC)
        self.cartridge_instance = None
        self.cartridge_player = None
        self._cartridge_file = ""
        self._cartridge_volume = 100

        # 4. Estado de Processamento e Equalização
        self.equalizer = None
        self.current_file = None
        self._was_playing = False
        self._processing_mode = 'auto'
        self._normalization_enabled = True
        self._normalization_gain = 18
        self._normalization_threshold = -25
        self._normalization_ratio = 8
        self._eq_preset = 'flat'
        self._manual_bands = [0.0] * 16

        # 5. Macros Broadcast
        self._enhancer_level = 0.0
        self._desser_level = 0.0
        self._lowcut_enabled = False
        self._spatial_width = 1.0
        self._spatial_room = 0.2
        self._spatial_wet = 0.1

        # 6. Salvar/Restaurar
        self._saved_file = None
        self._saved_position = 0
        self._saved_was_playing = False

        # 7. Mixagem de Volume e Fades
        self._fade_in_duration = 0
        self._fade_out_duration = 0
        self._is_fading_in = False
        self._is_fading_out = False
        self._fade_multiplier = 1.0
        self._fade_step = 0.0
        self._master_volume = 100
        self._ducking_multiplier = 1.0

        self._fade_timer = QTimer(self)
        self._fade_timer.timeout.connect(self._update_fade)

        # 9. Mixagem de Volume e Fades para Cartucheira (v31.0)
        self._is_cartridge_fading_in = False
        self._is_cartridge_fading_out = False
        self._cartridge_fade_multiplier = 1.0
        self._cartridge_fade_step = 0.0
        self._cartridge_fade_timer = QTimer(self)
        self._cartridge_fade_timer.timeout.connect(self._update_cartridge_fade)

        # 8. Análise e Dispositivos
        from src.audio.engineer import AudioEngineer
        self.audio_engineer = engineer if engineer else AudioEngineer()
        self._last_rms_l = 0.0
        self._last_rms_r = 0.0

        self._video_handle = None
        self._current_device_id = None
        self._main_miniaudio_device_id = None
        self._audio_levels = []
        self._levels_chunk_ms = 100
        self._output_devices = []
        self._input_devices = []
        self._current_output_device = ""

        # 10. Configuração de Streaming Interno (UDP Bridge)
        self._internal_streaming = False
        self._streaming_ports = {
            'player_a': 12001,
            'player_b': 12002,
            'overlay': 12003,
            'bed': 12004,
            'cartridge': 12005,
            'tts_aux': 12006,
            'bed_aux': 12007,
            'mic': 12008
        }

        # Inicialização dos Motores
        self._initialize()
        self.refresh_input_devices()
        self.refresh_output_devices()
        self._setup_end_check()

        # 11. Timer de Hotplug (Polling de Hardware) - v41.0 (Estabilizado)
        self._hotplug_timer = QTimer(self)
        self._hotplug_timer.timeout.connect(self._check_hardware_changes)
        self._hotplug_timer.start(15000) # Verifica a cada 15 segundos (mais conservador)

    def _on_engineer_levels_updated(self, l, r):
        """Metodo mantido por compatibilidade, mas VU agora é PGM (v34.0)."""
        pass

    def _initialize(self):
        """Inicialização central dos motores VLC."""
        try:
            self._audio_levels = [] # Reset imediato e atômico
            from src.player.audio_output import configured_aout
            self.aout_module = configured_aout()
            print(f"[AudioEngine] Saída de áudio VLC: {self.aout_module}")
            args = [
                '--audio-filter=compressor:equalizer:spatializer',
                f'--aout={self.aout_module}',
                '--quiet',
                '--compressor-rms-peak=0.2',
                '--compressor-attack=25',
                '--compressor-release=150',
                '--compressor-threshold=-24',
                '--compressor-ratio=2',
                '--compressor-knee=5',
                '--compressor-makeup-gain=0',
                '--spatializer-roomsize=0.5',
                '--spatializer-width=1.0',
                '--spatializer-wet=0.0',
                '--spatializer-dry=1.0',
                '--spatializer-damp=0.5',
            ]
            self.instance = vlc.Instance(*args)
            self._player_a = self.instance.media_player_new()
            self._player_b = self.instance.media_player_new()
            self.player = self._player_a
            self.bed_player = self.instance.media_player_new()
            self.overlay_player = self.instance.media_player_new()

            # Cartucheira (VLC Independente — pool de 4 players simultâneos, P2-7)
            self.cartridge_instance = vlc.Instance('--audio-filter=equalizer', '--equalizer-preamp=12.0')
            self.cartridge_players = [self.cartridge_instance.media_player_new() for _ in range(4)]
            self.cartridge_player = self.cartridge_players[0]
            self._cartridge_slot_map = {}

            self._setup_equalizer()
            safe_log("AudioEngine: Motores VLC e Cartucheira prontos.")
        except Exception as e:
            safe_log(f"AudioEngine: Erro crítico na inicialização VLC: {e}")

    def start_monitoring(self):
        """Inicia monitoramento de silêncio (Dead Air Detection)."""
        safe_log("AudioEngine: Monitoramento de silêncio iniciado (Placeholder).")

    def close(self):
        """Encerramento limpo e imediato de todos os motores de áudio (sem fade)."""
        safe_log("AudioEngine: Encerrando motores...")

        # 1. Para timers internos (fade, crossfade, posição, cartucheira)
        for timer_attr in (
            "_fade_timer",
            "_fade_in_timer",
            "_fade_out_timer",
            "_cartridge_fade_timer",
            "_duck_timer",
            "_position_timer",
            "_event_timer",
        ):
            t = getattr(self, timer_attr, None)
            if t is not None and hasattr(t, "stop"):
                try:
                    t.stop()
                except Exception:
                    pass

        # 2. Para auxiliares (miniaudio / pré-escuta / TTS / cama / cartucheira sem fade)
        for fn_name in ("stop_prelisten", "stop_tts_aux", "stop_bed_aux", "stop_microphone"):
            fn = getattr(self, fn_name, None)
            if callable(fn):
                try:
                    fn()
                except Exception:
                    pass
        try:
            self.stop_cartridge(fast=True)
        except Exception:
            pass

        # 3. Para e libera imediatamente todos os players VLC (A, B, overlay, bed, pool de cartuchos)
        vlc_players = []
        for attr in ("_player_a", "_player_b", "player", "overlay_player", "bed_player", "cartridge_player"):
            p = getattr(self, attr, None)
            if p is not None and p not in vlc_players:
                vlc_players.append(p)
        for p in getattr(self, "cartridge_players", None) or []:
            if p is not None and p not in vlc_players:
                vlc_players.append(p)

        for p in vlc_players:
            try:
                p.audio_set_mute(True)
            except Exception:
                pass
            try:
                p.stop()
            except Exception:
                pass
            try:
                p.release()
            except Exception:
                pass

        self.player = None
        self._player_a = None
        self._player_b = None
        self.overlay_player = None
        self.bed_player = None
        self.cartridge_player = None
        self.cartridge_players = []

        # 4. Libera as instâncias libVLC
        for inst_attr in ("instance", "cartridge_instance"):
            inst = getattr(self, inst_attr, None)
            if inst is not None:
                try:
                    inst.release()
                except Exception:
                    pass
                setattr(self, inst_attr, None)

        safe_log("AudioEngine: Recursos liberados.")

    # ========== MÉTODOS DE PROCESSSAMENTO (LEGACY REDIRECTS SE NECESSÁRIO) ==========

    def set_processing_mode(self, mode):
        if mode not in ['auto', 'manual']: return
        self._processing_mode = mode
        if mode == 'auto': self._reset_to_factory_defaults()
        else: self._apply_manual_bands()

    def _reset_to_factory_defaults(self):
        self._eq_preset = 'flat'
        self.apply_eq_preset('flat')
        if self.equalizer: self.equalizer.set_preamp(0.0)
        self._enhancer_level = 0.0
        self._desser_level = 0.0
        self._lowcut_enabled = False
        self._spatial_width = 1.0
        self._spatial_room = 0.0
        self._spatial_wet = 0.0
        safe_log("AudioEngine: Configurações resetadas.")

    # Getters de Configuração
    def get_normalization_settings(self) -> dict:
        return {
            'enabled': self._normalization_enabled,
            'gain': self._normalization_gain,
            'threshold': self._normalization_threshold,
            'ratio': self._normalization_ratio,
        }
    def is_normalization_enabled(self) -> bool: return self._normalization_enabled
    def set_normalization(self, e): self._normalization_enabled = e
    def set_normalization_gain(self, g): self._normalization_gain = g
    def set_normalization_threshold(self, t): self._normalization_threshold = t
    def set_normalization_ratio(self, r): self._normalization_ratio = r

    # ========== DISPOSITIVOS DE SAÍDA (VLC) ==========
    
    @pyqtProperty(list, notify=outputDevicesChanged)
    def outputDevices(self):
        """Retorna lista de nomes (labels) de dispositivos de saída."""
        if not self._output_devices:
            self.refresh_output_devices()
        return self._output_devices

    def get_audio_devices(self) -> list:
        """
        Retorna lista formatada para ComboBox QML: [{"id": "...", "name": "..."}]
        Utiliza a lista interna gerada pelo refresh_output_devices.
        """
        if not self._output_devices:
            self.refresh_output_devices()
            
        # Garante item Padrão se a lista estiver vazia
        formatted = [{"id": "", "name": "Padrão do Sistema"}]
        
        # Mapeia os dados internos para o formato do QML
        for name in self._output_devices:
            if name != "Padrão do Sistema":
                device_id = self._output_device_ids.get(name, name)
                formatted.append({"id": device_id, "name": name})
                
        return formatted

    @pyqtProperty(list, notify=inputDevicesChanged)
    def inputDevices(self):
        """Retorna lista de nomes de dispositivos de entrada (Microfone)."""
        if not self._input_devices:
            self.refresh_input_devices()
        return self._input_devices

    @pyqtSlot()
    def refresh_input_devices(self):
        """Atualiza a lista de dispositivos de entrada (Microfone)."""
        try:
            # get_input_devices() é do miniaudio mixin
            raw_devices = self.get_input_devices()
            new_devices = [d["name"] for d in raw_devices]
            
            if self._input_devices != new_devices:
                self._input_devices = new_devices
                self.inputDevicesChanged.emit()
                safe_log(f"AudioEngine: {len(new_devices)} dispositivos de entrada detectados.")
        except Exception as e:
            safe_log(f"AudioEngine: Erro ao atualizar lista de microfones: {e}")

    def _check_hardware_changes(self):
        """Callback do timer de hotplug para verificar mudanças de hardware."""
        if getattr(self, '_is_closing', False):
            return
            
        # SALVAGUARDA CRÍTICA: Se algum player principal ou de trilha estiver tocando, 
        # pulamos a detecção de hardware para evitar deadlocks no VLC (v41.0).
        if self.is_playing():
            return
            
        # Verifica se players secundários (bed, overlay) estão ativos
        if hasattr(self, 'bed_player') and self.bed_player.is_playing(): return
        if hasattr(self, 'overlay_player') and self.overlay_player.is_playing(): return
            
        # Executa atualização com trava de segurança
        if self._hw_lock.acquire(blocking=False):
            try:
                self.refresh_input_devices()
                self.refresh_output_devices()
            finally:
                self._hw_lock.release()

    @pyqtSlot()
    def refresh_output_devices(self):
        """Atualiza a lista de dispositivos de saída disponíveis via VLC."""
        try:
            # Tenta pegar do player principal
            mods = self.player.audio_output_device_enum()
            names = []
            id_map = {}
            
            # Adiciona sempre o padrão como primeira opção
            names.append("Padrão do Sistema")
            id_map["Padrão do Sistema"] = ""
            
            if mods:
                curr = mods
                while curr:
                    try:
                        # libvlc retorna bytes, precisamos decodificar
                        d_id = curr.contents.device
                        d_desc = curr.contents.description
                        
                        device_id = d_id.decode('utf-8', 'ignore') if d_id else ""
                        description = d_desc.decode('utf-8', 'ignore') if d_desc else ""
                        
                        if device_id and description:
                            # Evita duplicatas do item Padrão se o VLC retornar algo vazio
                            if description not in names:
                                names.append(description)
                                id_map[description] = device_id
                    except Exception as e:
                        print(f"AudioEngine: Erro ao processar item do dispositivo: {e}")
                    
                    if not hasattr(curr.contents, 'next') or not curr.contents.next:
                        break
                    curr = curr.contents.next
                    
                vlc.libvlc_audio_output_device_list_release(mods)
            
            # Sincroniza se houve mudança real
            if self._output_devices != names:
                self._output_devices = names
                self._output_device_ids = id_map
                self.outputDevicesChanged.emit()
                safe_log(f"AudioEngine: {len(names)} dispositivos de saída (VLC) detectados.")
            
            # Validação de Segurança: Se dispositivo atual sumiu, volta para Default
            if self._current_output_device and self._current_output_device not in self._output_device_ids.values():
                safe_log(f"AudioEngine: ⚠️ Dispositivo atual ({self._current_output_device}) desconectado! Revertendo para Padrão.")
                self.set_output_device("Padrão do Sistema")
                
        except Exception as e:
            safe_log(f"AudioEngine: Erro crítico ao listar saídas: {e}")
            # Fallback mínimo
            if not self._output_devices:
                self._output_devices = ["Padrão do Sistema"]
                self._output_device_ids = {"Padrão do Sistema": ""}

    @pyqtSlot(str)
    def set_output_device(self, device_name: str):
        """Define o dispositivo de saída para todos os players VLC (por nome)."""
        if not device_name:
            return
        
        # Resolve o ID real do VLC pelo nome
        device_id = getattr(self, '_output_device_ids', {}).get(device_name, device_name)
            
        if device_id == self._current_output_device:
            return
            
        safe_log(f"AudioEngine: Trocando saída para: {device_name} (ID: {device_id})")
        self._current_output_device = device_id
        
        players = [self._player_a, self._player_b, self.bed_player, self.overlay_player, self.cartridge_player]
        for p in players:
            if p:
                p.audio_output_device_set(None, device_id.encode('utf-8'))

    @pyqtSlot(str)
    def set_microphone_device(self, device_name: str):
        """Define o dispositivo de microfone pelo nome."""
        devices = self.get_input_devices()
        for d in devices:
            if d["name"] == device_name:
                self.set_mic_device(str(d["id"]))
                safe_log(f"AudioEngine: Microfone definido para: {device_name}")
                return
        safe_log(f"AudioEngine: Dispositivo de microfone não encontrado: {device_name}")

    @pyqtSlot(bool)
    def set_internal_streaming(self, enabled: bool):
        """Ativa/Desativa a duplicação do áudio para portas UDP internas."""
        self._internal_streaming = enabled
        safe_log(f"AudioEngine: Streaming interno {'ativado' if enabled else 'desativado'}")
        
        # Hot-reload: se uma faixa já está tocando, recarrega para aplicar/remover a opção sout UDP
        if self.current_file and self.player:
            try:
                is_playing = self.player.is_playing() == 1
                current_pos = self.player.get_time() if is_playing else 0
                
                if is_playing and current_pos > 0:
                    safe_log(f"AudioEngine: Hot-reload da faixa atual para {'ativar' if enabled else 'desativar'} ponte UDP (pos={current_pos}ms)")
                    # Determina qual player está ativo
                    active_source = 'player_a'
                    if hasattr(self, '_active_player') and self._active_player == 'b':
                        active_source = 'player_b'
                    
                    # Recarrega a mesma mídia
                    self.load(self.current_file, active_source)
                    self.play()
                    
                    # Restaura a posição (pequeno delay para o VLC processar)
                    if current_pos > 500:
                        from PyQt6.QtCore import QTimer
                        QTimer.singleShot(100, lambda: self.player.set_time(current_pos))
            except Exception as e:
                safe_log(f"AudioEngine: Erro no hot-reload: {e}")

    def get_internal_port(self, source: str) -> int:
        """Retorna a porta UDP de um canal de áudio."""
        return self._streaming_ports.get(source, 0)

