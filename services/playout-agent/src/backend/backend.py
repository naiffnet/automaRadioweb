"""
=====================================================================
NOME DO MÓDULO: Backend - Agregador Principal (Modular v5.0)
DESCRIÇÃO: Orquestrador central que une a UI (QML) aos serviços internos.
RESPONSABILIDADE: Definir sinais QML e herdar lógica de Mixins.
MANUTENÇÃO: Este documento deve ser mantido abaixo de 600 linhas.
=====================================================================
"""

import os
from PyQt6.QtCore import QObject, QThread, QTimer, pyqtProperty, pyqtSignal, pyqtSlot

from src.utils.audio_utils import safe_log

# Mixins especializados
from .mixins import (
    BackendAsRunMixin,
    BackendAudioHelpersMixin,
    BackendBootstrapMixin,
    BackendDecksMixin,
    BackendDialogsMixin,
    BackendHandlersMixin,
    BackendLifecycleMixin,
    BackendLoudnessPrepMixin,
    BackendNavigationMixin,
    BackendNewsMixin,
    BackendOverlayMixin,
    BackendPlaylistInsertMixin,
    BackendSettingsMixin,
    BackendTimingMixin,
)


class Backend(
    QObject,
    BackendBootstrapMixin,
    BackendLifecycleMixin, BackendHandlersMixin,
    BackendAudioHelpersMixin, BackendNewsMixin,
    BackendOverlayMixin, BackendSettingsMixin,
    BackendNavigationMixin, BackendDialogsMixin,
    BackendAsRunMixin, BackendTimingMixin, BackendDecksMixin,
    BackendPlaylistInsertMixin, BackendLoudnessPrepMixin,
):
    """
    Agregador Modular (v5.0).
    Lógica distribuída em Mixins e Controladores.
    """

    # Sinais Globais QML
    playlistChanged = pyqtSignal()
    playerStateChanged = pyqtSignal()
    currentTrackChanged = pyqtSignal()
    playPositionChanged = pyqtSignal()
    historyChanged = pyqtSignal()
    cartridgeChanged = pyqtSignal()
    settingsChanged = pyqtSignal()
    rankingChanged = pyqtSignal()
    explorerPathChanged = pyqtSignal()
    prelistenStarted = pyqtSignal(str)
    prelistenEnded = pyqtSignal()
    eventsChanged = pyqtSignal()
    controlsLockedChanged = pyqtSignal(bool)
    newsUpdatingChanged = pyqtSignal(bool)
    initProgressChanged = pyqtSignal()
    aiSpeechSpeedChanged = pyqtSignal(float)
    aiSpeechPitchChanged = pyqtSignal(float)
    locutorModeChanged = pyqtSignal(bool)
    weatherCityChanged = pyqtSignal(str)
    overlayTrackFinished = pyqtSignal()
    overlayProgress = pyqtSignal(float)
    overlayDuration = pyqtSignal(int)
    overlayElapsed = pyqtSignal(int)
    overlayTTSReady = pyqtSignal(str, str)
    overlayRequested = pyqtSignal(str, list, str)
    bedsChanged = pyqtSignal()
    newsUpdated = pyqtSignal()
    cartridgeActiveIndexChanged = pyqtSignal(int)
    cartridgeProgressChanged = pyqtSignal(float)
    inputDevicesChanged = pyqtSignal()
    outputDevicesChanged = pyqtSignal()
    streamingErrorChanged = pyqtSignal(str)
    eventFileSelected = pyqtSignal(str)
    logoFileSelected = pyqtSignal(str)
    masterFolderSelected = pyqtSignal(str)
    categoryRequested = pyqtSignal(str, str, str) # path, type, mode
    # Dead-air supervision: state in {alert, skip, emergency, emergency_unavailable, recovered, blind}
    deadAirStateChanged = pyqtSignal(str, int)
    # Playout automation mode: AUTO | ASSIST | MANUAL (P3-3)
    playoutModeChanged = pyqtSignal(str)
    # Parar após o item atual (Pro 2 toolbar)
    stopAfterCurrentChanged = pyqtSignal(bool)
    # Runs a callable on the Qt thread that owns the Backend (queued when emitted elsewhere).
    _guiCall = pyqtSignal(object)

    def __init__(self, parent=None):
        """
        Inicializa o Backend em fases ordenadas via BackendBootstrapMixin.

        Fases:
            1-6: Instanciação de serviços (via _bootstrap)
            7:   Conexões de sinais (via _bootstrap_signal_connections)
            8-9: Configurações e conexões QML (via Mixins de Lifecycle)
        """
        super().__init__(parent)
        self._guiCall.connect(self._exec_gui_call)

        # Fases 1-6: serviços, módulos, controllers, estado e timers
        self._bootstrap()

        # Fase 7: Conexões entre sinais dos serviços e o Backend
        self._bootstrap_signal_connections()

        # Fases 8-9: Configurações iniciais e conexões da UI
        self._setup_connections()
        self._apply_initial_settings()

    # --- PROPRIEDADES QML (GETTERS) ---
    @pyqtProperty(int, notify=initProgressChanged)
    def initProgress(self): return self._init_progress

    @pyqtProperty(str, notify=currentTrackChanged)
    def currentTrack(self): return self._current_track
    
    @pyqtProperty(str, notify=currentTrackChanged)
    def currentTrackPath(self):
        item = self.playlist.current_path
        if not item:
            return ""
        if item.get('type') == 'file':
            return item.get('path', '')
        return item.get('resolved_path', '')

    @pyqtProperty(str, notify=currentTrackChanged)
    def currentArtist(self): return self._current_artist

    @pyqtProperty(bool, notify=playerStateChanged)
    def isPlaying(self): return self.player.is_playing

    @pyqtProperty(bool, notify=playerStateChanged)
    def isPaused(self): return self.player.is_paused

    @pyqtProperty(int, notify=playPositionChanged)
    def playPosition(self): return self.player.position

    @pyqtProperty(int, notify=playPositionChanged)
    def duration(self): return self.player.duration

    @pyqtProperty(int, notify=playerStateChanged)
    def volume(self): return self.player.volume
    @volume.setter
    def volume(self, v): self.setVolume(v)

    @pyqtProperty(int, notify=currentTrackChanged)
    def currentIndex(self): return self.playlist.current_index

    @pyqtProperty('QVariant', notify=settingsChanged)
    def settings(self): return self.settings_service.all_settings

    @pyqtProperty(str, notify=explorerPathChanged)
    def explorerPath(self): return self._explorer_path
    @explorerPath.setter
    def explorerPath(self, p): self._explorer_path = p; self.explorerPathChanged.emit()

    @pyqtProperty(QObject, constant=True)
    def weather_forecast(self): return self.ai_service.weather

    @pyqtProperty(str, notify=settingsChanged)
    def themeName(self):
        if hasattr(self, '_preview_theme') and self._preview_theme is not None:
            return self._preview_theme
        return self.settings_service.get("themeName", "obsidian")

    @pyqtProperty(str, notify=settingsChanged)
    def stationName(self):
        return self.station_service.get_streaming_metadata().get('station_name', 'MediaPlayout')

    @pyqtProperty('QVariant', notify=playlistChanged)
    def playlistModel(self): return self.playlist_model

    @pyqtProperty(bool, notify=newsUpdatingChanged)
    def newsUpdating(self): return self._news_updating

    @pyqtProperty(QObject, constant=True)
    def stationService(self): return self.station_service

    @pyqtProperty(int, notify=cartridgeActiveIndexChanged)
    def cartridgeActiveIndex(self):
        return self._cartridge_ctrl.active_index

    @pyqtProperty(float, notify=cartridgeProgressChanged)
    def cartridgeProgress(self):
        return self._cartridge_ctrl.progress

    @pyqtProperty(QObject, constant=True)
    def audioEngineer(self): return self.audio_engineer

    @pyqtProperty(QObject, constant=True)
    def rankingService(self): return self.ranking

    @pyqtProperty(QObject, constant=True)
    def networkService(self): return self.network_service

    @pyqtProperty(QObject, constant=True)
    def streamingService(self): return self.streaming_service

    @pyqtProperty(QObject, constant=True)
    def userService(self): return self.user_service

    @pyqtProperty(QObject, constant=True)
    def syncService(self): return self.sync_service

    @pyqtProperty(str, notify=streamingErrorChanged)
    def streamingError(self):
        """Retorna o último erro de streaming diretamente."""
        return self.streaming_service.lastError

    @pyqtProperty(list, notify=inputDevicesChanged)
    def inputDevices(self):
        """Atalho direto para os dispositivos de entrada do motor de áudio."""
        return self.player.inputDevices

    @pyqtSlot("QVariant")
    def connectStreamWithGlobalHardware(self, profile_config):
        """Inicia o streaming priorizando o hardware do perfil, com fallback global."""
        # Converte QJSValue/QVariant para dict real
        config = profile_config
        if hasattr(profile_config, 'toVariant'):
            config = profile_config.toVariant()
        
        # 1. Fallback para Captura Web
        if not config.get('dispositivo_audio'):
            config['dispositivo_audio'] = self.settings_service.get("streamingCaptureDevice", "")
            
        # 2. Fallback para Microfone
        if not config.get('dispositivo_microfone'):
            config['dispositivo_microfone'] = self.settings_service.get("microphoneDevice", "")
        
        self.streaming_service.connect_stream(config)

    @pyqtProperty(str, notify=currentTrackChanged)
    def nextTrackName(self):
        idx = self.playlist.get_next_index()
        if 0 <= idx < len(self.playlist.items):
            return self.playlist.items[idx].get('title', '...')
        return "..."

    @pyqtProperty(bool, notify=locutorModeChanged)
    def isLocutorMode(self): return self._is_locutor_mode
    @isLocutorMode.setter
    def isLocutorMode(self, v):
        if self._is_locutor_mode != v:
            self._is_locutor_mode = v
            self.locutorModeChanged.emit(v)
            self.player.set_microphone_enabled(v)  # microfones tratados vão para a saída principal
            self._duck_follow(v)                   # música abaixa só enquanto o locutor fala

    def _duck_follow(self, on):
        from PyQt6.QtCore import QTimer
        if not hasattr(self, "_duck_timer"):
            self._duck_timer = QTimer(self); self._duck_timer.setInterval(100)
            self._duck_timer.timeout.connect(self._duck_tick)
        self._ducked = None
        if on: self._duck_timer.start(); self._duck_tick()
        else: self._duck_timer.stop(); self._set_duck(False)

    def _duck_tick(self):
        eng = getattr(self.player, "_audio_engine", None)
        # Sem mixer (nenhum microfone abriu): mantém o comportamento antigo, música abaixada o tempo todo
        self._set_duck(eng.mic_speaking() if eng is not None and getattr(eng, "mic_mixer", None) else True)

    def _set_duck(self, v):
        if v == getattr(self, "_ducked", None): return
        self._ducked = v
        self.player.set_ducking(v)
        if getattr(self, 'streaming_service', None):
            self.streaming_service.set_ducking_active(v)

    @pyqtSlot(bool)
    def setLocutorMode(self, v):
        self.isLocutorMode = v

    @pyqtSlot()
    def toggleLocutorMode(self):
        self.isLocutorMode = not self.isLocutorMode

    # --- PROPRIEDADES DE CONFIGURAÇÃO (QML) ---
    @pyqtProperty(bool, notify=settingsChanged)
    def aiEnabled(self): return self.settings_service.get("aiEnabled", True)
    @pyqtProperty(bool, notify=settingsChanged)
    def songAnnouncerEnabled(self): return self.settings_service.get("songAnnouncerEnabled", True)
    @pyqtProperty(bool, notify=settingsChanged)
    def newsHourEnabled(self): return self.settings_service.get("newsHourEnabled", True)
    @pyqtProperty(bool, notify=settingsChanged)
    def weatherEnabled(self): return self.settings_service.get("weatherEnabled", True)
    @pyqtProperty(int, notify=settingsChanged)
    def prelistenDeviceId(self): return self.settings_service.get("prelistenDeviceId", -1)
    @pyqtProperty(bool, notify=settingsChanged)
    def vinhetasEnabled(self): return self.settings_service.get("vinhetasEnabled", False)
    @pyqtProperty(str, notify=settingsChanged)
    def vinhetasPath(self): return self.settings_service.get("vinhetasPath", "")
    @pyqtProperty(bool, notify=settingsChanged)
    def carimbosEnabled(self): return self.settings_service.get("carimbosEnabled", False)
    @pyqtProperty(str, notify=settingsChanged)
    def carimbosPath(self): return self.settings_service.get("carimbosPath", "")
    @pyqtProperty(int, notify=settingsChanged)
    def carimbosOffset(self):
        try: return int(self.settings_service.get("carimbosOffset", 5))
        except: return 5
    @pyqtProperty(bool, notify=controlsLockedChanged)
    def controlsLocked(self): return self._controls_locked

    @pyqtSlot(bool)
    def set_controls_lock(self, locked):
        """Locks operator controls during a scheduled event (released at track end, handlers.py).

        Thread-safe: the scheduler calls this from its worker thread, so the state
        change is marshalled to the Qt thread that owns this object.
        """
        locked = bool(locked)

        def apply():
            if self._controls_locked != locked:
                self._controls_locked = locked
                self.controlsLockedChanged.emit(locked)

        self.run_on_gui_thread(apply)

    def execute_tts_event(self, text, wait=False, category="locutor"):
        """Speaks ``text`` on the overlay player (scheduler 'tts' events).

        Synthesis is blocking, so it runs on the caller's (scheduler) thread;
        playback is queued to the Qt thread. Returns the audio path or "" on failure,
        and never plays anything when synthesis fails (no fake audio on air).
        """
        if not text or not str(text).strip():
            return ""
        voice_id = self.settings_service.get("newsVoice", "locutor4") if category == "noticias" else "locutor1"
        path = self.voice_engine.synthesizeSync(str(text), voice_id, category, False, 0.0, 0.0)
        if not path:
            safe_log(f"[Backend] TTS do evento falhou; nada foi tocado: {str(text)[:60]}")
            return ""
        as_run_category = "noticias" if category == "noticias" else "locucao"
        self.run_on_gui_thread(lambda: self.playOverlayFile(path, as_run_category))
        return path

    def run_on_gui_thread(self, fn):
        """Calls `fn` now if already on the Backend's thread, else queues it there."""
        if QThread.currentThread() is self.thread():
            fn()
        else:
            self._guiCall.emit(fn)

    def _exec_gui_call(self, fn):
        try:
            fn()
        except Exception as exc:
            safe_log(f"[Backend] Erro em chamada na thread da GUI: {exc}")

    # --- SLOTS DE IA & SERVICES ---
    @pyqtSlot(str, result=str)
    def generateTTS(self, t): return self.voice_engine.synthesizeSync(t, "locutor1", "custom")

    @pyqtSlot(result=list)
    def getEvents(self): return self.scheduler.events

    @pyqtSlot(result=list)
    def getCartridges(self): return self.cartridge.get_slots_info()

    @pyqtSlot(result=list)
    def getAiVoices(self): return self.voice_engine.getVoices()

    @pyqtSlot(result=list)
    def getAudioDevices(self): 
        """Retorna lista de dispositivos formatada para ComboBox QML."""
        return self.player.get_audio_devices()

    # Cartucheira (P2-7: páginas, 4 simultâneos, hook)
    @pyqtSlot(int)
    def playSlot(self, i):
        self._cartridge_ctrl.play_slot(i)
        self._as_run_cartridge_started(i)
        if self._cartridge_ctrl.active_index != -1:
            import time
            self._cartridge_started_at = time.monotonic()
            if hasattr(self, "_overlay_timer") and self._overlay_timer:
                self._overlay_timer.start(100)
    @pyqtSlot(int)
    def stopSlot(self, i):
        self._cartridge_ctrl.stop_slot(i)
        if self._cartridge_ctrl.active_index == -1:
            self._cartridge_ctrl.set_progress(0.0)
            if hasattr(self, "_overlay_timer") and self._overlay_timer:
                self._overlay_timer.stop()
    @pyqtSlot(int)
    def clearSlot(self, i): self._cartridge_ctrl.clear_slot(i)
    @pyqtSlot(int, str)
    def loadSlot(self, i, p): self._cartridge_ctrl.load_slot(i, p)
    @pyqtSlot(int, str)
    def setSlotColor(self, i, c): self._cartridge_ctrl.set_slot_color(i, c)
    @pyqtSlot(int)
    def setCartridgePage(self, page): self._cartridge_ctrl.set_page(page)
    @pyqtSlot(bool)
    def setCartridgeHookMode(self, enabled): self._cartridge_ctrl.set_hook_mode(enabled)
    @pyqtSlot(result=int)
    def getCartridgePage(self): return self._cartridge_ctrl.current_page
    @pyqtSlot(result=int)
    def getCartridgePageCount(self): return self._cartridge_ctrl.page_count
    @pyqtSlot(result=bool)
    def getCartridgeHookMode(self): return self._cartridge_ctrl.hook_mode
    @pyqtSlot(result=list)
    def getCartridgePageNames(self):
        return getattr(self.cartridge, "page_names", [f"Página {i+1}" for i in range(5)])

    # ── UI-4: Biblioteca por categoria e busca ───────────────────────────────
    @pyqtSlot(result=list)
    def getLibraryCategories(self):
        base = ["Todas", "MPB", "Sertanejo", "Forró", "Samba", "Gospel", "Vinhetas", "Comerciais", "Locuções", "Efeitos"]
        try:
            import sqlite3
            with sqlite3.connect(self.indexer.db_path) as conn:
                rows = conn.execute(
                    "SELECT DISTINCT genre FROM media WHERE genre IS NOT NULL AND TRIM(genre) != '' LIMIT 20"
                ).fetchall()
                for (g,) in rows:
                    if g and g not in base:
                        base.append(g)
        except Exception:
            pass
        return base

    @staticmethod
    def _format_played_ago(dt_iso: str) -> str:
        from datetime import datetime, timezone
        if not dt_iso:
            return "—"
        try:
            dt = datetime.fromisoformat(dt_iso.replace("Z", "+00:00"))
            now = datetime.now(dt.tzinfo) if dt.tzinfo else datetime.now()
            diff = max(0.0, (now - dt).total_seconds())
            if diff < 60:
                return "agora"
            if diff < 3600:
                return f"{int(diff // 60)} min"
            if diff < 86400:
                return f"{int(diff // 3600)} h"
            days = int(diff // 86400)
            return "1 dia" if days == 1 else f"{days} dias"
        except Exception:
            return "—"

    def _build_last_played_lookup(self) -> dict:
        """Mapa normalizado (path ou título) -> ISO da última execução (as_run_ledger + history)."""
        import sqlite3
        lookup = {}
        # 1. Ledger SQLite As-Run
        ledger_path = os.path.join("data", "as_run_ledger.db")
        if os.path.exists(ledger_path):
            try:
                with sqlite3.connect(ledger_path) as conn:
                    for tid, title, ts in conn.execute(
                        "SELECT track_id, title, MAX(started_at) FROM as_run_logs GROUP BY track_id, title"
                    ).fetchall():
                        if ts:
                            if tid:
                                lookup[os.path.normpath(str(tid)).lower()] = ts
                            if title:
                                lookup[str(title).strip().lower()] = ts
            except Exception:
                pass
        # 2. Histórico em memória (HistoryService)
        hist = getattr(self, "history", None)
        if hist and hasattr(hist, "items"):
            for h in hist.items or []:
                ts = h.get("timestamp") or h.get("time") or ""
                title = str(h.get("title") or "").strip().lower()
                if title and ts and title not in lookup:
                    lookup[title] = ts
        return lookup

    @pyqtSlot(str, str, result=list)
    def searchLibraryByCategory(self, category: str = "Todas", query: str = ""):
        """Busca faixas no índice local filtrando por categoria/gênero e texto (UI-4)."""
        import sqlite3
        cat = str(category or "Todas").strip()
        q = str(query or "").strip()
        clauses = []
        params = []
        if cat and cat.lower() != "todas":
            clauses.append("(LOWER(COALESCE(category,'')) LIKE ? OR LOWER(COALESCE(genre,'')) LIKE ? OR LOWER(path) LIKE ?)")
            like_cat = f"%{cat.lower()}%"
            params.extend([like_cat, like_cat, like_cat])
        if q:
            clauses.append("(LOWER(COALESCE(title,'')) LIKE ? OR LOWER(COALESCE(artist,'')) LIKE ? OR LOWER(COALESCE(filename,'')) LIKE ?)")
            like_q = f"%{q.lower()}%"
            params.extend([like_q, like_q, like_q])
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = f"SELECT path, filename, title, artist, duration, COALESCE(category, 'MUSIC') FROM media {where} ORDER BY artist ASC, title ASC LIMIT 200"
        played_map = self._build_last_played_lookup()
        results = []
        try:
            with sqlite3.connect(self.indexer.db_path) as conn:
                for path, filename, title, artist, duration, cat_val in conn.execute(sql, params).fetchall():
                    clean_title = title or os.path.splitext(filename or "")[0]
                    clean_artist = artist or ""
                    if not clean_artist and " - " in clean_title:
                        parts = clean_title.split(" - ", 1)
                        clean_artist, clean_title = parts[0].strip(), parts[1].strip()
                    ts = (
                        played_map.get(os.path.normpath(path or "").lower())
                        or played_map.get(clean_title.strip().lower())
                        or ""
                    )
                    results.append({
                        "path": path or "",
                        "title": clean_title,
                        "artist": clean_artist or "—",
                        "duration": duration if (duration and duration != "--:--") else "—",
                        "category": cat_val or "MUSIC",
                        "lastPlayed": self._format_played_ago(ts),
                    })
        except Exception:
            pass
        return results

    # ── UI-6: Status real para o rodapé e cabeçalho Pro 2 ───────────────────
    @pyqtSlot(result='QVariant')
    def getSystemStatus(self):
        stream = getattr(self, "streaming_service", None)
        stream_active = bool(stream and getattr(stream, "is_connected", False))
        bitrate = int(getattr(self.station_service._profile.streaming, "bitrate", 128) or 128) if hasattr(self, "station_service") else 128
        sync_svc = getattr(self, "sync_service", None)
        link_active = bool(sync_svc and getattr(sync_svc, "is_active", False))
        emerg = getattr(self, "emergency_status", None) or {}
        emerg_ok = bool(emerg.get("ok", False))
        user_svc = getattr(self, "user_service", None)
        return {
            "streamingActive": stream_active,
            "streamingBitrate": bitrate,
            "recordingActive": bool(getattr(self, "_aircheck_logger", None)),
            "linkActive": link_active,
            "aiReady": bool(getattr(self, "voice_engine", None)),
            "emergencyOk": emerg_ok,
            "emergencyMessage": "" if emerg_ok else (emerg.get("message") or "Aviso: pasta de emergência não configurada"),
            "stationName": getattr(self, "stationName", "MediaPlayout") or "MediaPlayout",
            "operatorName": getattr(user_svc, "currentUser", "") or "Operador",
            "operatorRole": getattr(user_svc, "currentRole", "OPERATOR") or "OPERATOR",
        }

    @pyqtSlot(result=list)
    def getPrelistenDevices(self): return self.player.get_prelisten_devices()

    @pyqtSlot(result=bool)
    def isPrelistenPlaying(self): return self.player.is_prelisten_playing()

    @pyqtProperty(str, notify=playoutModeChanged)
    def playoutMode(self):
        return getattr(self, "_playout_mode", "AUTO")

    @pyqtSlot(str, result=bool)
    def setPlayoutMode(self, mode: str):
        m = str(mode or "").strip().upper()
        if m not in ("AUTO", "ASSIST", "MANUAL"):
            return False
        prev = getattr(self, "_playout_mode", "AUTO")
        self._playout_mode = m
        if prev != m:
            self.playoutModeChanged.emit(m)
        return True

    @pyqtSlot(result=str)
    def getPlayoutMode(self):
        return getattr(self, "_playout_mode", "AUTO")

    @pyqtProperty(bool, notify=stopAfterCurrentChanged)
    def stopAfterCurrent(self):
        return bool(getattr(self, "_stop_after_current", False))

    @pyqtSlot(bool)
    def setStopAfterCurrent(self, enabled: bool):
        val = bool(enabled)
        if getattr(self, "_stop_after_current", False) != val:
            self._stop_after_current = val
            self.stopAfterCurrentChanged.emit(val)

    @pyqtSlot()
    def toggleStopAfterCurrent(self):
        self.setStopAfterCurrent(not self.stopAfterCurrent)

    @pyqtSlot(bool)
    def setControlsLocked(self, locked: bool):
        if hasattr(self, "set_controls_lock"):
            self.set_controls_lock(bool(locked))
        else:
            self._controls_locked = bool(locked)
            self.controlsLockedChanged.emit(self._controls_locked)

    @pyqtSlot(result=list)
    def getLiveLevels(self):
        levels = self.sample_program_levels()
        return [0.0, 0.0] if levels is None else list(levels)

    # ── P2-4: cue editor backend (waveform + manual cues) ──────────────────
    @pyqtSlot(str, int, result=list)
    def getWaveform(self, path, points=800):
        from src.audio.analysis import waveform_peaks
        return waveform_peaks(path, int(points)) or []

    @pyqtSlot(str, result='QVariant')
    def getCuePoints(self, path):
        return self.indexer.get_track_analysis(path) or {}

    @pyqtSlot(str, int, int, int, result=bool)
    def saveCuePoints(self, path, cue_in_ms, intro_ms, segue_ms):
        return self.indexer.save_manual_cues(path, cue_in_ms, intro_ms, segue_ms)

    @pyqtSlot(result=bool)
    def isLevelMeterAvailable(self):
        """False while no real measurement exists (VU shows flat, watchdog is blind)."""
        return self.sample_program_levels() is not None

    def sample_program_levels(self):
        """Honest (L, R) program level or None (see src/audio/level_meter.py)."""
        meter = getattr(self, "_level_meter", None)
        if meter is None:
            from src.audio.level_meter import LevelMeter
            meter = self._level_meter = LevelMeter()
        stream = getattr(self, "streaming_service", None)
        return meter.sample(
            is_playing=bool(self.player.is_playing),
            position_ms=self.player.position,
            content_levels=self.player.get_content_levels(),
            mixer_peak=stream.get_output_peak() if stream is not None else None,
        )

    def get_current_level(self):
        """Single program level for the dead-air watchdog, or None when unknown."""
        from src.audio.level_meter import LevelMeter
        return LevelMeter.as_level(self.sample_program_levels())

    # --- SLOTS DE PRÉ-ESCUTA (V17.0) ---
    @pyqtSlot(str)
    def playPrelisten(self, path): self._audio_ctrl.play_prelisten(path)

    @pyqtSlot()
    def stopPrelisten(self): self._audio_ctrl.stop_prelisten()

    @pyqtSlot()
    def pausePrelisten(self): self._audio_ctrl.pause_prelisten()

    @pyqtSlot()
    def resumePrelisten(self): self._audio_ctrl.resume_prelisten()

    @pyqtSlot(int)
    def seekPrelisten(self, pos): self._audio_ctrl.seek_prelisten(int(pos))

    @pyqtSlot(result=int)
    def getPrelistenPosition(self): return self._audio_ctrl.get_prelisten_position()

    @pyqtSlot(result=int)
    def getPrelistenDuration(self): return self._audio_ctrl.get_prelisten_duration()

    @pyqtSlot(result=str)
    def getPrelistenFile(self): return self._audio_ctrl.get_prelisten_file()

    @pyqtSlot(result=list)
    def getDailyQueue(self): return self.scheduler.get_daily_queue_full()

    @pyqtSlot(result=list)
    def getDailyQueueFull(self): return self.scheduler.get_daily_queue_full()

    @pyqtSlot(result=str)
    def getCurrentTrackName(self): return self.currentTrack

    @pyqtSlot(result=str)
    def getNextTrackName(self): return self.nextTrackName

    @pyqtSlot(result=int)
    def getPrelistenDeviceId(self): return self.prelistenDeviceId

    @pyqtSlot(result=bool)
    def exportEcadReport(self, path): return self.history.export_ecad_report(path)

    @pyqtSlot(result=list)
    def getTopRanking(self): return self.ranking.getTopRanking()

    @pyqtSlot(result=str)
    def getWeatherCity(self):
        return self.settings_service.get("weatherCity", "Eldorado do Sul")

    @pyqtSlot(int)
    def generateTopPlaylist(self, limit):
        """Transforma o Ranking em uma playlist real no gerenciador."""
        top = self.ranking.get_top_list(limit)
        if not top: return
        
        # Opcional: Limpar playlist atual antes? 
        # Por enquanto vamos adicionar ao final.
        for item in top:
            self.playlist.add(item['path'], title=item['title'])
        
        self.playlistChanged.emit()
        self._sync_playlist_model()

    @pyqtSlot(str, str)
    def testVoice(self, voice_id, text):
        """Testa uma voz específica sintetizando um pequeno trecho."""
        self.voice_engine.synthesize(text, voice_id, "test")

    @pyqtSlot("QVariant")
    def saveEvent(self, event_data):
        if hasattr(event_data, 'toVariant'): event_data = event_data.toVariant()
        self.scheduler.add_event(event_data)
        self.eventsChanged.emit()

    # --- SISTEMA DE QUALIFICAÇÃO (ESTRELAS) ---
    @pyqtSlot(str, int)
    def setRating(self, path, score):
        self.metadata_service.set_rating(path, score)
        self.playlistChanged.emit() # Força atualização visual da lista

    @pyqtSlot(str, result=int)
    def getRating(self, path):
        return self.metadata_service.get_rating(path)
        self.eventsChanged.emit()

    @pyqtSlot(int, "QVariant")
    def updateEvent(self, index, event_data):
        if hasattr(event_data, 'toVariant'): event_data = event_data.toVariant()
        self.scheduler.update_event(index, event_data)
        self.eventsChanged.emit()

    @pyqtSlot(int)
    def toggleEvent(self, index):
        self.scheduler.toggle_event(index)
        self.eventsChanged.emit()

    @pyqtSlot("QVariant")
    def addEvent(self, data):
        self.saveEvent(data)

    @pyqtSlot(int)
    def removeEvent(self, index):
        self.scheduler.remove_event(index)
        self.eventsChanged.emit()

    # Processamento de Áudio Direto (Slots para controles deslizantes/botões)
    @pyqtSlot(float)
    def setPreamp(self, v): self.player.set_preamp(v)
    @pyqtSlot(bool)
    def setLowCut(self, b): self.player.set_lowcut(b)
    @pyqtSlot(bool)
    def setEnhancer(self, b): self.player.set_enhancer(b)
    @pyqtSlot(bool)
    def setDesser(self, b): self.player.set_desser(b)
    @pyqtSlot(int, float)
    def setEqBand(self, i, v): self.player.set_manual_eq_band(i, v)  # 16-band manual EQ (AudioConfigTab.qml)
    @pyqtSlot("QVariantList")
    def setManualEqBands(self, bands):
        if hasattr(bands, 'toVariant'): bands = bands.toVariant()
        self.player.set_manual_eq_bands(list(bands))

    @pyqtSlot(int)
    def setVolume(self, v):
        """Define o volume global do sistema."""
        self.player.set_volume(v)
        self.playerStateChanged.emit()

    # IA Extra
    @pyqtSlot()
    def playHistoryFact(self):
        """Sorteia e toca um fato histórico/curiosidade via AI."""
        fact = self.ai_service.history.getGenericFact()
        if fact:
            voice = self.settings_service.get("historyVoice", "locutor1")
            self.voice_engine.synthesize(fact, voice, "history")

    @pyqtSlot(result=int)
    def songAnnouncerFrequency(self): return self.settings_service.get("songAnnouncerFrequency", 3)

    @pyqtSlot(str)
    def setPlaylistOutputDevice(self, name):
        """Define o dispositivo de saída da playlist globalmente."""
        self.settings_service.save({"playlistOutputDevice": name})
        self.settingsChanged.emit()
        self.player.set_audio_output_device(name)

    @pyqtSlot(result=str)
    def getPlaylistOutputDevice(self):
        """Retorna o dispositivo de saída da playlist configurado."""
        return self.settings_service.get("playlistOutputDevice", "")

    @pyqtSlot(str)
    def setStreamingCaptureDevice(self, name):
        """Define o dispositivo de captura para o streaming globalmente."""
        self.settings_service.save({"streamingCaptureDevice": name})
        self.settingsChanged.emit()

    @pyqtSlot(str)
    def setMicrophoneDevice(self, name):
        """Define o dispositivo de microfone globalmente."""
        self.settings_service.save({"microphoneDevice": name})
        self.settingsChanged.emit()
        self.player.set_microphone_device(name)

    @pyqtSlot(result=str)
    def getStreamingCaptureDevice(self):
        return self.settings_service.get("streamingCaptureDevice", "")

    @pyqtSlot(result=str)
    def getMicrophoneDevice(self):
        return self.settings_service.get("microphoneDevice", "")

    @pyqtSlot()
    def refreshAudioDevices(self):
        """Força a recontagem de hardware de áudio."""
        self.player.refresh_output_devices()
        print("[Backend] Hardware de áudio atualizado manualmente.")

    # --- MÉTODOS DE BIBLIOTECA E PLAYLIST (EXPOSTOS PARA WEB) ---
    @pyqtSlot(str, result=list)
    def searchLibrary(self, query):
        """Busca no banco de dados e retorna resultados para a web."""
        return self.indexer.search(query)

    @pyqtSlot(str)
    def addToPlaylist(self, path):
        """Adiciona um arquivo à playlist solicitando a categoria."""
        self.categoryRequested.emit(path, "file", "")

    @pyqtSlot(str, str, str, str)
    def completeAdd(self, path, category, item_type, mode):
        """Finaliza a adição de item à playlist com categoria."""
        if item_type == "file":
            self.playlist.add(path, category=category)
        elif item_type == "folder":
            self.playlist.add_folder(path, mode, category=category)
        self.playlistChanged.emit()
        self._sync_playlist_model()

    @pyqtSlot(int, str)
    def updateItemCategory(self, index, category):
        """Atualiza a categoria de um item existente na playlist."""
        self.playlist.update_category(index, category)
        self.playlistChanged.emit()
        self._sync_playlist_model()

    @pyqtSlot(int)
    def removeFromPlaylist(self, index):
        """Remove um item da playlist pelo índice."""
        self.playlist.remove(index)
        self.playlistChanged.emit()
        self._sync_playlist_model()

    @pyqtSlot(int, int)
    def movePlaylistItem(self, from_idx, to_idx):
        """Move um item na playlist."""
        self.playlist.move(from_idx, to_idx)
        self.playlistChanged.emit()
        self._sync_playlist_model()

    # --- GERENCIAMENTO DE ARQUIVOS DE PLAYLIST (.MPL) ---
    def _get_playlist_dir(self):
        """Retorna o diretório padrão para playlists (baseado no masterFolder v2.0)."""
        base = self.settings_service.get("masterFolder", "D:/RME OK")
        path = os.path.join(base, "playlist salvas").replace("\\", "/")
        if not os.path.exists(path):
            try: os.makedirs(path, exist_ok=True)
            except: pass
        return path

    @pyqtSlot(result=list)
    def listSavedPlaylists(self):
        """Lista arquivos .mpl no diretório de playlists."""
        p_dir = self._get_playlist_dir()
        safe_log(f"[Backend] Listing playlists in: {p_dir} (Exists: {os.path.exists(p_dir)})")
        if not os.path.exists(p_dir): return []
        
        playlists = []
        try:
            for root, _, files in os.walk(p_dir):
                for f in files:
                    if f.lower().endswith(".mpl"):
                        rel_path = os.path.relpath(os.path.join(root, f), p_dir)
                        playlists.append(rel_path.replace("\\", "/"))
            return sorted(playlists)
        except Exception as e:
            print(f"[Backend] Erro ao listar playlists: {e}")
            return []

    @pyqtSlot(str)
    def savePlaylistByName(self, name):
        """Salva a playlist atual com um nome na pasta de playlists."""
        if not name.lower().endswith(".mpl"): name += ".mpl"
        p_dir = self._get_playlist_dir()
        full_path = os.path.join(p_dir, name).replace("\\", "/")
        if self.playlist.save_to_file(full_path):
            print(f"[Backend] Playlist salva em: {full_path}")
            self.playlistChanged.emit()

    @pyqtSlot(str)
    def loadPlaylistByName(self, name):
        """Carrega uma playlist pelo nome na pasta de playlists."""
        p_dir = self._get_playlist_dir()
        full_path = os.path.join(p_dir, name).replace("\\", "/")
        if os.path.exists(full_path):
            self.loadPlaylistFromFile(full_path)

    def _sync_playlist_model(self):
        """Sincroniza o gerenciador de playlist com o modelo QML."""
        items = self.playlist.get_playlist_formatted(self.player, self.ai_service, self.indexer)
        self.playlist_model.set_items(items, self.playlist.current_index)

    def _handle_user_login(self, username):
        """Reage à troca de operador carregando seus dados específicos"""
        print(f"[Backend] Reconfigurando ambiente para operador: {username}")
        
        # 1. Troca contexto de configurações
        user_settings_path = self.user_service.get_user_path("settings")
        self.settings_service.switch_user_context(user_settings_path)
        
        # 2. Troca base de dados da cartucheira
        user_cartridge_path = self.user_service.get_user_path("cartridge.json")
        self.cartridge.set_data_path(user_cartridge_path)
        
        # 3. Notifica mudança para UI (recarregar temas, volumes, etc)
        self.settingsChanged.emit()
        self.cartridgeChanged.emit()
        self.playerStateChanged.emit() # Volume pode mudar

    @pyqtSlot()
    def close(self):
        """Encerramento coordenado e imediato de todos os subsistemas (áudio primeiro)."""
        if getattr(self, "_is_closed", False):
            return
        self._is_closed = True
        safe_log("[Backend] Encerrando serviços...")

        # 1. Silencia e libera o motor de áudio imediatamente ao fechar a janela
        try:
            if getattr(self, "player", None):
                self.player.close()
        except Exception as e:
            safe_log(f"[Backend] Erro ao encerrar player: {e}")

        # 2. Para timers e supervisores
        for attr in ("_resume_timer", "_dead_air_supervisor"):
            obj = getattr(self, attr, None)
            if obj is not None and hasattr(obj, "stop"):
                try:
                    obj.stop()
                except Exception:
                    pass

        # 3. Encerra streaming, indexador (pool de processos), áudio auxiliar e contexto
        for attr, method in (
            ("streaming_service", "disconnect"),
            ("scheduler", "stop"),
            ("indexer", "stop_indexing"),
            ("voice_engine", "shutdown"),
            ("audio_engineer", "close"),
            ("_context", "shutdown_all"),
        ):
            svc = getattr(self, attr, None)
            fn = getattr(svc, method, None) if svc is not None else None
            if callable(fn):
                try:
                    fn()
                except Exception as e:
                    safe_log(f"[Backend] Erro ao encerrar {attr}: {e}")

        safe_log("[Backend] Todos os serviços encerrados.")
