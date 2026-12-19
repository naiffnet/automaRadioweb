import socketio
import threading
import time
from PyQt6.QtCore import QObject, pyqtSignal, pyqtProperty, pyqtSlot
from src.backend.models import PlaylistModel

class WeatherProxy(QObject):
    changed = pyqtSignal()
    def __init__(self, parent=None):
        super().__init__(parent)
        self._temp = 0
        self._icon = ""
        self._has_data = False
    @pyqtProperty(bool, notify=changed)
    def hasData(self): return self._has_data
    @pyqtProperty(str, notify=changed)
    def currentIcon(self): return self._icon
    @pyqtProperty(int, notify=changed)
    def currentTemp(self): return int(self._temp)

class StationProxy(QObject):
    profileChanged = pyqtSignal()
    cepLoaded = pyqtSignal('QVariant')

    def __init__(self, parent=None):
        super().__init__(parent)
        self._profile = {"identidade": {"logo_principal": ""}, "empresa": {"nome_fantasia": ""}}

    @pyqtProperty('QVariant', notify=profileChanged)
    def profile(self): return self._profile

    @pyqtSlot(result='QVariant')
    def getProfile(self): return self._profile

    @pyqtSlot(str, str, 'QVariant', result=bool)
    def updateField(self, s, f, v):
        if self.parent(): self.parent()._emit_cmd('updateField', [s, f, v])
        return True

    @pyqtSlot()
    def saveProfile(self):
        if self.parent(): self.parent()._emit_cmd('saveProfile', [])

    @pyqtSlot(str)
    def fetchCEP(self, cep):
        if self.parent(): self.parent()._emit_cmd('fetchCEP', [cep])

