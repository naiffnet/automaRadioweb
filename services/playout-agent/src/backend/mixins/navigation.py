from PyQt6.QtCore import pyqtSlot

from src.backend.mixins.as_run import as_run_hook


class BackendNavigationMixin:
    """Mixin para slots de navegação (Playlist, Explorer, Histórico)."""

    @pyqtSlot(int)
    def playIndex(self, index, path_override=None):
        path = path_override if path_override else self.playlist.resolve_path(index)
        if not path: return

        # Registra hora real e a música sorteada (em pastas aleatórias/ranking) antes de notificar a UI
        if 0 <= index < len(self.playlist.items) and isinstance(self.playlist.items[index], dict):
            from datetime import datetime
            item = self.playlist.items[index]
            item["played_at_str"] = datetime.now().strftime("%H:%M:%S")
            if item.get("type") in ("random_folder", "ranking_slot") and not path.startswith("ai_task://"):
                item["resolved_path"] = path

        self.playlist.current_index = index
        
        self._playing_jingle = False
        
        # Para qualquer timer de carimbo ativo
        if hasattr(self, '_carimbo_timer') and self._carimbo_timer:
            try: self._carimbo_timer.stop()
            except: pass
            self._carimbo_timer = None

        if path.startswith("ai_task://"):
            if self.ai_service.process_manual_task(path, index): return
            
        # Determine category to apply or bypass fade
        category = 'musica'
        start_override = None
        if 0 <= index < len(self.playlist.items):
            item = self.playlist.items[index]
            if isinstance(item, dict):
                category = item.get('category', 'musica')
                # Início escolhido pelo operador na onda do deck: vale só para esta execução
                start_override = item.pop('startOffsetMs', None)
            elif hasattr(item, 'category'):
                category = item.category

        apply_fade = (category not in ['carimbo', 'vinheta'])

        if start_override:
            self._start_item(path, category, apply_fade, start_override_ms=start_override)
        else:
            self._start_item(path, category, apply_fade)
        self._segue_triggered = False
        self._fetch_elite_markers(path)
        self._update_info(path)

        # O próximo item é previsão/notícias? Gera a voz já, enquanto este toca (sem espera no ar)
        from PyQt6.QtCore import QTimer
        QTimer.singleShot(1500, lambda: getattr(getattr(self, "ai_service", None), "prepare_upcoming", lambda: None)())

        # Agenda o carimbo quando a regra pede (P2-6)
        if self.settings_service.get("carimbosEnabled", False):
            from datetime import datetime
            rule = self._imaging_rule("carimbos")
            rule.song_finished(category)  # counts songs started
            now = datetime.now()
            if rule.is_due(now, category):
                rule.played(now)
                offset = self.settings_service.get("carimbosOffset", 5)
                from PyQt6.QtCore import QTimer
                self._carimbo_timer = QTimer(self)
                self._carimbo_timer.setSingleShot(True)
                self._carimbo_timer.timeout.connect(self._play_carimbo)
                self._carimbo_timer.start(int(offset * 1000))

    @pyqtSlot(str)
    def addToPlaylist(self, path): self.categoryRequested.emit(path, "file", "")

    @pyqtSlot(int)
    def addRankingSlot(self, rank_position):
        """Adiciona um slot dinâmico de ranking à playlist (v38.0)."""
        title = f"🏆 Ranking #{rank_position}"
        item = {
            'path': f"ranking://{rank_position}",
            'type': 'ranking_slot',
            'title': title,
            'rank_position': rank_position
        }
        self.playlist._playlist.append(item)
        self.playlist.changed.emit()
        self._sync_playlist_model()

    @pyqtSlot(str, str)
    def addFolderToPlaylist(self, path, mode): self.categoryRequested.emit(path, "folder", mode)

    @pyqtSlot(str, str, int)
    @pyqtSlot(int, str)
    def addAiTask(self, *args):
        """Suporta (index, task_type) e (task_type, item_type, index)"""
        if len(args) == 2:
            index, task_type = args
            item_type = "manual"
        else:
            task_type, item_type, index = args

        path = f"ai_task://{task_type}"
        titles = {
            "weather": "Previsão do Tempo",
            "timecheck": "Hora Certa",
            "news": "Giro de Notícias",
            "history": "Fato Histórico",
            "whatsapp": "Mensagem do Ouvinte"
        }
        title = titles.get(task_type, task_type.capitalize())
        
        # Insere na playlist e sincroniza
        self.playlist.add(path, item_type="ai_task", title=title, index=index)
        self._sync_playlist_model()

    @pyqtSlot(int)
    def removeFromPlaylist(self, index): self.playlist.remove(index)

    @pyqtSlot(int, int)
    def moveInPlaylist(self, f, t): self.playlist.move(f, t)

    @pyqtSlot(str)
    def savePlaylistToFile(self, path): self.playlist.save_to_file(path)

    @pyqtSlot(str)
    def loadPlaylistFromFile(self, path):
        if self.playlist.load_from_file(path):
            self.settings_service.save({"lastPlaylist": path}) # Persiste para a próxima sessão
            self.playlistChanged.emit()
            self._sync_playlist_model()

    @pyqtSlot(result=list)
    def getPlaylist(self): return self.playlist.get_playlist_formatted(self.player, self.ai_service)

    @pyqtSlot(str, str, str, result=list)
    def listDir(self, path, query, mode):
        print(f"[Backend] listDir requested for path: {path}")
        master_folder = self.settings_service.get("masterFolder", "")
        # Nota: explorer.list_dir já é filtrado pelo explorer controller
        return self.explorer.list_dir(path, query, mode, indexer=self.indexer, master_folder=master_folder)

    @pyqtSlot(str, result=str)
    def getParentDir(self, path): return self.explorer.get_parent_dir(path)

    @pyqtSlot(result=list)
    def getHistory(self): return self.history.items

    @pyqtSlot()
    def clearHistory(self): self.history.clear()

    @pyqtSlot(str, result=str)
    def generateTTS(self, t): return self.voice_engine.synthesizeSync(t, "locutor1", "custom")

    # --- SLOTS DE CONTROLE GLOBAL (RESTAURADOS v30.1) ---
    @pyqtSlot()
    def play(self):
        # Starting from stop goes through playIndex (gain, cue-in, transitions); resume stays as is
        if not self.player.is_playing and not self.player.is_paused:
            idx = self.playlist.current_index
            if idx < 0 and len(self.playlist.items) > 0:
                idx = 0
            if idx >= 0:
                if getattr(self, "audio_engineer", None):
                    self.audio_engineer.is_playback_expected = True
                self.playIndex(idx)
                return
        self._audio_ctrl.play()

    @pyqtSlot()
    def pause(self):
        if hasattr(self, '_carimbo_timer') and self._carimbo_timer:
            try: self._carimbo_timer.stop()
            except: pass
            self._carimbo_timer = None
        self._audio_ctrl.pause()

    @pyqtSlot()
    def stop(self):
        if hasattr(self, '_carimbo_timer') and self._carimbo_timer:
            try: self._carimbo_timer.stop()
            except: pass
            self._carimbo_timer = None
        self._playing_jingle = False
        self._audio_ctrl.stop()
        as_run_hook(self, "_as_run_end", "main", "STOPPED")

    @pyqtSlot()
    def next(self):
        """Avança para a próxima música na playlist."""
        idx = self.playlist.get_next_index()
        if idx >= 0:
            self.playIndex(idx)
        else:
            print("[BackendNavigation] Fim da playlist ou erro ao obter próximo índice.")

    @pyqtSlot()
    def previous(self):
        """Volta para a música anterior na playlist."""
        idx = self.playlist.current_index - 1
        if idx >= 0:
            self.playIndex(idx)

    @pyqtSlot(int)
    def seek(self, pos): self._audio_ctrl.seek(pos)

    @pyqtSlot(int)
    def setVolume(self, val):
        safe_log(f"[BackendNav] setVolume called with: {val}")
        self._audio_ctrl.set_volume(val)
