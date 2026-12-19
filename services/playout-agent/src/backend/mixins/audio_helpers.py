import os
import random

from PyQt6.QtCore import QTimer, pyqtSlot

from src.utils.audio_utils import safe_log
from src.backend.mixins.as_run import as_run_hook


class BackendAudioHelpersMixin:
    """Mixin para lógica auxiliar de áudio (marcadores, segue, ducking)."""

    def _fetch_elite_markers(self, path):
        """Busca os pontos de Intro/Outro no banco de dados."""
        search_path = path.replace('\\', '/')
        try:
            if not self.indexer:
                print("[Backend] Aviso: Indexador não disponível para buscar marcadores.")
                self._current_outro_ms = 0
                return

            with self.indexer._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT intro_ms, outro_ms FROM media WHERE path = ?", (search_path,))
                row = cursor.fetchone()
                if row:
                    intro, outro = row
                    self._current_outro_ms = outro
                    safe_log(f"[Backend] Marcadores de Elite carregados: Intro={intro}ms, Outro={outro}ms")
                else:
                    self._current_outro_ms = 0
                    safe_log("[Backend] Marcadores de Elite: Obra não encontrada ou sem pontos definidos.")
        except Exception as e:
            safe_log(f"[Backend] ERRO CRÍTICO ao buscar marcadores: {e}")
            self._current_outro_ms = 0

    def _check_intelligent_segue(self):
        """Verifica se chegou no ponto de disparar a próxima faixa (Smart Mix)."""
        if self._current_outro_ms > 0 and not self._segue_triggered and not self._is_news_active:
            pos = self.player.position
            if pos >= self._current_outro_ms - 200:
                print(f"[Backend] ✨ Intelligent Segue ativado no ponto {self._current_outro_ms}ms (Pos: {pos}ms)")
                self._segue_triggered = True
                # Same path as a natural end: jingles, AI links and the rotation apply (P2-6)
                QTimer.singleShot(0, self._on_track_ended)

    @pyqtSlot()
    def _apply_auto_ducking(self, force=False):
        """Aplica redução de volume (ducking) na música principal durante overlays."""
        # Desativado conforme solicitação do usuário: manter volume normal de reprodução
        pass

    def _on_cartridge_ended(self):
        """Handler específico para fim de áudio da cartucheira."""
        print("[Backend] 🔊 Cartucheira finalizada. Restaurando volume...")
        if hasattr(self, "_overlay_timer") and self._overlay_timer:
            self._overlay_timer.stop()
        ctrl = getattr(self, "_cartridge_ctrl", None)
        if ctrl is not None:
            ctrl._active_index = -1
            if hasattr(ctrl, "_active_slots"):
                ctrl._active_slots.clear()
            ctrl.set_progress(0.0)
        self._cartridge_active_index = -1
        self._cartridge_progress = 0.0
        self.cartridgeActiveIndexChanged.emit(-1)
        self.cartridgeProgressChanged.emit(0.0)
        self.overlayTrackFinished.emit()
        self.player.set_ducking(False)
        if hasattr(self, 'streaming_service') and self.streaming_service:
            self.streaming_service.set_ducking_active(False)

    def _start_item(self, path, category, apply_fade=True, start_override_ms=None):
        """
        Puts ``path`` on air (P2-1/P2-2/P2-3): loudness gain from the analysis,
        start at the cue-in, and overlap with the item on air when the
        transition plan allows it. Returns "crossfade" or "cut".
        ``start_override_ms``: start point the operator picked on the deck
        waveform for this play only (wins over the cue-in).
        """
        from src.audio.transitions import plan_transition
        from src.backend.mixins.loudness_prep import loudness_gain_db

        s = self.settings_service
        analysis = self.indexer.get_track_analysis(path) if getattr(self, "indexer", None) else None
        if not analysis:
            analysis = (getattr(self, "_loudness_memo", None) or {}).get(path)
        gain_db, start_ms = 0.0, 0
        if analysis:
            start_ms = int(analysis.get("cue_in_ms") or 0)
            gain_db = loudness_gain_db(analysis, s)
        self._loudness_on_air = path
        late = getattr(self, "_schedule_late_loudness", None)
        if not analysis and callable(late) and s.get("loudnessNormalization", True):
            late(path)  # mede com a faixa no ar e ajusta o volume aos poucos
        if start_override_ms is not None and int(start_override_ms) > 0:
            start_ms = int(start_override_ms)
        transition = plan_transition(
            getattr(self, "_current_category", None), category, self.player.remaining_ms,
            int(s.get("crossfadeMs", 1500) or 0), s.get("crossfadeCurve", "equal_power"),
            outgoing_playing=bool(self.player.is_playing),
        )
        self._current_category = category
        prep = getattr(self, "prepare_upcoming_loudness", None)
        if not transition.is_cut and self.player.crossfade_to(path, transition, gain_db, start_ms):
            as_run_hook(self, "_as_run_main_started", path, category)
            if callable(prep):
                prep()
            return "crossfade"
        self.player.set_track_gain_db(gain_db)
        self.player.play(path, apply_fade=apply_fade, start_ms=start_ms)
        as_run_hook(self, "_as_run_main_started", path, category)
        if callable(prep):
            prep()
        return "cut"

    def _apply_ducking_settings(self):
        """Ducking depth/attack/release (P2-5) for both the sound card and the encoder mixer."""
        s = self.settings_service
        depth, attack, release = float(s.get("duckDepthDb", -9.0)), int(s.get("duckAttackMs", 300)), int(s.get("duckReleaseMs", 800))
        self.player.configure_ducking(depth, attack, release)
        if getattr(self, "streaming_service", None):
            self.streaming_service.configure_ducking(depth, attack, release)

    def _handle_dead_air(self):
        """Lida com silêncio detectado (Dead Air)."""
        import time
        now = time.time()
        if now - self._last_dead_air_skip < 10: # Proteção contra skips múltiplos
            return

        print("[Backend] ⚠️ DEAD AIR DETECTADO! Pulando para próxima...")
        self._last_dead_air_skip = now
        self.next()

    # ── Dead-air supervision (P1-3 / P1-4) ─────────────────────────────────
    def _setup_dead_air_supervisor(self):
        """Real silence watchdog on the program level, ticked by a QTimer (Qt thread)."""
        from src.agent.dead_air import DeadAirSupervisor, DeadAirWatchdog, emergency_folder_status

        s = self.settings_service
        alert_after = self._dead_air_seconds_setting()
        watchdog = DeadAirWatchdog(
            is_playing_fn=lambda: bool(self.player.is_playing),
            get_level_fn=self.get_current_level,
            silence_timeout_sec=alert_after,
            check_interval_sec=1.0,
        )
        self.dead_air = DeadAirSupervisor(
            watchdog,
            alert_after_sec=alert_after,
            on_alert=lambda secs: self._report_dead_air("alert", secs),
            on_skip=self._on_dead_air_skip,
            on_emergency=self._start_emergency_playlist,
            on_recovered=lambda: self._report_dead_air("recovered", 0),
            on_blind=lambda: self._report_dead_air("blind", 0),
        )
        self.dead_air.enabled = bool(s.get("deadAirProtection", True))

        ok, msg = emergency_folder_status(s.get("emergencyFolder", ""))
        self.emergency_status = {"ok": ok, "message": msg}
        safe_log(f"[Backend] {'✅' if ok else '⚠️'} {msg}")

        self._dead_air_timer = QTimer(self)
        self._dead_air_timer.setInterval(1000)
        self._dead_air_timer.timeout.connect(self.dead_air.tick)
        self._dead_air_timer.start()

    def _dead_air_seconds_setting(self) -> int:
        try:
            return max(5, int(self.settings_service.get("deadAirSeconds", 10) or 10))
        except (TypeError, ValueError):
            return 10

    def _report_dead_air(self, state: str, seconds: int):
        safe_log(f"[Backend] DEAD AIR: {state} ({seconds}s)")
        self.deadAirStateChanged.emit(state, int(seconds))

    def _on_dead_air_skip(self):
        self._report_dead_air("skip", self.dead_air.watchdog.consecutive_silent_seconds)
        self._last_dead_air_skip = 0  # the supervisor already rate-limits
        self._handle_dead_air()

    def _start_emergency_playlist(self) -> bool:
        """Appends the emergency folder (shuffled) to the playlist and plays it."""
        from src.agent.dead_air import list_emergency_files

        secs = self.dead_air.watchdog.consecutive_silent_seconds
        files = list_emergency_files(self.settings_service.get("emergencyFolder", ""))
        if not files:
            safe_log("[Backend] 🚨 Playlist de emergência indisponível (pasta vazia ou não configurada)!")
            self._report_dead_air("emergency_unavailable", secs)
            return False
        start = self.playlist.count
        for path in files:
            self.playlist.add(path)
        self.playlistChanged.emit()
        self._report_dead_air("emergency", secs)
        self.playIndex(start)
        return True
    def _play_random_news_bed(self, use_aux=False):
        """Sorteia e toca uma trilha de fundo para notícias (Bed)."""
        bed_path = self.bed_manager.get_random_bed("noticias")
        if bed_path:
            print(f"[Backend] 🎵 Tocando trilha de fundo: {os.path.basename(bed_path)}")
            self.player.play_bed(bed_path, volume=40)
        else:
            self._is_original_audio = True
