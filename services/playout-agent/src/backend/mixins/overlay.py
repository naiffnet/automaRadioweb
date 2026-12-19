from PyQt6.QtCore import pyqtSlot
from src.utils.audio_utils import safe_log
from src.backend.mixins.as_run import as_run_hook


class BackendOverlayMixin:
    """Mixin para gerenciamento de áudios de overlay (VLC/Miniaudio)."""

    @pyqtSlot(str)
    def playNow(self, path):
        """Para tudo, limpa a playlist e toca o arquivo imediatamente."""
        self.player.stop()
        self.playlist.items.clear()
        self.playlist.add(path)
        self.playlist.current_index = 0
        self.playIndex(0)
        self.playlistChanged.emit()

    @pyqtSlot()
    def stopOverlay(self):
        """Para a reprodução do overlay e retoma o player se necessário."""
        self.player.stop_overlay()
        self.player.stop_bed()
        self.player.stop_tts_aux()
        self.player.stop_bed_aux()

        self._overlay_timer.stop()
        self._post_news_timer.stop()
        as_run_hook(self, "_as_run_end", "overlay", "STOPPED")
        as_run_hook(self, "_as_run_end", "news", "STOPPED")

        self._current_news_id = None
        self.overlayProgress.emit(0.0)
        self.overlayTrackFinished.emit()

    @pyqtSlot(int)
    def seekOverlay(self, ms):
        """Busca posição no áudio de overlay ativo."""
        if self._is_news_active and self.player.is_tts_aux_playing():
            self.player.seek_tts_aux(ms)
        elif self.player.overlay_player:
            self.player.seek_overlay(ms)

    @pyqtSlot()
    def pauseOverlay(self):
        self.player.pause_overlay()
        self._overlay_timer.stop()

    @pyqtSlot()
    def resumeOverlay(self):
        self.player.resume_overlay()
        self._overlay_timer.start(100)

    @pyqtSlot(str)
    def generateOverlayTTS(self, text):
        """Dispara síntese de voz para o player de overlay."""
        voice_id = self.settings_service.get("newsVoice", "locutor4")
        speed = self.settings_service.get("newsSpeed", 1.0)
        self.voice_engine.synthesize(text, voice_id, category="news", speed_override=speed)

    @pyqtSlot(str)
    def playOverlayFile(self, path, as_run_category=None):
        """Toca um arquivo no player de overlay com trilha se for notícia.

        ``as_run_category`` (opcional, chamadas Python): categoria registrada no
        as-run (ex.: 'comercial' para blocos do agendador). Sem ela, 'noticias'
        para notícias e 'OTHER' para o resto.
        """
        path_lower = path.replace("\\", "/").lower()
        is_news = "news" in path_lower or "noticia" in path_lower

        if is_news:
            self._is_news_active = True
            self._play_random_news_bed(use_aux=True)
            if self.player.play_tts_aux(path):
                self._overlay_timer.start(100)
                as_run_hook(self, "_as_run_begin", "news", path, as_run_category or "noticias",
                                   is_active=self.player.is_tts_aux_playing)
        else:
            if self.player.play_overlay(path):
                self._overlay_timer.start(100)
                as_run_hook(self, "_as_run_begin", "overlay", path, as_run_category,
                                   is_active=self.player.is_overlay_playing)

    @pyqtSlot()
    def playManualNews(self):
        """Dispara manualmente o bloco de notícias."""
        if not self.ai_service.play_news_block_now():
            print("[Backend] Erro: Não foi possível disparar o bloco de notícias.")

    @pyqtSlot(str, str)
    def playOriginalAudio(self, url, news_id=None):
        """Toca o áudio original da fonte via overlay (com toggle)."""
        if not url: return
        if self._current_news_id == news_id:
            self.stopOverlay()
            return

        if self._current_news_id:
            self.stopOverlay()

        self._is_news_active = True
        self._is_original_audio = True
        self._current_news_id = news_id

        local_path = None
        if news_id and hasattr(self, 'news_cache'):
            local_path = self.news_cache.download_audio(url, news_id)

        if local_path:
            if self.player.play_tts_aux(local_path):
                self._overlay_timer.start(100)
                as_run_hook(self, "_as_run_begin", "news", local_path, "noticias", is_active=self.player.is_tts_aux_playing)
                return True

        if self.player.play_overlay(url):
            self._overlay_timer.start(100)
            as_run_hook(self, "_as_run_begin", "news", url, "noticias", is_active=self.player.is_overlay_playing)
            return True
        return False

    @pyqtSlot()
    def _on_aux_tts_ended(self):
        """Handler para fim do TTS auxiliar."""
        self.player.stop_bed_aux()
        self._finalize_news_sequence()


    # Bed Management
    @pyqtSlot(result=list)
    def getNewsBeds(self): return self.bed_manager.list_beds()
    @pyqtSlot(str, result=bool)
    def importNewsBed(self, path): return self.bed_manager.import_bed(path)
    @pyqtSlot(str, result=bool)
    def deleteNewsBed(self, filename): return self.bed_manager.delete_bed(filename)
    @pyqtSlot(str)
    def previewNewsBed(self, path): self.player.play_bed(path, volume=50)
    @pyqtSlot()
    def stopNewsBedPreview(self): self.player.stop_bed()

    # ── P2-6: imaging rules and rotation ─────────────────────────────────────
    def _imaging_rule(self, prefix):
        """Rule for 'vinhetas' or 'carimbos', rebuilt from settings but keeping its counters."""
        from src.audio.imaging_rules import ImagingRule
        rules = self.__dict__.setdefault("_imaging_rules", {})
        fresh = ImagingRule.from_settings(self.settings_service.get, prefix)
        old = rules.get(prefix)
        if old:
            fresh.songs_since, fresh.last_at = old.songs_since, old.last_at
        rules[prefix] = fresh
        return fresh

    def _resolve_imaging_path(self, setting_key):
        import os
        from src.audio.imaging_rules import Rotation
        path = self.settings_service.get(setting_key, "")
        if not path:
            return None
        if os.path.isfile(path):
            return path
        if not os.path.isdir(path):
            return None
        files = []
        try:
            for root, _dirs, filenames in os.walk(path):
                for f in filenames:
                    if f.lower().endswith(('.mp3', '.wav', '.ogg', '.flac', '.m4a')):
                        files.append(os.path.join(root, f))
        except OSError:
            return None
        rotations = self.__dict__.setdefault("_imaging_rotations", {})
        return rotations.setdefault(setting_key, Rotation()).pick(files)

    def _resolve_jingle_path(self):
        return self._resolve_imaging_path("vinhetasPath")

    def _resolve_carimbo_path(self):
        return self._resolve_imaging_path("carimbosPath")

    def _play_carimbo(self):
        self._carimbo_timer = None
        if not self.player.is_playing:
            return
        carimbo_path = self._resolve_carimbo_path()
        if not carimbo_path:
            return
        safe_log(f"[Backend] Disparando carimbo sobreposto: {carimbo_path}")
        self.player.set_ducking(True)
        if hasattr(self, 'streaming_service') and self.streaming_service:
            self.streaming_service.set_ducking_active(True)
        if self.player.play_overlay(carimbo_path):
            as_run_hook(self, "_as_run_begin", "overlay", carimbo_path, "carimbo", is_active=self.player.is_overlay_playing)
            if hasattr(self, "carimboStarted"):
                from src.backend.mixins.decks import carimbo_title
                self.carimboStarted.emit(carimbo_title(carimbo_path))
        self._overlay_timer.start(100)