class RemoteBackendClient(QObject):
    # ... (sinais omitidos para brevidade se usar replace parcial, mas aqui vou usar bloco inteiro do construtor até o fim)
    """Proxy Completo e Estável para Modo Remoto (RaaS Client)"""
    # Sinais Reais (Devem bater com os do Backend.py)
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
    newsUpdated = pyqtSignal()
    streamingErrorChanged = pyqtSignal(str)
    connectionStatusChanged = pyqtSignal(bool)
    explorerDataChanged = pyqtSignal(list)  # v7.2: async explorer results
    eventFileSelected = pyqtSignal(str)
    logoFileSelected = pyqtSignal(str)
    masterFolderSelected = pyqtSignal(str)
    categoryRequested = pyqtSignal(str, str, str)
    playoutModeChanged = pyqtSignal(str)
    stopAfterCurrentChanged = pyqtSignal(bool)
    overlayDeckChanged = pyqtSignal()
    overlayProgress = pyqtSignal(float)
    overlayElapsed = pyqtSignal(int)
    overlayDuration = pyqtSignal(int)
    overlayTrackFinished = pyqtSignal()
    spokenTextFinished = pyqtSignal(bool, str)
    cartridgeActiveIndexChanged = pyqtSignal(int)
    cartridgeProgressChanged = pyqtSignal(float)
    # Executa atualizações vindas da thread do Socket.IO na thread principal Qt (evita crash em PlaylistModel)
    _guiInvoke = pyqtSignal(object)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._guiInvoke.connect(self._run_on_gui)
        self.sio = socketio.Client(reconnection=True, reconnection_attempts=0)
        self._connect_lock = threading.Lock()
        self._url = ""
        self._initial_state = {}
        self._idx = -1
        self._is_playing = False
        self._is_paused = False
        self._current_track = "Desconectado"
        self._current_track_path = ""
        self._current_artist = ""
        self._next_track = ""
        self._position = 0
        self._duration = 0
        self._volume = 100
        self._is_connected = False
        self._is_locutor_mode = False
        self._news_updating = False
        self._init_progress = 100
        self._playout_mode = "AUTO"
        self._stop_after_current = False
        self._overlay_deck_path = ""
        self._explorer_path = ""
        self._cartridge_page = 0
        self._cartridge_hook_mode = False
        self._settings = {}
        self._explorer_items = []  # v7.2: cached explorer listing
        
        self.station_service = StationProxy(self)
        self.weather_forecast = WeatherProxy(self)
        self.playlistModel = PlaylistModel()
        
        # Atributos para Compatibilidade
        self.stationService = self.station_service
        self.audioEngineer = None # Em remoto, não há engenheiro local
        self.user_service = None
        self.sync_service = None
        
        self._setup_handlers()

    def _emit_cmd(self, cmd, args=None):
        if not self.sio.connected:
            print(f"[Proxy] Desconectado; comando '{cmd}' ignorado.")
            return False
        try:
            self.sio.emit('command', {'cmd': cmd, 'args': list(args) if args is not None else []})
            return True
        except Exception as e:
            print(f"[Proxy] Erro ao enviar comando '{cmd}': {e}")
            return False

    @pyqtSlot(object)
    def _run_on_gui(self, fn):
        if callable(fn):
            fn()

    def _on_gui(self, fn):
        self._guiInvoke.emit(fn)

    def _setup_handlers(self):
        @self.sio.on('connect')
        def on_connect():
            print("[Proxy] Conectado ao Servidor ✅")
            self._on_gui(lambda: (setattr(self, '_is_connected', True), self.connectionStatusChanged.emit(True)))

        @self.sio.on('disconnect')
        def on_disconnect():
            print("[Proxy] Desconectado do Servidor ❌")
            self._on_gui(lambda: (setattr(self, '_is_connected', False), self.connectionStatusChanged.emit(False)))

        @self.sio.on('state_update')
        def on_state(data):
            self._on_gui(lambda d=data: self._update_full_state(d))

        @self.sio.on('player_state')
        def on_player_state(data):
            def _apply(d=data):
                self._is_playing = d.get('isPlaying', self._is_playing)
                self._is_paused = d.get('isPaused', self._is_paused)
                self._volume = d.get('volume', self._volume)
                self._is_locutor_mode = d.get('isLocutorMode', self._is_locutor_mode)
                self.playerStateChanged.emit()
            self._on_gui(_apply)

        @self.sio.on('track_changed')
        def on_track(data):
            def _apply(d=data):
                self._current_track = d.get('currentTrack', "Sem Título")
                self._current_artist = d.get('currentArtist', "")
                self._current_track_path = d.get('currentTrackPath', "")
                self._next_track = d.get('nextTrack', self._next_track)
                self._duration = d.get('duration', 0)
                self._idx = d.get('currentIndex', -1)
                if hasattr(self, 'playlistModel'):
                    self.playlistModel.update_current_index(self._idx)
                self.currentTrackChanged.emit()
            self._on_gui(_apply)

        @self.sio.on('position_update')
        def on_pos(data):
            def _apply(d=data):
                self._position = d.get('position', 0)
                self._duration = d.get('duration', self._duration)
                self.playPositionChanged.emit()
            self._on_gui(_apply)

        # v7.2: Resposta de comandos (async explorer, etc.)
        @self.sio.on('command_result')
        def on_command_result(data):
            def _apply(d=data):
                cmd = d.get('cmd', '')
                result = d.get('result')
                if cmd == 'listDir' and isinstance(result, list):
                    self._explorer_items = result
                    self.explorerDataChanged.emit(result)
                elif cmd == 'getParentDir' and isinstance(result, str):
                    self._explorer_parent = result
            self._on_gui(_apply)

        @self.sio.on('playlist_update')
        def on_playlist(data):
            def _apply(d=data):
                if 'items' in d:
                    self.playlistModel.set_items(d['items'], self._idx)
                    self.playlistChanged.emit()
            self._on_gui(_apply)

        # ═══════════════════════════════════════════════════════
        # SYNC DE DADOS EM TEMPO REAL (v7.2)
        # ═══════════════════════════════════════════════════════
        @self.sio.on('events_update')
        def on_events(data):
            self._on_gui(lambda d=data: (self._initial_state.__setitem__('events', d.get('items', [])), self.eventsChanged.emit()))

        @self.sio.on('daily_queue_update')
        def on_daily_queue(data):
            self._on_gui(lambda d=data: (self._initial_state.__setitem__('dailyQueue', d.get('items', [])), self.eventsChanged.emit()))

        @self.sio.on('cartridge_update')
        def on_cartridge(data):
            self._on_gui(lambda d=data: (self._initial_state.__setitem__('cartridges', d.get('items', [])), self.cartridgeChanged.emit()))

        @self.sio.on('history_update')
        def on_history(data):
            self._on_gui(lambda d=data: (self._initial_state.__setitem__('history', d.get('items', [])), self.historyChanged.emit()))

        @self.sio.on('rating_update')
        def on_rating(data):
            def _apply(d=data):
                if d.get('path', '') == self._current_track_path:
                    self.currentTrackChanged.emit()
            self._on_gui(_apply)

        @self.sio.on('settings_sync')
        def on_settings(data):
            self._on_gui(lambda d=data: (setattr(self, '_settings', d), self.settingsChanged.emit()))

    def _update_full_state(self, data):
        self._initial_state = data
        self._is_playing = data.get('isPlaying', False)
        self._is_paused = data.get('isPaused', False)
        self._volume = data.get('volume', 100)
        self._current_track = data.get('currentTrack', "Desconectado")
        self._current_artist = data.get('currentArtist', "")
        self._current_track_path = data.get('currentTrackPath', "")
        self._next_track = data.get('nextTrack', "")
        self._duration = data.get('duration', 0)
        self._position = data.get('position', 0)
        self._is_locutor_mode = data.get('isLocutorMode', False)
        self._settings = data.get('settings', {}) or {}
        self._idx = data.get('currentIndex', -1)
        if 'playoutMode' in data:
            self._playout_mode = str(data.get('playoutMode') or "AUTO")
        if 'stopAfterCurrent' in data:
            self._stop_after_current = bool(data.get('stopAfterCurrent'))
        
        # Atualiza Playlist Model
        if 'playlist' in data:
            self.playlistModel.set_items(data['playlist'], self._idx)
            self.playlistChanged.emit()

        # Atualiza Station
        if 'station' in data:
            self.station_service._profile = data['station']
            self.station_service.profileChanged.emit()
            
        # Atualiza Weather
        if 'weather' in data:
            w = data['weather']
            self.weather_forecast._temp = w.get('temp', 0)
            self.weather_forecast._icon = w.get('icon', "")
            self.weather_forecast._has_data = True
            self.weather_forecast.changed.emit()
            
        self.playerStateChanged.emit()
        self.currentTrackChanged.emit()
        self.playPositionChanged.emit()
        self.settingsChanged.emit()
        self.eventsChanged.emit()
        self.historyChanged.emit()
        self.cartridgeChanged.emit()
        self.rankingChanged.emit()

    # --- PROPERTIES ---
    @pyqtProperty(bool, notify=playerStateChanged)
    def isPlaying(self): return self._is_playing
    @pyqtProperty(bool, notify=playerStateChanged)
    def isPaused(self): return self._is_paused
    @pyqtProperty(str, notify=currentTrackChanged)
    def currentTrack(self): return self._current_track
    @pyqtProperty(str, notify=currentTrackChanged)
    def currentTrackPath(self): return self._current_track_path
    @pyqtProperty(str, notify=currentTrackChanged)
    def currentArtist(self): return self._current_artist
    @pyqtProperty(int, notify=playPositionChanged)
    def playPosition(self): return self._position
    @pyqtProperty(int, notify=playPositionChanged)
    def duration(self): return self._duration
    @pyqtProperty(int, notify=playerStateChanged)
    def volume(self): return self._volume
    @pyqtProperty('QVariant', notify=settingsChanged)
    def settings(self): return self._settings
    @pyqtProperty(bool, notify=connectionStatusChanged)
    def isConnected(self): return self._is_connected
    @pyqtProperty(bool, notify=playerStateChanged)
    def isLocutorMode(self): return self._is_locutor_mode
    @isLocutorMode.setter
    def isLocutorMode(self, v):
        if self._is_locutor_mode != v:
            self.toggleLocutorMode()
    @pyqtProperty(int, notify=initProgressChanged)
    def initProgress(self): return self._init_progress
    @pyqtProperty(str, constant=True)
    def themeName(self): return self._settings.get('themeName', 'obsidian')
    @pyqtProperty(str, constant=True)
    def stationName(self): return self.station_service._profile.get('empresa', {}).get('nome_fantasia', 'Radio Local')
    @pyqtProperty(int, notify=currentTrackChanged)
    def currentIndex(self): return getattr(self, '_idx', -1)
    @pyqtProperty(bool, notify=newsUpdatingChanged)
    def newsUpdating(self): return self._news_updating
    @pyqtProperty(str, notify=currentTrackChanged)
    def nextTrackName(self): return self._next_track or ""
    @pyqtProperty(int, notify=cartridgeActiveIndexChanged)
    def cartridgeActiveIndex(self): return -1
    @pyqtProperty(float, notify=cartridgeProgressChanged)
    def cartridgeProgress(self): return 0.0
    @pyqtProperty(bool, notify=controlsLockedChanged)
    def controlsLocked(self): return False
    @pyqtProperty(str, notify=playoutModeChanged)
    def playoutMode(self): return self._playout_mode or "AUTO"
    @pyqtProperty(bool, notify=stopAfterCurrentChanged)
    def stopAfterCurrent(self): return bool(self._stop_after_current)
    @pyqtProperty(str, notify=overlayDeckChanged)
    def overlayDeckPath(self): return self._overlay_deck_path or ""
    @pyqtProperty(str, notify=explorerPathChanged)
    def explorerPath(self): return self._explorer_path or ""
    @pyqtProperty(bool, notify=settingsChanged)
    def songAnnouncerEnabled(self): return bool(self._settings.get('ai_announce_songs', False))
    @pyqtProperty(bool, notify=settingsChanged)
    def vinhetasEnabled(self): return bool(self._settings.get('vinhetas_enabled', False))
    @pyqtProperty(str, notify=settingsChanged)
    def vinhetasPath(self): return str(self._settings.get('vinhetas_path', '') or '')
    @pyqtProperty(bool, notify=settingsChanged)
    def carimbosEnabled(self): return bool(self._settings.get('carimbos_enabled', False))
    @pyqtProperty(str, notify=settingsChanged)
    def carimbosPath(self): return str(self._settings.get('carimbos_path', '') or '')
    @pyqtProperty(int, notify=settingsChanged)
    def carimbosOffset(self):
        try: return int(self._settings.get('carimbos_offset', 5) or 5)
        except Exception: return 5
    @pyqtProperty(str, constant=True)
    def currentMode(self): return "remote"
    @pyqtProperty(str, notify=streamingErrorChanged)
    def streamingError(self): return ""
    @pyqtProperty('QVariant', constant=True)
    def inputDevices(self):
        return self._initial_state.get('inputDevices', [])
    @pyqtProperty(QObject, constant=True)
    def streamingService(self): return None
    @pyqtProperty(QObject, constant=True)
    def networkService(self): return None
    @pyqtProperty(QObject, constant=True)
    def player(self): return None

    # --- SLOTS ---
    @pyqtSlot(str)
    def connect_to_server(self, url):
        self._url = url
        def _worker(target_url=url):
            with self._connect_lock:
                try:
                    if self.sio.connected:
                        self.sio.disconnect()
                    self.sio.connect(target_url, wait_timeout=5)
                except Exception as e:
                    print(f"[Proxy] Erro de conexão ({target_url}): {e}")
                    self._on_gui(lambda: (setattr(self, '_is_connected', False), self.connectionStatusChanged.emit(False)))
        threading.Thread(target=_worker, daemon=True, name="RemoteSocketConnect").start()

    @pyqtSlot()
    def play(self): self._emit_cmd('play', [])
    @pyqtSlot()
    def pause(self): self._emit_cmd('pause', [])
    @pyqtSlot()
    def stop(self): self._emit_cmd('stop', [])
    @pyqtSlot()
    def next(self): self._emit_cmd('next', [])
    @pyqtSlot()
    def previous(self): self._emit_cmd('previous', [])
    @pyqtSlot(int)
    def playSlot(self, i): self._emit_cmd('playSlot', [i])
    @pyqtSlot(int)
    def setVolume(self, val): self._emit_cmd('setVolume', [val])
    @pyqtSlot(int)
    def requestSeek(self, val): self._emit_cmd('requestSeek', [val])

    # Modo de operação e Decks (Pro 2)
    @pyqtSlot(str, result=bool)
    def setPlayoutMode(self, mode):
        m = str(mode or "AUTO").upper()
        if m not in ("AUTO", "ASSIST", "MANUAL"):
            return False
        self._playout_mode = m
        self.playoutModeChanged.emit(m)
        self._emit_cmd('setPlayoutMode', [m])
        return True

    @pyqtSlot()
    def toggleStopAfterCurrent(self):
        self._stop_after_current = not self._stop_after_current
        self.stopAfterCurrentChanged.emit(self._stop_after_current)
        self._emit_cmd('toggleStopAfterCurrent', [])

    @pyqtSlot(bool)
    def setControlsLocked(self, locked):
        self._emit_cmd('setControlsLocked', [bool(locked)])

    @pyqtSlot(result=int)
    def getNextIndex(self):
        items = getattr(self.playlistModel, '_items', []) or []
        if not items:
            return -1
        nxt = self._idx + 1 if self._idx >= 0 else 0
        return nxt if 0 <= nxt < len(items) else -1

    @pyqtSlot(int, result='QVariant')
    def getDeckInfo(self, index):
        from src.backend.mixins.decks import build_deck_info, empty_deck_info
        items = getattr(self.playlistModel, '_items', []) or []
        if not (0 <= index < len(items)):
            return empty_deck_info(index)
        item = items[index]
        meta = {
            "title": item.get("title", ""),
            "artist": item.get("artist", ""),
            "duration": item.get("duration_sec", 0) or 0,
        }
        return build_deck_info(index, item, meta=meta)

    @pyqtSlot(str, result=bool)
    def setOverlayDeckPath(self, path):
        self._overlay_deck_path = str(path or "")
        self.overlayDeckChanged.emit()
        return bool(self._overlay_deck_path)

    @pyqtSlot(result=bool)
    def playOverlayDeck(self):
        if self._overlay_deck_path:
            return self._emit_cmd('playOverlayFile', [self._overlay_deck_path])
        return False

    @pyqtSlot()
    def openOverlayDeckDialog(self): pass

    # Explorador de Arquivos (v7.2 - proxy remoto)
    @pyqtSlot(str, str, str, result=list)
    def listDir(self, path, search="", mode="all"):
        self._explorer_items = []  # Limpa cache antes de pedir
        self._explorer_path = path or ""
        self._emit_cmd('listDir', [path, search, mode])
        return []  # Resultado virá async via command_result → explorerDataChanged
    @pyqtSlot(result=list)
    def getExplorerItems(self):
        return self._explorer_items
    @pyqtSlot(str, result=str)
    def getParentDir(self, path):
        import os
        return os.path.dirname(path) if path else ""
    @pyqtSlot(str, str)
    def addFolderToPlaylist(self, path, mode="random"):
        self._emit_cmd('addFolderToPlaylist', [path, mode])
    @pyqtSlot(str)
    def playPrelisten(self, path):
        self._emit_cmd('playPrelisten', [path])
    @pyqtSlot(str)
    def playNow(self, path):
        self._emit_cmd('playNow', [path])

    # Listas (History, Cartridges, Ranking)
    @pyqtSlot(result=list)
    def getHistory(self): return self._initial_state.get('history', [])
    @pyqtSlot(result=list)
    def getCartridges(self): return self._initial_state.get('cartridges', [])
    @pyqtSlot(result=list)
    def getTopRanking(self): return self._initial_state.get('ranking', [])

    # Cartucheira Pro 2
    @pyqtSlot(int)
    def stopSlot(self, i): self._emit_cmd('stopSlot', [i])
    @pyqtSlot(int)
    def setCartridgePage(self, page):
        self._cartridge_page = max(0, int(page))
        self.cartridgeChanged.emit()
    @pyqtSlot(bool)
    def setCartridgeHookMode(self, enabled):
        self._cartridge_hook_mode = bool(enabled)
        self.cartridgeChanged.emit()
    @pyqtSlot(result=int)
    def getCartridgePage(self): return int(self._cartridge_page)
    @pyqtSlot(result=int)
    def getCartridgePageCount(self): return 5
    @pyqtSlot(result=bool)
    def getCartridgeHookMode(self): return bool(self._cartridge_hook_mode)
    @pyqtSlot(result=list)
    def getCartridgePageNames(self):
        return ["Efeitos", "Vinhetas", "Programa", "Página 4", "Página 5"]

    # Biblioteca e Status Pro 2
    @pyqtSlot(result=list)
    def getLibraryCategories(self):
        return ["Todas"]
    @pyqtSlot(str, str, result=list)
    def searchLibraryByCategory(self, category, query):
        return []
    @pyqtSlot(result='QVariant')
    def getSystemStatus(self):
        return {
            "streamingActive": bool(self._initial_state.get('streamingUrl')),
            "streamingBitrate": 128,
            "recordingActive": False,
            "linkActive": bool(self._is_connected),
            "aiReady": bool(self._is_connected),
            "emergencyOk": True,
            "emergencyMessage": "",
        }

    # Scheduler
    @pyqtSlot(result=list)
    def getEvents(self): return self._initial_state.get('events', [])
    @pyqtSlot(result=list)
    def getDailyQueue(self): return self._initial_state.get('dailyQueue', [])
    @pyqtSlot(result=list)
    def getDailyQueueFull(self): return self._initial_state.get('dailyQueue', [])
    
    @pyqtSlot(int)
    def toggleEvent(self, i): self._emit_cmd('toggleEvent', [i])
    @pyqtSlot(int)
    def removeEvent(self, i): self._emit_cmd('removeEvent', [i])
    @pyqtSlot('QVariantMap')
    def addEvent(self, d): self._emit_cmd('addEvent', [d])
    @pyqtSlot(int, 'QVariantMap')
    def updateEvent(self, i, d): self._emit_cmd('updateEvent', [i, d])

    # News
    @pyqtSlot(result=list)
    def getNewsCategories(self): 
        return self._initial_state.get('newsCategories', [{"id": "geral", "name": "Geral (Remoto)", "count": 0}])
    @pyqtSlot(str, str, list, str, result=list)
    def getFilteredNews(self, c, k, p, r):
        self._emit_cmd('getFilteredNews', [c, k, p, r])
        return self._initial_state.get('news', [])
    @pyqtSlot()
    def forceNewsUpdate(self): self._emit_cmd('forceNewsUpdate', [])
    @pyqtSlot(str, str)
    def toggleNewsRead(self, category, news_id): self._emit_cmd('toggleNewsRead', [category, news_id])
    @pyqtSlot(str, str)
    def speakSingleNews(self, category, news_id): self._emit_cmd('speakSingleNews', [category, news_id])
    @pyqtSlot(str, str)
    def deleteNews(self, category, news_id): self._emit_cmd('deleteNews', [category, news_id])

    # Track Info
    @pyqtSlot(result=str)
    def getCurrentTrackName(self): return getattr(self, 'currentTrack', "")
    @pyqtSlot(result=str)
    def getNextTrackName(self): return getattr(self, 'nextTrackName', "")

    # Prelisten
    @pyqtSlot(result=bool)
    def isPrelistenPlaying(self): return False
    @pyqtSlot(result=int)
    def getPrelistenPosition(self): return 0
    @pyqtSlot(result=int)
    def getPrelistenDuration(self): return 1
    @pyqtSlot(result=str)
    def getPrelistenFile(self): return ""
    @pyqtSlot()
    def stopPrelisten(self): pass
    @pyqtSlot()
    def pausePrelisten(self): pass
    @pyqtSlot()
    def resumePrelisten(self): pass
    @pyqtSlot(int)
    def seekPrelisten(self, v): pass

    # Rating
    @pyqtSlot(str, result=int)
    def getRating(self, p): return 0
    @pyqtSlot(str, int)
    def setRating(self, p, s): self._emit_cmd('setRating', [p, s])

    # Utils
    @pyqtSlot(result=list)
    def getLiveLevels(self): return [0.0, 0.0]
    @pyqtSlot()
    def initialize(self): pass
    @pyqtSlot()
    def handleStartup(self): pass
    @pyqtSlot(str, str, int)
    def addAiTask(self, t, s, i): self._emit_cmd('addAiTask', [t, s, i])
    @pyqtSlot(result=int)
    def getPrelistenDeviceId(self): return 0
    @pyqtSlot(str, result=bool)
    def exportEcadReport(self, p): return False

    # Playlist / Cartridge / Settings / Ranking - Comandos remotos (v7.2)
    @pyqtSlot(str)
    def addToPlaylist(self, path): self._emit_cmd('addToPlaylist', [path])
    @pyqtSlot(str, str, str, str)
    def completeAdd(self, path, category, item_type, mode):
        self._emit_cmd('completeAdd', [path, category, item_type, mode])
    @pyqtSlot(int, str)
    def updateItemCategory(self, index, category):
        self._emit_cmd('updateItemCategory', [index, category])
    @pyqtSlot(int)
    def removeFromPlaylist(self, index):
        self._emit_cmd('removeFromPlaylist', [index])
    @pyqtSlot(int, str, str, result=bool)
    def setItemFixedTime(self, index, time_text, mode):
        return self._emit_cmd('setItemFixedTime', [index, time_text, mode])
    @pyqtSlot(int)
    def clearItemFixedTime(self, index):
        self._emit_cmd('clearItemFixedTime', [index])
    @pyqtSlot(int, result=bool)
    def isItemFixedTime(self, index):
        items = getattr(self.playlistModel, '_items', []) or []
        if 0 <= index < len(items):
            return bool(items[index].get('fixedTime') or items[index].get('fixed_time'))
        return False
    @pyqtSlot(str, str, int, result=bool)
    def insertFileAt(self, path, category, index):
        return self._emit_cmd('insertFileAt', [path, category, index])
    @pyqtSlot(str, bool, int, result=bool)
    def dropItemToPlaylist(self, path, is_folder, index=-1):
        if is_folder:
            return self._emit_cmd('addFolderToPlaylist', [path, 'random'])
        return self._emit_cmd('addToPlaylist', [path])
    @pyqtSlot(str, int)
    def openInsertFileDialog(self, category, index): pass
    @pyqtSlot(str, int, result=bool)
    def insertSpokenText(self, text, index):
        return self._emit_cmd('insertSpokenText', [text, index])
    @pyqtSlot(str, result='QVariant')
    def getCuePoints(self, path): return {}
    @pyqtSlot(str, int, result=list)
    def getWaveform(self, path, points): return []
    @pyqtSlot(str, int, int, int, result=bool)
    def saveCuePoints(self, path, cue_in_ms, intro_ms, segue_ms): return False
    @pyqtSlot(int)
    def playIndex(self, idx): self._emit_cmd('playIndex', [idx])
    @pyqtSlot(int, str)
    def setSlotColor(self, idx, color): self._emit_cmd('setSlotColor', [idx, color])
    @pyqtSlot(int)
    @pyqtSlot(int, str)
    def loadSlot(self, idx, path=None):
        args = [idx, path] if path is not None else [idx]
        self._emit_cmd('loadSlot', args)
    @pyqtSlot(int)
    def clearSlot(self, idx): self._emit_cmd('clearSlot', [idx])
    @pyqtSlot('QVariant')
    def updateSettings(self, data): self._emit_cmd('updateSettings', [data])
    @pyqtSlot(int)
    def generateTopPlaylist(self, count): self._emit_cmd('generateTopPlaylist', [count])
    @pyqtSlot(int)
    def addRankingSlot(self, rank): self._emit_cmd('addRankingSlot', [rank])
    @pyqtSlot()
    def clearHistory(self): self._emit_cmd('clearHistory', [])
    @pyqtSlot()
    def toggleLocutorMode(self): self._emit_cmd('toggleLocutorMode', [])
    @pyqtSlot()
    def openEventFileDialog(self): pass  # Diálogos nativos não funcionam remoto
    @pyqtSlot()
    def openLogoDialog(self): pass  # Diálogos nativos não funcionam remoto
    @pyqtSlot()
    def openVinhetaFileDialog(self): pass
    @pyqtSlot()
    def openVinhetaFolderDialog(self): pass
    @pyqtSlot()
    def openCarimboFileDialog(self): pass
    @pyqtSlot()
    def openCarimboFolderDialog(self): pass
    @pyqtSlot()
    def refreshAudioDevices(self): self._emit_cmd('refreshAudioDevices', [])
    @pyqtSlot('QVariant')
    def connectStreamWithGlobalHardware(self, data): self._emit_cmd('connectStreamWithGlobalHardware', [data])
    @pyqtSlot(result=str)
    def getMicrophoneDevice(self): return ""

    # Playlist Movement (v7.2)
    @pyqtSlot(int, int)
    def moveInPlaylist(self, f, t): self._emit_cmd('moveInPlaylist', [f, t])

    # Diálogos de Arquivo (v7.2 - no-op em remoto)
    @pyqtSlot()
    def openAddFilesDialog(self): pass
    @pyqtSlot()
    def openFolderDialog(self): pass
    @pyqtSlot()
    def openLoadPlaylistDialog(self): pass
    @pyqtSlot()
    def openSavePlaylistDialog(self): pass
    @pyqtSlot(int)
    def openSlotFileDialog(self, slot_index): pass
    @pyqtSlot()
    def openMasterFolderDialog(self): pass

    # Audio Engineering (v7.2)
    @pyqtSlot(result=list)
    def getAudioDevices(self):
        return self._initial_state.get('audioDevices', [])
    @pyqtSlot(result=str)
    def getPlaylistOutputDevice(self):
        return self._initial_state.get('playlistOutputDevice', "")
    @pyqtSlot(result=list)
    def getPrelistenDevices(self):
        return self._initial_state.get('prelistenDevices', [])
    @pyqtSlot(str)
    def setPlaylistOutputDevice(self, device_id): self._emit_cmd('setPlaylistOutputDevice', [device_id])
    @pyqtSlot(int)
    def setPrelistenDevice(self, i): self._emit_cmd('setPrelistenDevice', [i])
    @pyqtSlot(float)
    def setPreamp(self, v): self._emit_cmd('setPreamp', [v])
    @pyqtSlot(bool)
    def setLowCut(self, b): self._emit_cmd('setLowCut', [b])
    @pyqtSlot(bool)
    def setEnhancer(self, b): self._emit_cmd('setEnhancer', [b])
    @pyqtSlot(bool)
    def setDesser(self, b): self._emit_cmd('setDesser', [b])
    @pyqtSlot(int, float)
    def setEqBand(self, i, v): self._emit_cmd('setEqBand', [i, v])
    @pyqtSlot('QVariantList')
    def setManualEqBands(self, bands): self._emit_cmd('setManualEqBands', [list(bands)])

    # Overlay/AI/Voz (v7.2)
    @pyqtSlot(str)
    def generateOverlayTTS(self, text): self._emit_cmd('generateOverlayTTS', [text])
    @pyqtSlot(str)
    def playOverlayFile(self, path): self._emit_cmd('playOverlayFile', [path])
    @pyqtSlot()
    def pauseOverlay(self): self._emit_cmd('pauseOverlay', [])
    @pyqtSlot()
    def resumeOverlay(self): self._emit_cmd('resumeOverlay', [])
    @pyqtSlot()
    def stopOverlay(self): self._emit_cmd('stopOverlay', [])
    @pyqtSlot(str, str)
    def testVoice(self, voice_id, text): self._emit_cmd('testVoice', [voice_id, text])
    @pyqtSlot(result=list)
    def getAiVoices(self):
        return self._initial_state.get('aiVoices', [])
    @pyqtSlot()
    def playHistoryFact(self): self._emit_cmd('playHistoryFact', [])
    @pyqtSlot()
    def updateNewsCache(self): self._emit_cmd('updateNewsCache', [])

    # Settings/Theme (v7.2)
    @pyqtSlot(str)
    def setTheme(self, theme): self._emit_cmd('setTheme', [theme])
    @pyqtSlot()
    def discardThemePreview(self): pass

    @pyqtSlot()
    def close(self):
        try:
            if self.sio.connected:
                self.sio.disconnect()
        except Exception:
            pass
