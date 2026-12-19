import vlc
from PyQt6.QtCore import QTimer


class EngineEventsMixin:
    """Mixin para tratamento de eventos e monitoramento de fim de trilha."""

    def _setup_end_check(self):
        self.end_timer = QTimer(self)
        self.end_timer.timeout.connect(self._check_end)
        self.end_timer.start(500)

    def _check_end(self):
        # Verifica player principal
        if getattr(self, 'player', None):
            is_playing = self.is_playing()
            if getattr(self, '_was_playing', False) and not is_playing:
                # Verifica se terminou de fato (State=Ended) ou se estava no final
                state = self.player.get_state()
                pos = self.player.get_position()
                
                if state == vlc.State.Ended or pos > 0.95 or pos < 0:
                    self.trackEnded.emit()
            
            elif is_playing and getattr(self, '_fade_out_duration', 0) > 0 and not getattr(self, '_is_fading_out', False):
                if getattr(self, '_temp_disable_fade', False):
                    pass
                else:
                    length = self.player.get_length()
                    pos = self.player.get_time()
                    if length > 0 and (length - pos) <= self._fade_out_duration:
                        self._start_fade_out()
            self._was_playing = is_playing

        # Verifica overlay player
        if getattr(self, 'overlay_player', None) and self.overlay_player.is_playing():
            if self.overlay_player.get_position() > 0.95:
                self.overlay_player.stop()
                self.overlayEnded.emit()

        # Verifica cartridge player
        if getattr(self, 'cartridge_player', None) and self.cartridge_player.is_playing():
            if self.cartridge_player.get_position() > 0.98:
                self.cartridge_player.stop()
                self.cartridgeEnded.emit()

        # Verifica pré-escuta (Miniaudio)
        if getattr(self, 'prelisten_player', None) and getattr(self, '_prelisten_stream', None):
            try:
                pos = self.get_prelisten_position()
                dur = self.get_prelisten_duration()
                if dur > 0 and pos >= (dur - 100):
                    self.stop_prelisten()
                    self.prelistenEnded.emit()
            except: pass

        # Verifica TTS Auxiliar (Miniaudio)
        if getattr(self, 'tts_aux_player', None) and getattr(self, '_tts_aux_start_time', 0) > 0:
            try:
                pos = self.get_tts_aux_position()
                dur = self.get_tts_aux_duration()
                if dur > 0 and pos >= (dur - 100):
                    self.stop_tts_aux()
                    self.ttsAuxEnded.emit()
            except: pass

        # Verifica Bed Auxiliar (Miniaudio)
        if getattr(self, 'bed_aux_player', None) and getattr(self, '_bed_aux_stream', None):
            try:
                pos = int(getattr(self._bed_aux_stream, 'current_position', 0) * 1000)
                dur = int(getattr(self._bed_aux_stream, 'duration', 0) * 1000)
                if dur > 0 and pos >= (dur - 100):
                    self.stop_bed_aux()
                    self.bedAuxEnded.emit()
            except: pass
