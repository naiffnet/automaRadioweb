from PyQt6.QtCore import pyqtProperty, pyqtSlot, QObject
from src.qml.proxy.base_proxy import BaseProxyMixin

class AudioProxyMixin:
    @pyqtProperty(bool, notify=BaseProxyMixin.locutorModeChanged)
    def isLocutorMode(self):
        return getattr(self._active_inst, "isLocutorMode", False)
        
    @isLocutorMode.setter
    def isLocutorMode(self, v):
        if self._active_inst:
            if hasattr(self._active_inst, "setLocutorMode"):
                self._active_inst.setLocutorMode(v)
            else:
                self._active_inst.isLocutorMode = v

    @pyqtProperty(int, notify=BaseProxyMixin.playerStateChanged)
    def volume(self): return getattr(self._active_inst, "volume", 100)
    
    @pyqtProperty(QObject, constant=True)
    def audioEngineer(self): return getattr(self._active_inst, "audioEngineer", None)
    
    @pyqtProperty('QVariant', notify=BaseProxyMixin.inputDevicesChanged)
    def inputDevices(self): return getattr(self._active_inst, "inputDevices", [])
    
    @pyqtProperty(str, notify=BaseProxyMixin.streamingErrorChanged)
    def streamingError(self): return getattr(self._active_inst, "streamingError", "")

    # --- SLOTS ---
    @pyqtSlot(int)
    def setVolume(self, v): 
        if self._active_inst: self._active_inst.setVolume(v)
        
    @pyqtSlot(result=list)
    def getLiveLevels(self): 
        return self._active_inst.getLiveLevels() if self._active_inst else [0.0, 0.0]
        
    @pyqtSlot()
    def refreshAudioDevices(self): 
        if self._active_inst: self._active_inst.refreshAudioDevices()
        
    @pyqtSlot(result=list)
    def getAudioDevices(self):
        return self._active_inst.getAudioDevices() if self._active_inst else []
        
    @pyqtSlot(result=str)
    def getPlaylistOutputDevice(self):
        return self._active_inst.getPlaylistOutputDevice() if self._active_inst else ""
        
    @pyqtSlot(str)
    def setPlaylistOutputDevice(self, device_id):
        if self._active_inst: self._active_inst.setPlaylistOutputDevice(device_id)
        
    @pyqtSlot(result=str)
    def getMicrophoneDevice(self):
        if self._active_inst: return self._active_inst.getMicrophoneDevice() or ""
        return ""

    # Prelisten
    @pyqtSlot(result=bool)
    def isPrelistenPlaying(self): 
        return self._active_inst.isPrelistenPlaying() if self._active_inst else False
        
    @pyqtSlot(result=int)
    def getPrelistenPosition(self): 
        return self._active_inst.getPrelistenPosition() if self._active_inst else 0
        
    @pyqtSlot(result=int)
    def getPrelistenDuration(self): 
        return self._active_inst.getPrelistenDuration() if self._active_inst else 1
        
    @pyqtSlot(result=str)
    def getPrelistenFile(self): 
        return self._active_inst.getPrelistenFile() if self._active_inst else ""
        
    @pyqtSlot(result=list)
    def getPrelistenDevices(self):
        return self._active_inst.getPrelistenDevices() if self._active_inst else []
        
    @pyqtSlot(result=int)
    def getPrelistenDeviceId(self):
        return self._active_inst.getPrelistenDeviceId() if self._active_inst else 0
        
    @pyqtSlot(int)
    def setPrelistenDevice(self, i):
        if self._active_inst: self._active_inst.setPrelistenDevice(i)
        
    # Microfones (mixer) e FONE 2
    @pyqtSlot(result=list)
    def getMicConfig(self): return self._active_inst.getMicConfig() if self._active_inst and hasattr(self._active_inst, "getMicConfig") else []

    @pyqtSlot(result=list)
    def getInputDeviceNames(self): return self._active_inst.getInputDeviceNames() if self._active_inst and hasattr(self._active_inst, "getInputDeviceNames") else []

    @pyqtSlot(result=list)
    def getMicLevels(self): return self._active_inst.getMicLevels() if self._active_inst and hasattr(self._active_inst, "getMicLevels") else []

    @pyqtSlot(result=bool)
    def isMicSpeaking(self): return bool(self._active_inst and hasattr(self._active_inst, "isMicSpeaking") and self._active_inst.isMicSpeaking())

    @pyqtSlot()
    def stopPrelisten(self):
        if self._active_inst: self._active_inst.stopPrelisten()
        
    @pyqtSlot()
    def pausePrelisten(self): 
        if self._active_inst: self._active_inst.pausePrelisten()
        
    @pyqtSlot()
    def resumePrelisten(self): 
        if self._active_inst: self._active_inst.resumePrelisten()
        
    @pyqtSlot(int)
    def seekPrelisten(self, v): 
        if self._active_inst: self._active_inst.seekPrelisten(v)

    # Engineering Effects
    @pyqtSlot(float)
    def setPreamp(self, v):
        if self._active_inst: self._active_inst.setPreamp(v)
        
    @pyqtSlot(bool)
    def setLowCut(self, b):
        if self._active_inst: self._active_inst.setLowCut(b)
        
    @pyqtSlot(bool)
    def setEnhancer(self, b):
        if self._active_inst: self._active_inst.setEnhancer(b)
        
    @pyqtSlot(bool)
    def setDesser(self, b):
        if self._active_inst: self._active_inst.setDesser(b)
        
    @pyqtSlot(int, float)
    def setEqBand(self, i, v):
        if self._active_inst: self._active_inst.setEqBand(i, v)
        
    @pyqtSlot('QVariantList')
    def setManualEqBands(self, bands):
        if self._active_inst: self._active_inst.setManualEqBands(bands)
