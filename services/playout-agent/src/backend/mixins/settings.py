from PyQt6.QtCore import pyqtSlot, QTimer


class BackendSettingsMixin:
    """Mixin para gerenciar configurações e preferências do Backend."""

    @pyqtSlot('QVariant')
    def updateSettings(self, data):
        if hasattr(data, 'toVariant'): data = data.toVariant()
        if isinstance(data, dict):
            self.settings_service.save(data)
            if "themeName" in data:
                self._preview_theme = None
            self._apply_settings_runtime(data)
            self.settingsChanged.emit()

    @pyqtSlot(str)
    def setTheme(self, theme):
        """Altera temporariamente o tema em tempo de execução para preview na UI."""
        print(f"[Backend] Alterando tema temporariamente para preview: {theme}")
        self._preview_theme = theme
        self._sync_widgets_palette(theme)
        self.settingsChanged.emit()

    @pyqtSlot()
    def discardThemePreview(self):
        """Descarta o preview do tema, revertendo para o tema persistido."""
        if hasattr(self, '_preview_theme') and self._preview_theme is not None:
            print(f"[Backend] Descartando preview do tema. Revertendo para o salvo.")
            self._preview_theme = None
            saved_theme = self.settings_service.get("themeName", "obsidian")
            self._sync_widgets_palette(saved_theme)
            self.settingsChanged.emit()

    def _ensure_ms_duration(self, val):
        """Garante que o valor de duração esteja em milissegundos."""
        if val is None: return 0
        try:
            val = float(val)
            # Se for < 100, assumimos que está em segundos (ex: 1.5s -> 1500ms)
            # Se for >= 100, assumimos que já está em ms.
            return val * 1000 if val < 100 else val
        except (ValueError, TypeError):
            return 0

    def _apply_settings_runtime(self, data):
        if any(k in data for k in self._MIC_KEYS): self._apply_mic_settings()
        if "audioMode" in data: self.player.set_processing_mode(data["audioMode"])
        if "audioPreamp" in data: self.player.set_preamp(data["audioPreamp"])
        # Botão ALEATÓRIO: antes só gravava a chave; agora muda a ordem real da playlist (2=shuffle, 1=sequencial)
        if "shuffleEnabled" in data: self.playlist.set_playback_mode(2 if data["shuffleEnabled"] else 1)
        
        if "fadeInDuration" in data:
            ms = self._ensure_ms_duration(data["fadeInDuration"])
            self.player.set_fade_in_duration(ms)
            
        if "fadeOutDuration" in data:
            ms = self._ensure_ms_duration(data["fadeOutDuration"])
            self.player.set_fade_out_duration(ms)

        if "lowCutEnabled" in data: self.player.set_lowcut(data["lowCutEnabled"])

        if "weatherCity" in data: self.ai_service.weather.setCity(data["weatherCity"])

        if "deadAirProtection" in data and getattr(self, "dead_air", None):
            self.dead_air.enabled = bool(data["deadAirProtection"])

        if "deadAirSeconds" in data and getattr(self, "dead_air", None):
            secs = self._dead_air_seconds_setting()
            self.dead_air.alert_after_sec = secs
            self.dead_air.watchdog.silence_timeout_sec = secs

        if any(k in data for k in ("duckDepthDb", "duckAttackMs", "duckReleaseMs")):
            self._apply_ducking_settings()

        if "emergencyFolder" in data:
            from src.agent.dead_air import emergency_folder_status
            ok, msg = emergency_folder_status(data["emergencyFolder"])
            self.emergency_status = {"ok": ok, "message": msg}

        if "masterFolder" in data:
            self.explorerPath = data["masterFolder"]
            # Reinicia indexação SQLite na nova pasta mestra para atualizar buscas
            if hasattr(self, 'indexer') and self.indexer:
                self.indexer.stop_indexing()
                QTimer.singleShot(500, lambda: self.indexer.start_indexing(data["masterFolder"]))
        if "aiSpeechSpeed" in data: self.voice_engine.speechSpeed = data["aiSpeechSpeed"]
        
        # Sincroniza sub-módulos de IA em tempo real
        self.ai_service.update_runtime_settings(data)
        
        if "themeName" in data:
            self._sync_widgets_palette(data["themeName"])
            self.settingsChanged.emit()

    # ---- Microfones e FONE 1/2 ----
    _MIC_KEYS = ("mics", "micClean", "micGateDb", "prelisten2DeviceId", "prelistenTarget", "prelistenVolume", "prelisten2Volume")

    def _mic_list(self):
        mics = self.settings_service.get("mics", None)
        if not mics:   # migra o microfone único antigo
            mics = [{"name": self.settings_service.get("microphoneDevice", "") or "", "volume": 100, "enabled": True}]
        return list(mics)

    def _apply_mic_settings(self):
        s, eng = self.settings_service.get, getattr(self.player, "_audio_engine", None)
        if eng is None: return
        try: eng._prelisten2_device_id = int(s("prelisten2DeviceId", -1))
        except (TypeError, ValueError): eng._prelisten2_device_id = -1
        eng._prelisten_target = 2 if s("prelistenTarget", 1) == 2 else 1
        eng._prelisten_volume = int(s("prelistenVolume", 100) or 0)
        eng._prelisten2_volume = int(s("prelisten2Volume", 100) or 0)
        eng.set_mic_config({"mics": self._mic_list(), "clean": s("micClean", True), "gateDb": s("micGateDb", -45)})

    @pyqtSlot(result=list)
    def getMicConfig(self): return self._mic_list()

    @pyqtSlot(result=list)
    def getInputDeviceNames(self):
        eng = getattr(self.player, "_audio_engine", None)
        return [d["name"] for d in eng.get_input_devices()] if eng else []

    @pyqtSlot(result=list)
    def getMicLevels(self):
        eng = getattr(self.player, "_audio_engine", None)
        return eng.mic_levels() if eng else []

    @pyqtSlot(result=bool)
    def isMicSpeaking(self):
        eng = getattr(self.player, "_audio_engine", None)
        return bool(eng and eng.mic_speaking())

    @pyqtSlot(int)
    def setPrelistenDevice(self, i):
        self.player.set_prelisten_device(str(i))
        self.updateSettings({"prelistenDeviceId": i})

    @pyqtSlot(str)
    def setPlaylistOutputDevice(self, device_id):
        self.player.set_audio_output_device(device_id)
        self.updateSettings({"playlistOutputDevice": device_id})

    # ═══════════════════════════════════════════════════════
    # v7.0: API de Settings e Presets para Web/Socket
    # ═══════════════════════════════════════════════════════
    def getSettings(self):
        """Retorna todas as configurações com timestamps para sync."""
        return self.settings_service.get_sync_payload()

    def savePreset(self, name):
        """Salva as configs atuais como preset nomeado."""
        return self.settings_service.save_preset(name)

    def loadPreset(self, name):
        """Carrega e aplica um preset. Retorna os campos alterados."""
        result = self.settings_service.load_preset(name)
        if result:
            self._apply_settings_runtime(result)
            self.settingsChanged.emit()
        return result

    def listPresets(self):
        """Lista presets disponíveis."""
        return self.settings_service.list_presets()

    def deletePreset(self, name):
        """Remove um preset."""
        return self.settings_service.delete_preset(name)

    def _sync_widgets_palette(self, theme):
        """Sincroniza a paleta de cores das caixas de diálogo Qt com o tema ativo."""
        from PyQt6.QtWidgets import QApplication
        from PyQt6.QtGui import QPalette, QColor
        
        app = QApplication.instance()
        if not app:
            return
            
        palette = QPalette()
        if theme == "arctic": # Tema Claro (Arctic)
            palette.setColor(QPalette.ColorRole.Window, QColor("#f4f4f5"))
            palette.setColor(QPalette.ColorRole.WindowText, QColor("#1f2937"))
            palette.setColor(QPalette.ColorRole.Base, QColor("#ffffff"))
            palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#f3f4f6"))
            palette.setColor(QPalette.ColorRole.ToolTipBase, QColor("#ffffff"))
            palette.setColor(QPalette.ColorRole.ToolTipText, QColor("#1f2937"))
            palette.setColor(QPalette.ColorRole.Text, QColor("#1f2937"))
            palette.setColor(QPalette.ColorRole.Button, QColor("#f3f4f6"))
            palette.setColor(QPalette.ColorRole.ButtonText, QColor("#1f2937"))
            palette.setColor(QPalette.ColorRole.BrightText, QColor("#ef4444"))
            palette.setColor(QPalette.ColorRole.Link, QColor("#3b82f6"))
            palette.setColor(QPalette.ColorRole.Highlight, QColor("#3b82f6"))
            palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#ffffff"))
        else: # Temas Escuros (Obsidian, etc.)
            palette.setColor(QPalette.ColorRole.Window, QColor("#1e1e1e"))
            palette.setColor(QPalette.ColorRole.WindowText, QColor("#ffffff"))
            palette.setColor(QPalette.ColorRole.Base, QColor("#121212"))
            palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#1e1e1e"))
            palette.setColor(QPalette.ColorRole.ToolTipBase, QColor("#1e1e1e"))
            palette.setColor(QPalette.ColorRole.ToolTipText, QColor("#ffffff"))
            palette.setColor(QPalette.ColorRole.Text, QColor("#ffffff"))
            palette.setColor(QPalette.ColorRole.Button, QColor("#2d2d2d"))
            palette.setColor(QPalette.ColorRole.ButtonText, QColor("#ffffff"))
            palette.setColor(QPalette.ColorRole.BrightText, QColor("#ef4444"))
            palette.setColor(QPalette.ColorRole.Link, QColor("#00aaff"))
            palette.setColor(QPalette.ColorRole.Highlight, QColor("#00aaff"))
            palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#000000"))
            
        app.setPalette(palette)
