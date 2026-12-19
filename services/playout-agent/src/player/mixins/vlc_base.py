import threading

import vlc

from src.utils.audio_utils import analyze_audio_levels, safe_log


class EngineVLCBaseMixin:
    """Mixin para lógica básica de reprodução VLC (A/B, Play/Stop/Seek)."""

    def load(self, path: str, source_id: str = None, start_ms: int = 0) -> bool:
        if not hasattr(self, 'instance'):
            return False
        if source_id is None:
            # The deck on air: after a crossfade that is deck B, and a cut must replace it
            # (loading A while B keeps playing would put two songs on air).
            source_id = 'player_b' if (self.player is not None and self.player is getattr(self, '_player_b', None)) else 'player_a'
            
        if source_id in ['player_a', 'player_b']:
            self._temp_disable_fade = False

        # Determina qual player usar baseado no source_id
        target_player = self.player # Fallback
        if source_id == 'player_a' and hasattr(self, '_player_a'):
            target_player = self._player_a
        elif source_id == 'player_b' and hasattr(self, '_player_b'):
            target_player = self._player_b
        elif source_id == 'overlay' and hasattr(self, 'overlay_player'):
            target_player = self.overlay_player
        elif source_id == 'bed' and hasattr(self, 'bed_player'):
            target_player = self.bed_player
        elif source_id == 'cartridge' and hasattr(self, 'cartridge_player'):
            target_player = self.cartridge_player

        if not target_player:
            return False

        try:
            media = self.instance.media_new(path)
            if start_ms and start_ms > 0:
                media.add_option(f":start-time={start_ms / 1000.0:.3f}")  # cue-in (P2-2)
            
            # Se o streaming interno estiver ativo, redireciona a saída para UDP (PCM Bruto)
            if getattr(self, '_internal_streaming', False):
                port = getattr(self, 'get_internal_port', lambda x: 0)(source_id)
                if port > 0:
                    # v7.0: REMOVIDO dst=display para que audio_set_volume() funcione.
                    # Antes: duplicate{dst=display,dst=std{udp}} — o display bypassava o volume.
                    # Agora: saída vai SOMENTE para UDP (BridgeMixer aplica volume master).
                    # O usuário monitora via streaming web, não via caixa de som do servidor.
                    sout = f":sout=#transcode{{acodec=s16l,channels=2,samplerate=44100}}:std{{access=udp,mux=raw,dst=127.0.0.1:{port}}}"
                    media.add_option(sout)
                    print(f"AudioEngine: Roteando {source_id} para UDP PCM {port} (sem display)")

            target_player.set_media(media)
            # v5.7: REMOVIDA LINHA audio_set_volume(100) para persistir volume master
            
            # Se for carregado no player principal, atualiza current_file
            if target_player in [getattr(self, '_player_a', None), getattr(self, '_player_b', None)]:
                self.current_file = path
                self.player = target_player # Sincroniza o player 'ativo'
            self.current_file = path
            self._was_playing = False

            # Iniciar análise de níveis em background
            threading.Thread(target=self._run_analysis, args=(path,), daemon=True).start()
            return True
        except Exception as e:
            safe_log(f"Error loading: {e}")
            return False

    def play(self, apply_fade: bool = True):
        if self.player:
            # v5.8: Se já estiver pausado, retoma com set_pause(0) para não quebrar o streaming
            if self.player.get_state() == vlc.State.Paused:
                self.player.set_pause(0)
                self._was_playing = True
                return

            if not apply_fade:
                self._temp_disable_fade = True

            if self._fade_in_duration > 0 and not getattr(self, '_temp_disable_fade', False):
                self._fade_multiplier = 0.0
                self._apply_effective_volume()
                self.player.play()
                self._start_fade_in()
            else:
                self._fade_multiplier = 1.0
                self._apply_effective_volume()
                self.player.play()
            self._was_playing = True

    def play_direct(self):
        """Reproduz sem fade."""
        if self.player:
            self._temp_disable_fade = True
            self._fade_multiplier = 1.0
            self._apply_effective_volume()
            self.player.play()
            self._was_playing = True

    def pause(self):
        if getattr(self, '_xfade', None):
            self.stop_other_deck()  # pausing mid-crossfade: keep only the deck on air
        if self.player:
            # v5.9: Usa set_pause(1) em vez de pause() para garantir que PAUSA, 
            # já que pause() no VLC alterna (toggle) e pode desincronizar com streaming.
            self.player.set_pause(1)

    def stop(self):
        if getattr(self, '_xfade', None):
            self.stop_other_deck()
        if self.player:
            self.player.stop()
            self._was_playing = False
        self._fade_timer.stop()
        self._is_fading_in = False
        self._is_fading_out = False
        self._fade_multiplier = 1.0
        self._last_vlc_time = None
        self._last_sync_time = 0.0

    def seek(self, position_ms: int):
        if self.player:
            self.player.set_time(int(position_ms))
            self._last_vlc_time = None
            self._last_sync_time = 0.0

    def get_position(self) -> int:
        if not hasattr(self, 'player') or not self.player:
            return 0
        # FIX: Quando VLC termina, get_time() reseta para 0.
        # Retorna a duração total para a barra chegar a 100%.
        state = self.player.get_state()
        if state == vlc.State.Ended:
            return self.player.get_length() or 0
            
        if state != vlc.State.Playing:
            self._last_vlc_time = None
            return self.player.get_time()
            
        import time
        current_vlc_time = self.player.get_time()
        
        # Inicializa se for a primeira vez
        if not hasattr(self, '_last_vlc_time') or self._last_vlc_time is None:
            self._last_vlc_time = current_vlc_time
            self._last_sync_time = time.time()
            return current_vlc_time
            
        # Se o VLC atualizou o tempo, re-sincroniza a âncora
        if current_vlc_time != self._last_vlc_time:
            self._last_vlc_time = current_vlc_time
            self._last_sync_time = time.time()
            
        # Calcula a interpolação desde a última sincronização
        elapsed_ms = int((time.time() - self._last_sync_time) * 1000)
        
        # Limita a interpolação para não passar de 400ms além do VLC 
        # (evita drifts caso a CPU engasgue ou o áudio pare temporariamente)
        if elapsed_ms > 400:
            elapsed_ms = 400
            
        pos = current_vlc_time + elapsed_ms
        length_ms = self.player.get_length()
        
        if length_ms > 0 and pos > length_ms:
            return length_ms
            
        return pos

    def get_duration(self) -> int:
        return self.player.get_length() if (hasattr(self, 'player') and self.player) else 0

    def is_playing(self) -> bool:
        if not hasattr(self, 'player') or not self.player or not hasattr(vlc, 'State'):
            return False
        state = self.player.get_state()
        return state in [vlc.State.Playing, vlc.State.Opening, vlc.State.Buffering]

    @property
    def position(self) -> int: return self.get_position()

    @property
    def duration(self) -> int: return self.get_duration()

    @property
    def is_playing_prop(self) -> bool: return self.is_playing()

    @property
    def is_paused(self) -> bool:
        if not hasattr(self, 'player') or not self.player or not hasattr(vlc, 'State'):
            return False
        return self.player.get_state() == vlc.State.Paused

    def set_video_handle(self, handle: int):
        self._video_handle = handle
        if self.player and handle:
            import sys
            if sys.platform == "win32":
                self.player.set_hwnd(handle)
            elif sys.platform == "darwin":
                self.player.set_nsobject(handle)
            else:
                self.player.set_xwindow(handle)

    def has_video(self) -> bool:
        return self.player.video_get_size()[0] > 0 if self.player else False

    def save_position(self):
        self._saved_file = self.current_file
        self._saved_position = self.get_position()
        self._saved_was_playing = self.is_playing()

    def restore_position(self) -> bool:
        if self._saved_file:
            self.load(self._saved_file)
            self.seek(self._saved_position)
            if self._saved_was_playing:
                self.play()
            self._saved_file = None
            self._saved_position = 0
            self._saved_was_playing = False
            return True
        return False

    def has_saved_position(self) -> bool:
        return getattr(self, '_saved_file', None) is not None

    def _run_analysis(self, path):
        """Internal helper for level analysis."""
        # P2-1: decode with miniaudio (works without FFmpeg); pydub only as fallback
        from src.audio.analysis import vu_levels
        levels = vu_levels(path, self._levels_chunk_ms)
        if levels is None:
            levels = analyze_audio_levels(path, self._levels_chunk_ms)
        if path != getattr(self, 'current_file', None):
            return  # a newer track was loaded meanwhile: do not show stale levels
        self._audio_levels = levels
        safe_log(f"AudioEngine: Análise de níveis concluída ({len(self._audio_levels)} samples)")
