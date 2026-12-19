from PyQt6.QtCore import pyqtSignal, pyqtProperty, pyqtSlot, QObject

class BaseProxyMixin:
    modeChanged = pyqtSignal(str)
    
    # --- SINAIS GLOBAIS ---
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
    explorerDataChanged = pyqtSignal(list)
    logoFileSelected = pyqtSignal(str)
    masterFolderSelected = pyqtSignal(str)
    categoryRequested = pyqtSignal(str, str, str) # path, type, mode
    playoutModeChanged = pyqtSignal(str)
    stopAfterCurrentChanged = pyqtSignal(bool)
    overlayDeckChanged = pyqtSignal()
    spokenTextFinished = pyqtSignal(bool, str)
    deckWaveformReady = pyqtSignal(str, list)
    carimboStarted = pyqtSignal(str)

    def _disconnect_signals(self):
        """Desconecta sinais da instância anterior antes de trocar de modo (evita duplicação)."""
        for real_sig, slot in getattr(self, "_signal_connections", []):
            try:
                real_sig.disconnect(slot)
            except Exception:
                pass
        self._signal_connections = []

    def _connect_signals(self, inst):
        """Conecta exaustivamente os sinais da instância real aos sinais do Proxy"""
        self._disconnect_signals()
        self._signal_connections = []
        for sig_name in [
            "playlistChanged", "playerStateChanged", "currentTrackChanged", "playPositionChanged",
            "historyChanged", "cartridgeChanged", "settingsChanged", "rankingChanged",
            "explorerPathChanged", "prelistenStarted", "prelistenEnded", "eventsChanged",
            "controlsLockedChanged", "newsUpdatingChanged", "initProgressChanged",
            "locutorModeChanged", "weatherCityChanged", "newsUpdated", "streamingErrorChanged",
            "eventFileSelected", "logoFileSelected", "masterFolderSelected", "categoryRequested",
            "playoutModeChanged", "stopAfterCurrentChanged", "overlayDeckChanged", "overlayProgress",
            "overlayElapsed", "overlayDuration", "overlayTrackFinished", "spokenTextFinished",
            "deckWaveformReady", "carimboStarted",
            "cartridgeActiveIndexChanged", "cartridgeProgressChanged"
        ]:
            try:
                if hasattr(inst, sig_name):
                    real_sig = getattr(inst, sig_name)
                    proxy_sig = getattr(self, sig_name)
                    if hasattr(real_sig, "connect"):
                        real_sig.connect(proxy_sig.emit)
                        self._signal_connections.append((real_sig, proxy_sig.emit))
            except Exception as e:
                print(f"[Proxy/SignalBridge] Error connecting {sig_name}: {e}")
        
        if self._mode == "remote" and hasattr(inst, "explorerDataChanged"):
            try:
                real_sig = inst.explorerDataChanged
                if hasattr(real_sig, "connect"):
                    real_sig.connect(self.explorerDataChanged.emit)
                    self._signal_connections.append((real_sig, self.explorerDataChanged.emit))
            except Exception as e:
                print(f"[Proxy/SignalBridge] Error connecting remote explorerDataChanged: {e}")

    @pyqtProperty(str, notify=modeChanged)
    def currentMode(self): return self._mode

    @pyqtSlot()
    def initialize(self):
        if self._active_inst: self._active_inst.initialize()

    @pyqtSlot()
    def handleStartup(self):
        if self._active_inst: self._active_inst.handleStartup()

    @pyqtSlot()
    def switchToLocal(self):
        print("[Proxy] Alternando para modo LOCAL")
        if self._remote_client and hasattr(self._remote_client, "close"):
            try:
                self._remote_client.close()
            except Exception:
                pass
        if not self._local_backend:
            from src.backend import Backend
            self._local_backend = Backend()
        self._mode = "local"
        self._active_inst = self._local_backend
        self._connect_signals(self._active_inst)
        self.playerStateChanged.emit()
        self.currentTrackChanged.emit()
        self.playlistChanged.emit()
        self.cartridgeChanged.emit()
        self.eventsChanged.emit()
        self.historyChanged.emit()
        self.settingsChanged.emit()
        self.playoutModeChanged.emit(str(getattr(self._active_inst, "playoutMode", "AUTO") or "AUTO"))
        self.stopAfterCurrentChanged.emit(bool(getattr(self._active_inst, "stopAfterCurrent", False)))
        self.modeChanged.emit("local")

    @pyqtSlot(str)
    def switchToRemote(self, url="http://localhost:5000"):
        print(f"[Proxy] Alternando para modo REMOTO: {url}")
        if self._local_backend:
            try:
                self._local_backend.stop()
            except Exception:
                pass
        if not self._remote_client:
            from src.network.SocketClient import RemoteBackendClient
            self._remote_client = RemoteBackendClient()
        self._remote_url = url
        self._mode = "remote"
        self._active_inst = self._remote_client
        self._connect_signals(self._active_inst)
        self._remote_client.connect_to_server(url)
        self.playerStateChanged.emit()
        self.currentTrackChanged.emit()
        self.playlistChanged.emit()
        self.cartridgeChanged.emit()
        self.eventsChanged.emit()
        self.historyChanged.emit()
        self.settingsChanged.emit()
        self.playoutModeChanged.emit(str(getattr(self._active_inst, "playoutMode", "AUTO") or "AUTO"))
        self.stopAfterCurrentChanged.emit(bool(getattr(self._active_inst, "stopAfterCurrent", False)))
        self.modeChanged.emit("remote")

    @pyqtSlot('QVariant')
    def connectStreamWithGlobalHardware(self, data):
        if self._active_inst and hasattr(self._active_inst, 'connectStreamWithGlobalHardware'):
            return self._active_inst.connectStreamWithGlobalHardware(data)

    @pyqtSlot()
    def close(self):
        self._disconnect_signals()
        if self._remote_client and hasattr(self._remote_client, "close"):
            try: self._remote_client.close()
            except Exception: pass
        if self._local_backend and hasattr(self._local_backend, "close"):
            try: self._local_backend.close()
            except Exception: pass

    def __getattr__(self, name):
        inst = self.__dict__.get("_active_inst")
        if inst is not None and hasattr(inst, name):
            return getattr(inst, name)
        raise AttributeError(f"'{type(self).__name__}' object has no attribute '{name}'")
