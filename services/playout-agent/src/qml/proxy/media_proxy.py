from PyQt6.QtCore import pyqtProperty, pyqtSlot
from src.qml.proxy.base_proxy import BaseProxyMixin

class MediaProxyMixin:
    @pyqtProperty(str, notify=BaseProxyMixin.currentTrackChanged)
    def currentTrack(self): return getattr(self._active_inst, "currentTrack", "")
    
    @pyqtProperty(str, notify=BaseProxyMixin.currentTrackChanged)
    def currentTrackPath(self): return getattr(self._active_inst, "currentTrackPath", "")
    
    @pyqtProperty(str, notify=BaseProxyMixin.currentTrackChanged)
    def currentArtist(self): return getattr(self._active_inst, "currentArtist", "")
    
    @pyqtProperty(bool, notify=BaseProxyMixin.playerStateChanged)
    def isPlaying(self): return getattr(self._active_inst, "isPlaying", False)
    
    @pyqtProperty(bool, notify=BaseProxyMixin.playerStateChanged)
    def isPaused(self): return getattr(self._active_inst, "isPaused", False)
    
    @pyqtProperty(int, notify=BaseProxyMixin.playPositionChanged)
    def playPosition(self): return getattr(self._active_inst, "playPosition", 0)
    
    @pyqtProperty(int, notify=BaseProxyMixin.playPositionChanged)
    def duration(self): return getattr(self._active_inst, "duration", 0)
    
    @pyqtProperty(int, notify=BaseProxyMixin.currentTrackChanged)
    def currentIndex(self): return getattr(self._active_inst, "currentIndex", -1)
    
    @pyqtProperty('QVariant', notify=BaseProxyMixin.playlistChanged)
    def playlistModel(self): return getattr(self._active_inst, "playlistModel", None)
    
    @pyqtProperty(str, notify=BaseProxyMixin.currentTrackChanged)
    def nextTrackName(self): return getattr(self._active_inst, "nextTrackName", "")
    
    @pyqtProperty(bool, notify=BaseProxyMixin.controlsLockedChanged)
    def controlsLocked(self): return getattr(self._active_inst, "controlsLocked", False)

    @pyqtProperty(int, notify=BaseProxyMixin.cartridgeActiveIndexChanged)
    def cartridgeActiveIndex(self): return getattr(self._active_inst, "cartridgeActiveIndex", -1)
    
    @pyqtProperty(float, notify=BaseProxyMixin.cartridgeProgressChanged)
    def cartridgeProgress(self): return getattr(self._active_inst, "cartridgeProgress", 0.0)

    # Modo de operação AUTO / ASSIST / MANUAL (P3-3). Sem isto o QML lia "undefined".
    @pyqtProperty(str, notify=BaseProxyMixin.playoutModeChanged)
    def playoutMode(self): return getattr(self._active_inst, "playoutMode", "AUTO") or "AUTO"

    @pyqtSlot(str, result=bool)
    def setPlayoutMode(self, mode):
        if self._active_inst and hasattr(self._active_inst, "setPlayoutMode"):
            return bool(self._active_inst.setPlayoutMode(mode))
        return False

    @pyqtProperty(bool, notify=BaseProxyMixin.stopAfterCurrentChanged)
    def stopAfterCurrent(self): return bool(getattr(self._active_inst, "stopAfterCurrent", False))

    @pyqtSlot()
    def toggleStopAfterCurrent(self):
        if self._active_inst and hasattr(self._active_inst, "toggleStopAfterCurrent"):
            self._active_inst.toggleStopAfterCurrent()

    @pyqtSlot(bool)
    def setControlsLocked(self, locked):
        if self._active_inst and hasattr(self._active_inst, "setControlsLocked"):
            self._active_inst.setControlsLocked(bool(locked))

    # --- SLOTS ---
    @pyqtSlot()
    def play(self): 
        if self._active_inst: self._active_inst.play()
        
    @pyqtSlot()
    def pause(self): 
        if self._active_inst: self._active_inst.pause()
        
    @pyqtSlot()
    def stop(self): 
        if self._active_inst: self._active_inst.stop()
        
    @pyqtSlot()
    def next(self): 
        if self._active_inst: self._active_inst.next()
        
    @pyqtSlot()
    def previous(self): 
        if self._active_inst: self._active_inst.previous()
        
    @pyqtSlot(int)
    def playSlot(self, i): 
        if self._active_inst: self._active_inst.playSlot(i)
        
    @pyqtSlot(int)
    def playIndex(self, idx):
        if self._active_inst: self._active_inst.playIndex(idx)
        
    @pyqtSlot(int)
    def requestSeek(self, p): 
        if self._active_inst:
            if hasattr(self._active_inst, "requestSeek"):
                self._active_inst.requestSeek(p)
            elif hasattr(self._active_inst, "seek"):
                self._active_inst.seek(p)
        
    @pyqtSlot(str)
    def addToPlaylist(self, path):
        if self._active_inst: self._active_inst.addToPlaylist(path)

    @pyqtSlot(str, str, str, str)
    def completeAdd(self, path, category, item_type, mode):
        if self._active_inst: self._active_inst.completeAdd(path, category, item_type, mode)

    @pyqtSlot(int, str)
    def updateItemCategory(self, index, category):
        if self._active_inst: self._active_inst.updateItemCategory(index, category)

    @pyqtSlot(int, str, str, result=bool)
    def setItemFixedTime(self, index, time_text, mode):
        if self._active_inst and hasattr(self._active_inst, "setItemFixedTime"):
            return bool(self._active_inst.setItemFixedTime(index, time_text, mode))
        return False

    @pyqtSlot(int)
    def clearItemFixedTime(self, index):
        if self._active_inst and hasattr(self._active_inst, "clearItemFixedTime"):
            self._active_inst.clearItemFixedTime(index)

    # --- Decks (layout Pro 2, UI-2) ---
    @pyqtSlot(result=int)
    def getNextIndex(self):
        if self._active_inst and hasattr(self._active_inst, "getNextIndex"):
            return int(self._active_inst.getNextIndex())
        return -1

    @pyqtSlot(int, result='QVariant')
    def getDeckInfo(self, index):
        if self._active_inst and hasattr(self._active_inst, "getDeckInfo"):
            return self._active_inst.getDeckInfo(index)
        return {"valid": False, "index": index}

    @pyqtProperty(str, notify=BaseProxyMixin.overlayDeckChanged)
    def overlayDeckPath(self): return getattr(self._active_inst, "overlayDeckPath", "") or ""

    @pyqtSlot(str, result=bool)
    def setOverlayDeckPath(self, path):
        if self._active_inst and hasattr(self._active_inst, "setOverlayDeckPath"):
            return bool(self._active_inst.setOverlayDeckPath(path))
        return False

    @pyqtSlot(result=bool)
    def playOverlayDeck(self):
        if self._active_inst and hasattr(self._active_inst, "playOverlayDeck"):
            return bool(self._active_inst.playOverlayDeck())
        return False

    @pyqtSlot()
    def openOverlayDeckDialog(self):
        if self._active_inst and hasattr(self._active_inst, "openOverlayDeckDialog"):
            self._active_inst.openOverlayDeckDialog()

    # --- Barra "Inserir" da playlist (UI-3) ---
    @pyqtSlot(str, str, int, result=bool)
    def insertFileAt(self, path, category, index):
        if self._active_inst and hasattr(self._active_inst, "insertFileAt"):
            return bool(self._active_inst.insertFileAt(path, category, index))
        return False

    @pyqtSlot(str, bool, int, result=bool)
    def dropItemToPlaylist(self, path, is_folder, index=-1):
        if self._active_inst and hasattr(self._active_inst, "dropItemToPlaylist"):
            return bool(self._active_inst.dropItemToPlaylist(path, bool(is_folder), int(index)))
        return False

    @pyqtSlot(str, int)
    def openInsertFileDialog(self, category, index):
        if self._active_inst and hasattr(self._active_inst, "openInsertFileDialog"):
            self._active_inst.openInsertFileDialog(category, index)

    @pyqtSlot(str, int, result=bool)
    def insertSpokenText(self, text, index):
        if self._active_inst and hasattr(self._active_inst, "insertSpokenText"):
            return bool(self._active_inst.insertSpokenText(text, index))
        return False

    # --- Editor de cues (P2-4): sem isto o diálogo não conseguia ler nem salvar ---
    @pyqtSlot(str, result='QVariant')
    def getCuePoints(self, path):
        if self._active_inst and hasattr(self._active_inst, "getCuePoints"):
            return self._active_inst.getCuePoints(path) or {}
        return {}

    @pyqtSlot(str)
    def requestDeckWaveform(self, path):
        if self._active_inst and hasattr(self._active_inst, "requestDeckWaveform"):
            self._active_inst.requestDeckWaveform(path)

    @pyqtSlot(int, int, result=bool)
    def setItemStartMs(self, index, ms):
        if self._active_inst and hasattr(self._active_inst, "setItemStartMs"):
            return bool(self._active_inst.setItemStartMs(index, ms))
        return False

    @pyqtSlot(str, int, result=list)
    def getWaveform(self, path, points):
        if self._active_inst and hasattr(self._active_inst, "getWaveform"):
            return self._active_inst.getWaveform(path, points) or []
        return []

    @pyqtSlot(str, int, int, int, result=bool)
    def saveCuePoints(self, path, cue_in_ms, intro_ms, segue_ms):
        if self._active_inst and hasattr(self._active_inst, "saveCuePoints"):
            return bool(self._active_inst.saveCuePoints(path, cue_in_ms, intro_ms, segue_ms))
        return False

    @pyqtSlot(int, result=bool)
    def isItemFixedTime(self, index):
        if self._active_inst and hasattr(self._active_inst, "isItemFixedTime"):
            return bool(self._active_inst.isItemFixedTime(index))
        return False

    @pyqtSlot(int)
    def removeFromPlaylist(self, index):
        if self._active_inst: self._active_inst.removeFromPlaylist(index)
        
    @pyqtSlot(int, int)
    def moveInPlaylist(self, f, t):
        if self._active_inst: self._active_inst.moveInPlaylist(f, t)
        
    @pyqtSlot(result=list)
    def getHistory(self): 
        return self._active_inst.getHistory() if self._active_inst else []
        
    @pyqtSlot(result=list)
    def getCartridges(self): 
        return self._active_inst.getCartridges() if self._active_inst else []

    # --- Cartucheira multipágina e Hook (UI-5 / P2-7) ---
    @pyqtSlot(int)
    def stopSlot(self, i):
        if self._active_inst and hasattr(self._active_inst, "stopSlot"):
            self._active_inst.stopSlot(i)

    @pyqtSlot(int)
    def setCartridgePage(self, page):
        if self._active_inst and hasattr(self._active_inst, "setCartridgePage"):
            self._active_inst.setCartridgePage(page)

    @pyqtSlot(bool)
    def setCartridgeHookMode(self, enabled):
        if self._active_inst and hasattr(self._active_inst, "setCartridgeHookMode"):
            self._active_inst.setCartridgeHookMode(enabled)

    @pyqtSlot(result=int)
    def getCartridgePage(self):
        if self._active_inst and hasattr(self._active_inst, "getCartridgePage"):
            return int(self._active_inst.getCartridgePage())
        return 0

    @pyqtSlot(result=int)
    def getCartridgePageCount(self):
        if self._active_inst and hasattr(self._active_inst, "getCartridgePageCount"):
            return int(self._active_inst.getCartridgePageCount())
        return 5

    @pyqtSlot(result=bool)
    def getCartridgeHookMode(self):
        if self._active_inst and hasattr(self._active_inst, "getCartridgeHookMode"):
            return bool(self._active_inst.getCartridgeHookMode())
        return False

    @pyqtSlot(result=list)
    def getCartridgePageNames(self):
        if self._active_inst and hasattr(self._active_inst, "getCartridgePageNames"):
            return self._active_inst.getCartridgePageNames() or []
        return ["Efeitos", "Vinhetas", "Programa", "Página 4", "Página 5"]

    # --- Biblioteca (UI-4) e Status do sistema (UI-6) ---
    @pyqtSlot(result=list)
    def getLibraryCategories(self):
        if self._active_inst and hasattr(self._active_inst, "getLibraryCategories"):
            return self._active_inst.getLibraryCategories() or []
        return ["Todas"]

    @pyqtSlot(str, str, result=list)
    def searchLibraryByCategory(self, category, query):
        if self._active_inst and hasattr(self._active_inst, "searchLibraryByCategory"):
            return self._active_inst.searchLibraryByCategory(category, query) or []
        return []

    @pyqtSlot(result='QVariant')
    def getSystemStatus(self):
        if self._active_inst and hasattr(self._active_inst, "getSystemStatus"):
            return self._active_inst.getSystemStatus() or {}
        return {}
        
    @pyqtSlot(result=list)
    def getTopRanking(self): 
        return self._active_inst.getTopRanking() if self._active_inst else []
