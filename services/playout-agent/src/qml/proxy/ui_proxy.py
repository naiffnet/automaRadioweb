from PyQt6.QtCore import pyqtProperty, pyqtSlot, QObject
from src.qml.proxy.base_proxy import BaseProxyMixin

class UiProxyMixin:
    @pyqtProperty('QVariant', notify=BaseProxyMixin.settingsChanged)
    def settings(self): return getattr(self._active_inst, "settings", {})
    
    @pyqtProperty(str, notify=BaseProxyMixin.explorerPathChanged)
    def explorerPath(self): return getattr(self._active_inst, "explorerPath", "")
    
    @pyqtProperty(str, notify=BaseProxyMixin.settingsChanged)
    def themeName(self): return getattr(self._active_inst, "themeName", "obsidian")
    
    @pyqtProperty(str, notify=BaseProxyMixin.settingsChanged)
    def stationName(self): return getattr(self._active_inst, "stationName", "Radio")
    
    @pyqtProperty(QObject, constant=True)
    def stationService(self): return getattr(self._active_inst, "stationService", None)
    
    @pyqtProperty(QObject, constant=True)
    def streamingService(self): return getattr(self._active_inst, "streamingService", None)
    
    @pyqtProperty(QObject, constant=True)
    def networkService(self): return getattr(self._active_inst, "networkService", None)

    @pyqtProperty(QObject, constant=True)
    def weather_forecast(self): return getattr(self._active_inst, "weather_forecast", None)
    
    @pyqtProperty(QObject, constant=True)
    def player(self): return getattr(self._active_inst, "player", None)

    @pyqtProperty(QObject, constant=True)
    def userService(self): return getattr(self._active_inst, "user_service", None)

    @pyqtProperty(QObject, constant=True)
    def syncService(self): return getattr(self._active_inst, "sync_service", None)

    # --- SLOTS ---
    @pyqtSlot(str, result=int)
    def getRating(self, p): 
        return self._active_inst.getRating(p) if self._active_inst else 0
        
    @pyqtSlot(str, int)
    def setRating(self, p, s): 
        if self._active_inst: self._active_inst.setRating(p, s)

    @pyqtSlot(str, str, str, result=list)
    def listDir(self, path, search="", mode="all"):
        if self._active_inst: return self._active_inst.listDir(path, search, mode) or []
        return []
        
    @pyqtSlot(str, result=str)
    def getParentDir(self, path):
        if self._active_inst: return self._active_inst.getParentDir(path)
        return ""
        
    @pyqtSlot(str, str)
    def addFolderToPlaylist(self, path, mode="random"):
        if self._active_inst: self._active_inst.addFolderToPlaylist(path, mode)
        
    @pyqtSlot(str)
    def playPrelisten(self, path):
        if self._active_inst: self._active_inst.playPrelisten(path)
        
    @pyqtSlot(str)
    def playNow(self, path):
        if self._active_inst: self._active_inst.playNow(path)

    @pyqtSlot(result=str)
    def getCurrentTrackName(self):
        return self._active_inst.getCurrentTrackName() if self._active_inst else ""
        
    @pyqtSlot(result=str)
    def getNextTrackName(self):
        return self._active_inst.getNextTrackName() if self._active_inst else ""

    @pyqtSlot(int, str)
    def setSlotColor(self, idx, color):
        if self._active_inst: self._active_inst.setSlotColor(idx, color)
        
    @pyqtSlot(int)
    @pyqtSlot(int, str)
    def loadSlot(self, idx, path=None):
        if self._active_inst:
            if path is None:
                if hasattr(self._active_inst, "openSlotFileDialog"):
                    self._active_inst.openSlotFileDialog(idx)
            else:
                if hasattr(self._active_inst, "loadSlot"):
                    self._active_inst.loadSlot(idx, path)
        
    @pyqtSlot(int)
    def clearSlot(self, idx):
        if self._active_inst: self._active_inst.clearSlot(idx)

    @pyqtSlot('QVariant')
    def updateSettings(self, data):
        if self._active_inst: self._active_inst.updateSettings(data)

    @pyqtSlot(int)
    def generateTopPlaylist(self, count):
        if self._active_inst: self._active_inst.generateTopPlaylist(count)
        
    @pyqtSlot(int)
    def addRankingSlot(self, rank):
        if self._active_inst: self._active_inst.addRankingSlot(rank)
        
    @pyqtSlot()
    def clearHistory(self):
        if self._active_inst: self._active_inst.clearHistory()
        
    @pyqtSlot()
    def toggleLocutorMode(self):
        if self._active_inst: self._active_inst.toggleLocutorMode()

    @pyqtSlot()
    def openEventFileDialog(self):
        if self._active_inst: self._active_inst.openEventFileDialog()
        
    @pyqtSlot()
    def openLogoDialog(self):
        if self._active_inst: self._active_inst.openLogoDialog()
        
    @pyqtSlot()
    def openAddFilesDialog(self):
        if self._active_inst: self._active_inst.openAddFilesDialog()
        
    @pyqtSlot()
    def openFolderDialog(self):
        if self._active_inst: self._active_inst.openFolderDialog()
        
    @pyqtSlot()
    def openLoadPlaylistDialog(self):
        if self._active_inst: self._active_inst.openLoadPlaylistDialog()
        
    @pyqtSlot()
    def openSavePlaylistDialog(self):
        if self._active_inst: self._active_inst.openSavePlaylistDialog()
        
    @pyqtSlot(int)
    def openSlotFileDialog(self, slot_index):
        if self._active_inst: self._active_inst.openSlotFileDialog(slot_index)
        
    @pyqtSlot()
    def openMasterFolderDialog(self):
        if self._active_inst: self._active_inst.openMasterFolderDialog()

    @pyqtSlot(str)
    def playOverlayFile(self, path):
        if self._active_inst: self._active_inst.playOverlayFile(path)
        
    @pyqtSlot()
    def pauseOverlay(self):
        if self._active_inst: self._active_inst.pauseOverlay()
        
    @pyqtSlot()
    def resumeOverlay(self):
        if self._active_inst: self._active_inst.resumeOverlay()
        
    @pyqtSlot()
    def stopOverlay(self):
        if self._active_inst: self._active_inst.stopOverlay()

    @pyqtSlot(str)
    def setTheme(self, theme):
        if self._active_inst: self._active_inst.setTheme(theme)

    @pyqtSlot()
    def discardThemePreview(self):
        if self._active_inst: self._active_inst.discardThemePreview()
