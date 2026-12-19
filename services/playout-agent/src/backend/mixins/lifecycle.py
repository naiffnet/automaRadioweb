import os

from PyQt6.QtCore import QTimer, pyqtSlot

from src.utils.audio_utils import safe_log


class BackendLifecycleMixin:
    """Mixin para gerenciar o ciclo de vida e inicialização do Backend."""

    def _setup_modules(self):
        """Configura e registra os módulos do sistema (Modular v4.0)."""
        if getattr(self, "_initialized", False):
            return
        self._initialized = True
        
        from src.modules.ai_voice.module import AIVoiceModule
        from src.modules.news.module import NewsModule

        # 1. Registra Módulo News
        self.news_module = NewsModule()
        self._context.register_module(self.news_module)

        # 2. Registra Módulo AI Voice
        self.ai_voice_module = AIVoiceModule()
        self._context.register_module(self.ai_voice_module)

        # 3. Instancia e Registra Módulo Scheduler
        from src.modules.scheduler.module import SchedulerModule
        self.scheduler = SchedulerModule(parent=self)
        self._context.register_module(self.scheduler)

        # Inicializa todos os módulos registrados
        self._context.initialize_all()

        # Atribui referências de cache após inicialização dos módulos
        self.news_cache = self.news_module.cache_service

    def _setup_connections(self):
        """Configura as conexões de sinais entre serviços e controllers."""
        self.player.stateChanged.connect(self.playerStateChanged.emit)
        self.player.positionChanged.connect(self.playPositionChanged.emit)
        self._audio_ctrl.currentTrackChanged.connect(self._update_info)
        self.player.trackEnded.connect(self._on_track_ended)
        self.player.overlayEnded.connect(self._on_overlay_ended)
        self.player.cartridgeEnded.connect(self._on_cartridge_ended)
        self.player.prelistenEnded.connect(self.prelistenEnded.emit)
        self._audio_ctrl.prelistenStarted.connect(self.prelistenStarted.emit)
        self.player.ttsAuxEnded.connect(self._on_news_tts_ended)
        self.player.bedAuxEnded.connect(self.player.stop_bed_aux)
        self.playlist.changed.connect(self._on_playlist_changed)
        # Mede o volume das próximas faixas sempre que a fila muda
        self.playlist.changed.connect(self.prepare_upcoming_loudness)
        self.cartridge.changed.connect(self.cartridgeChanged.emit)
        self.history.changed.connect(self.historyChanged.emit)
        self.ai_service.announcementReady.connect(self._on_announcement_ready)
        # Decks atualizam o aviso "gerando a voz" quando a geração começa/termina
        self.ai_service.preparingChanged.connect(self.playlistChanged.emit)
        self.bed_manager.bedsChanged.connect(self.bedsChanged.emit)

        # Sinais do Módulo News
        self.news_module.newsUpdated.connect(self.newsUpdated.emit)
        self.news_module.updateStarted.connect(self._on_news_update_started)
        self.news_module.updateFinished.connect(self._on_news_update_finished)
        self.voice_engine.synthesisComplete.connect(self._on_voice_synthesis_complete)

        # Sincronização de Identidade e Clima com Perfil da Estação
        self.station_service.profileChanged.connect(self._sync_station_identity)
        self.station_service.profileChanged.connect(self._sync_weather_city)
        self.station_service.profileChanged.connect(self._sync_audio_output)

        # Monitoramento de Overlay
        self._overlay_timer = QTimer(self)
        self._overlay_timer.timeout.connect(self._update_overlay_progress)
        self.player.overlayEnded.connect(self._on_overlay_ended)
        self.player.positionChanged.connect(self._check_intelligent_segue)
        self.player.overlayStarted.connect(self._apply_auto_ducking)

        # Engenharia de Áudio Profissional
        self.audio_engineer.deadAirDetected.connect(self._handle_dead_air)
        self._setup_dead_air_supervisor()
        self._setup_resume_tracking()
        # P4-1: as-run ledger of everything that goes on air (+ offline queue to the API)
        self._setup_as_run()
        self._setup_timing()  # P3-1/P3-2: daily log + fixed-time clock
        # P2-3/P2-5: deck gains reach the internal encoder mixer; ramped ducking
        self.player.set_deck_gain_sink(self.streaming_service.set_port_gains)
        self._apply_ducking_settings()
        
        # Streaming Interno (Mixer Virtual)
        self.streaming_service.internalStreamingRequested.connect(self.player.set_internal_streaming)
        # P1-6: now playing for listeners (stream metadata + data/nowplaying.json)
        self.currentTrackChanged.connect(self._publish_now_playing)
        # P2-1: tracks in the playlist are analysed (LUFS/cues) before the rest of the library
        self.playlistChanged.connect(self._prioritise_playlist_analysis)

    def _prioritise_playlist_analysis(self):
        try:
            paths = [i.get("path", "") for i in self.playlist.items if isinstance(i, dict) and i.get("type", "file") == "file"]
            self.indexer.request_analysis(paths)
        except Exception as e:
            safe_log(f"[Backend] prioridade de análise: {e}")

    def _setup_resume_tracking(self):
        """P1-9: records what is on air every 5 s (data/resume_state.json)."""
        self._resume_timer = QTimer(self)
        self._resume_timer.setInterval(5000)
        self._resume_timer.timeout.connect(self._save_resume_state)
        self._resume_timer.start()
        self._last_saved_index = None

    def _save_resume_state(self):
        from src.utils.resume_state import save_state
        try:
            playing = bool(self.player.is_playing)
            index = self.playlist.current_index
            save_state(self.settings_service.get("lastPlaylist", ""), index, self.player.position, playing)
            if playing and index != self._last_saved_index and index >= 0:
                self._last_saved_index = index
                self.settings_service.save({"lastTrackIndex": index})  # was never persisted before
        except Exception as e:
            safe_log(f"[Backend] resume_state: {e}")

    def _publish_now_playing(self):
        try:
            self.streaming_service.update_now_playing(
                self.currentArtist, self.currentTrack, getattr(self, "duration", 0) or 0,
                getattr(self, "nextTrackName", "") or "", self.stationName,
            )
        except Exception as e:
            safe_log(f"[Backend] now playing: {e}")

    def _apply_initial_settings(self):
        """Aplica as configurações iniciais salvas."""
        s = self.settings_service
        self.player.set_processing_mode(s.get("audioMode", "auto"))
        self.player.set_preamp(s.get("audioPreamp", 0.0))
        self.playlist.set_playback_mode(2 if s.get("shuffleEnabled", False) else 1)  # botão ALEATÓRIO
        self.player.set_manual_eq_bands(s.get("eqBands", [0.0]*16))
        dev = s.get("playlistOutputDevice", "")
        if dev: self.player.set_audio_output_device(dev)
        # Fone de pré-escuta salvo (antes não era aplicado no boot)
        self.player.set_prelisten_device(str(s.get("prelistenDeviceId", -1)))
        # FONE 2 e microfones (vários, tratados)
        if hasattr(self, "_apply_mic_settings"): self._apply_mic_settings()

        # Transições Suaves (Precision Fading v37.0)
        self.player.set_fade_in_duration(self._ensure_ms_duration(s.get("fadeInDuration", 0.0)))
        self.player.set_fade_out_duration(self._ensure_ms_duration(s.get("fadeOutDuration", 0.0)))

        # Processamento Broadcast
        self.player.set_lowcut(s.get("lowCutEnabled", False))

        # Configura cidade para previsão do tempo priorizando o cadastro da rádio (v24.0)
        profile_city = self.station_service.profile.get("endereco", {}).get("cidade", "")
        profile_uf = self.station_service.profile.get("endereco", {}).get("estado", "")
        if profile_uf:  # notícias regionais (G1 da UF + Google News da cidade) usam a UF do cadastro
            self.settings_service._settings["userState"] = profile_uf
        if profile_city:
            self.settings_service._settings["weatherCity"] = profile_city
            self.weather_forecast.setCity(profile_city)
            safe_log(f"[Backend] Inicialização do Clima sincronizada com o Cadastro da Rádio: {profile_city}")
        else:
            city = s.get("weatherCity", "São Paulo")
            if city: self.weather_forecast.setCity(city)

        # Configura Captura Web e Microfone Globais
        cap = s.get("streamingCaptureDevice", "")
        if cap: safe_log(f"[Backend] Captura Web inicializada: {cap}")

        mic = s.get("microphoneDevice", "")
        if mic: 
            self.player.set_microphone_device(mic)
            safe_log(f"[Backend] Microfone inicializado: {mic}")

        # Configura velocidade da voz
        speed = s.get("aiSpeechSpeed", 1.0)
        self.voice_engine.speechSpeed = speed

    @pyqtSlot()
    def initialize(self):
        """Inicialização pesada executada de forma diferida pela UI."""
        def step(progress, func=None):
            self._init_progress = progress
            self.initProgressChanged.emit()
            if func:
                func()

        def ensure_volume():
            """Garante volume em 100% após player estar pronto."""
            self.player.set_volume(100)
            safe_log("[Backend] 🔊 Volume inicializado em 100%")

        # Sequência de carregamento com progresso real
        QTimer.singleShot(100, lambda: step(20, self.ai_service.start))
        QTimer.singleShot(400, lambda: step(50, self.scheduler.start))
        QTimer.singleShot(800, lambda: step(80))
        QTimer.singleShot(1200, lambda: step(100))

        # Inicializa volume com delay para garantir que player está pronto
        QTimer.singleShot(1500, ensure_volume)

        if self._explorer_path:
            QTimer.singleShot(1000, lambda: self.indexer.start_indexing(self._explorer_path))

    @pyqtSlot()
    def handleStartup(self):
        """Ponto de entrada chamado pela UI após a splash screen sumir."""
        safe_log("[Backend] 🚀 Sistema pronto para operação.")
        
        # Lógica de Carga Automática v23.0
        s = self.settings_service
        mode = s.get("startupMode", "resume")
        path = ""
        
        if mode == "resume":
            path = s.get("lastPlaylist", "")
        elif mode == "default":
            path = s.get("defaultPlaylist", "")
            
        if path and os.path.exists(path):
            safe_log(f"[Backend] 📦 Carregando playlist automática: {os.path.basename(path)}")
            
            def deferred_play():
                from src.utils.resume_state import load_state, resume_point
                self.loadPlaylistFromFile(path)

                # P1-9: after a crash, continue the same item at the same point
                point = resume_point(load_state(), path, len(self.playlist.items)) if mode == "resume" else None
                if point:
                    idx, pos = point
                    safe_log(f"[Backend] ♻️ Retomando após queda: índice {idx}, {pos // 1000}s")
                    QTimer.singleShot(1000, lambda: self.playIndex(idx))
                    QTimer.singleShot(2500, lambda: self.seek(pos))
                    return

                # Inicia reprodução v24.0
                idx = s.get("lastTrackIndex", 0) if mode == "resume" else 0
                if 0 <= idx < len(self.playlist.items):
                    safe_log(f"[Backend] ▶️ Iniciando reprodução automática no índice {idx}")
                    QTimer.singleShot(1000, lambda: self.playIndex(idx))
            
            # Usa QTimer para não travar a transição da splash
            QTimer.singleShot(500, deferred_play)
        else:
            safe_log("[Backend] Nenhuma playlist automática para carregar ou arquivo inexistente.")

    def _sync_station_identity(self):
        """Sincroniza o logo e nome do Cadastro (oficial) com o Settings."""
        try:
            profile = self.station_service.profile
            identidade = profile.get("identidade", {})
            empresa = profile.get("empresa", {})

            logo = identidade.get("logo_principal", "")
            nome = empresa.get("nome_fantasia", "")

            needs_save = False
            current_logo = self.settings_service.get("stationLogo", "")
            current_name = self.settings_service.get("stationName", "")

            if logo and logo != current_logo:
                self.settings_service._settings["stationLogo"] = logo
                needs_save = True

            if nome and nome != current_name:
                self.settings_service._settings["stationName"] = nome
                needs_save = True

            if needs_save:
                self.settings_service.save()
                self.settingsChanged.emit()
                safe_log(f"[Backend] Identidade Visual Sincronizada: {nome} (Logo: {os.path.basename(logo)})")

        except Exception as e:
            safe_log(f"[Backend] Erro ao sincronizar identidade: {e}")

    def _sync_weather_city(self):
        """Sincroniza a cidade e estado do clima com o endereço da rádio."""
        try:
            profile = self.station_service.profile
            endereco = profile.get("endereco", {})
            city = endereco.get("cidade", "")
            state = endereco.get("estado", "")

            needs_save = False

            if city and city != self.settings_service.get("weatherCity", ""):
                self.settings_service._settings["weatherCity"] = city
                self.ai_service.weather.setCity(city)
                needs_save = True

            if state and state != self.settings_service.get("userState", ""):
                self.settings_service._settings["userState"] = state
                needs_save = True

            if needs_save:
                self.settings_service.save()
                self.settingsChanged.emit()
                safe_log(f"[Backend] Localidade Sincronizada: {city} - {state}")

        except Exception as e:
            safe_log(f"[Backend] Erro ao sincronizar localidade: {e}")

    def _sync_audio_output(self):
        """Sincroniza a saída de áudio e microfone priorizando o perfil, com fallback global."""
        try:
            profile = self.station_service.profile
            streaming = profile.get("streaming", {})
            
            # 1. Saída de Áudio Principal
            out_dev = streaming.get("dispositivo_reproducao")
            if not out_dev:
                out_dev = self.settings_service.get("playlistOutputDevice", "")
            
            if out_dev:
                safe_log(f"[Backend] Sincronizando Saída: {out_dev}")
                self.player.set_audio_output_device(out_dev)
                
            # 2. Microfone
            mic_dev = streaming.get("dispositivo_microfone")
            if not mic_dev:
                mic_dev = self.settings_service.get("microphoneDevice", "")
                
            if mic_dev:
                safe_log(f"[Backend] Sincronizando Microfone: {mic_dev}")
                self.player.set_microphone_device(mic_dev)
                
        except Exception as e:
            safe_log(f"[Backend] Erro ao sincronizar hardware de áudio: {e}")
