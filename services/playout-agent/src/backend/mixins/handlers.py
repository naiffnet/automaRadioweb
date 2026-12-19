import os

from src.utils.audio_utils import safe_log
from src.backend.mixins.as_run import as_run_hook
from src.backend.mixins.timing import timing_hook


class BackendHandlersMixin:
    """Mixin para gerenciar handlers de eventos e callbacks do Backend."""

    def _on_playlist_changed(self):
        self.playlistChanged.emit()
        self.currentTrackChanged.emit()
        self._sync_playlist_model()

    def _on_overlay_ended(self):
        """Chamado quando um áudio de overlay (notícia/comercial) termina."""
        self._overlay_timer.stop()
        as_run_hook(self, "_as_run_end", "overlay", "COMPLETED")

        self._cartridge_active_index = -1
        self._cartridge_progress = 0.0
        self.cartridgeActiveIndexChanged.emit(-1)
        self.cartridgeProgressChanged.emit(0.0)

        if self._is_news_active:
            self._start_post_news_sequence()
        else:
            self.player.stop_bed()
            self.overlayProgress.emit(0.0)

            if not self._is_locutor_mode:
                safe_log("[Backend] 🔊 Ducking: Restaurando volume da música...")
                self.player.set_ducking(False)
                if hasattr(self, 'streaming_service') and self.streaming_service:
                    self.streaming_service.set_ducking_active(False)

            self.overlayTrackFinished.emit()

    def _start_post_news_sequence(self):
        """Inicia os 5 segundos finais de trilha após a voz acabar"""
        safe_log("[Backend] Voz de notícia encerrada. Iniciando 5s de trilha...")
        self.overlayProgress.emit(1.0)
        self._post_news_timer.start(5000)

    def _finalize_news_sequence(self):
        """Finaliza a trilha e volta a música principal após o delay"""
        safe_log("[Backend] Finalizando sequência de notícia. Retomando música...")
        as_run_hook(self, "_as_run_end", "news", "COMPLETED")
        self.player.stop_bed()
        self.player.set_ducking(False)
        if hasattr(self, 'streaming_service') and self.streaming_service:
            self.streaming_service.set_ducking_active(False)
        self._is_news_active = False
        self._is_original_audio = False
        self._current_news_id = None
        self.overlayProgress.emit(0.0)
        self.overlayTrackFinished.emit()

    def _on_track_ended(self):
        if self._controls_locked: self.set_controls_lock(False)
        as_run_hook(self, "_as_run_end", "main", "COMPLETED")  # P4-1 (natural end or segue point)

        # 0. Soft fixed-time item waiting for this one to end (P3-2)
        if timing_hook(self, "_timing_on_track_ended", default=False):
            return

        # 0.5. Parar após este item (Pro 2 toolbar) ou modo ASSIST/MANUAL (P3-3)
        if getattr(self, "_stop_after_current", False):
            self._stop_after_current = False
            if hasattr(self, "stopAfterCurrentChanged"):
                self.stopAfterCurrentChanged.emit(False)
            safe_log("[Backend] Parar após este: aguardando comando do operador.")
            return

        mode = getattr(self, "_playout_mode", "AUTO")
        if mode in ("ASSIST", "MANUAL"):
            safe_log(f"[Backend] Modo {mode}: reprodução pausada ao fim do item.")
            return

        # 1. Se terminamos de tocar uma Vinheta intercalada, limpa a flag e prossegue normalmente
        if getattr(self, '_playing_jingle', False):
            self._playing_jingle = False
            safe_log("[Backend] Vinheta concluída. Prosseguindo para a música/locução...")
            if not self.ai_service.handle_track_ended(): self.next()
            return

        # 2. Vinheta entre músicas quando a regra pede (P2-6: a cada N músicas / M minutos, faixa horária)
        if self.settings_service.get("vinhetasEnabled", False):
            from datetime import datetime
            rule = self._imaging_rule("vinhetas")
            rule.song_finished(getattr(self, "_current_category", None) or "musica")
            now = datetime.now()
            if rule.is_due(now, self._peek_next_category()):
                jingle_path = self._resolve_jingle_path()
                if jingle_path:
                    rule.played(now)
                    self._playing_jingle = True
                    safe_log(f"[Backend] Inserindo vinheta entre músicas: {jingle_path}")
                    # Full level over the outgoing tail when this came from a segue (P2-3)
                    self._start_item(jingle_path, "vinheta", apply_fade=False)
                    return

        # 3. Fluxo normal (IA ou próxima música)
        if not self.ai_service.handle_track_ended(): self.next()

    def _peek_next_category(self):
        """Category of the item after the current one (musica when unknown)."""
        try:
            item = self.playlist.items[self.playlist.current_index + 1]
            return item.get("category", "musica") if isinstance(item, dict) else getattr(item, "category", "musica")
        except (IndexError, AttributeError, TypeError):
            return "musica"

    def _on_voice_synthesis_complete(self, path, category):
        """Handler central para fim de síntese"""
        if category in ["news_manual", "preview_test", "custom"]:
            self.overlayTTSReady.emit(path, category)

    def _on_announcement_ready(self, audio_path, category=""):
        safe_log(f"[Backend] DEBUG: _on_announcement_ready disparado. Audio: {os.path.basename(audio_path)}, Cat: {category}")
        if category == "noticias":
            self._is_news_active = True
            if self.player.is_playing:
                self.player.pause()
                self._paused_by_overlay = True

            self.overlayRequested.emit(category, [], "")
            self._play_random_news_bed()
            self.player.play_cartridge(audio_path, volume=100)
            as_run_hook(self, "_as_run_begin", "news", audio_path, "noticias", source="AI",
                               is_active=self.player.is_cartridge_playing)
            self.player.cartridgeEnded.connect(self._on_news_tts_ended)
            return

        try:
            self.player.trackEnded.disconnect(self._on_track_ended)
        except (TypeError, RuntimeError):
            pass

        self.player.trackEnded.connect(self._on_announcement_finished)
        self.player.play_direct(audio_path)
        as_run_hook(self, "_as_run_main_started", audio_path, category or "locucao", source="AI")
        self.currentTrackChanged.emit()
        self._sync_playlist_model()

    def _on_announcement_finished(self):
        safe_log("[Backend] DEBUG: _on_announcement_finished disparado.")
        as_run_hook(self, "_as_run_end", "main", "COMPLETED")
        try:
            self.player.trackEnded.disconnect(self._on_announcement_finished)
        except (TypeError, RuntimeError):
            pass

        try:
            self.player.trackEnded.disconnect(self._on_track_ended)
        except (TypeError, RuntimeError):
            pass

        self.player.trackEnded.connect(self._on_track_ended)

        if self._is_news_active:
            self._start_post_news_sequence()
        else:
            self.player.stop_bed()
            idx, path = self.ai_service.get_pending_data()
            if idx >= 0:
                self.playIndex(idx, path_override=path)
            else:
                self.next()

    def _on_news_tts_ended(self):
        """Handler para quando o TTS de notícias (miniaudio) termina"""
        as_run_hook(self, "_as_run_end", "news", "COMPLETED")
        try:
            self.player.cartridgeEnded.disconnect(self._on_news_tts_ended)
        except (TypeError, RuntimeError):
            pass

        if self._is_news_active:
            self._start_post_news_sequence()

    def _on_news_update_started(self):
        self._news_updating = True
        self.newsUpdatingChanged.emit(True)

    def _on_news_update_finished(self):
        self._news_updating = False
        self.newsUpdatingChanged.emit(False)
        self.newsUpdated.emit()

    def _update_info(self, path):
        from src.utils import get_metadata
        meta = get_metadata(path)
        self._current_track = meta.get('title', os.path.basename(path))
        self._current_artist = meta.get('artist', 'Desconhecido')
        self._current_album = meta.get('album', '')
        self._current_genre = meta.get('genre', '')
        self._current_year = str(meta.get('year', ''))

        self.history.add_entry(
            self._current_track, 
            self._current_artist, 
            path,
            isrc=meta.get('isrc', ''),
            album=self._current_album
        )
        self.ranking.register_play(self._current_track, self._current_artist, path)
        self.currentTrackChanged.emit()

    def _update_overlay_progress(self):
        """Atualiza o progresso do overlay player para a UI."""
        is_playing = False
        is_buffering = False

        if self._is_news_active and self.player.is_tts_aux_playing():
            curr = self.player.get_tts_aux_position()
            total = self.player.get_tts_aux_duration()
            is_playing = True
            if total > 0:
                prog = min(1.0, curr / total)
                self.overlayProgress.emit(prog)
                self.overlayElapsed.emit(curr)
                self.overlayDuration.emit(total)
            return

        active_cart = getattr(self, "_cartridge_ctrl", None)
        cart_idx = active_cart.active_index if active_cart is not None else getattr(self, '_cartridge_active_index', -1)
        if cart_idx != -1:
            if self.player.is_cartridge_playing():
                curr_sec, total_sec = self.player.get_cartridge_position()
                if total_sec > 0:
                    prog = max(0.0, min(1.0, curr_sec / total_sec))
                    is_playing = True
                    self._cartridge_progress = prog
                    if active_cart is not None:
                        active_cart.set_progress(prog)
                    else:
                        self.cartridgeProgressChanged.emit(prog)
                    self.overlayProgress.emit(prog)
                    self.overlayElapsed.emit(int(curr_sec * 1000))
                    self.overlayDuration.emit(int(total_sec * 1000))
                return
            # Após grace period de 0,6 s de abertura do VLC, se parou de tocar, encerra o estado do cartucho
            import time as _time
            if _time.monotonic() - getattr(self, "_cartridge_started_at", 0.0) > 0.6:
                self._on_cartridge_ended()
                return

        if self.player.overlay_player:
            try:
                ovlp = self.player.overlay_player
                state = ovlp.get_state()
                is_playing = (state == 3)
                is_buffering = (state in [1, 2])

                if is_playing or is_buffering:
                    curr = ovlp.get_time()
                    total = ovlp.get_length()

                    if curr >= 0:
                        self.overlayElapsed.emit(curr)

                    if total > 0:
                        self._overlay_known_duration = total
                        self.overlayDuration.emit(total)
                        progress = max(0.0, min(1.0, curr / total))
                        self.overlayProgress.emit(progress)
                    elif hasattr(self, '_overlay_known_duration') and self._overlay_known_duration > 0:
                        self.overlayDuration.emit(self._overlay_known_duration)
                        progress = max(0.0, min(1.0, curr / self._overlay_known_duration))
                        self.overlayProgress.emit(progress)
            except Exception as e:
                safe_log(f"[BackendHandlers] Erro: {e}")

        if not is_playing and not is_buffering:
            if not hasattr(self, '_overlay_ticks'): self._overlay_ticks = 0
            self._overlay_ticks += 1
            if self._overlay_ticks > 30:
                self._overlay_timer.stop()
                self._overlay_ticks = 0
                if getattr(self, '_cartridge_active_index', -1) != -1:
                    self.player.stop_cartridge()
                self._on_overlay_ended()
        else:
            self._overlay_ticks = 0
