import socketio
from PyQt6.QtCore import QObject, pyqtProperty, pyqtSignal, pyqtSlot
from src.backend.models import PlaylistModel

class RemoteBackendProxyMinimal(QObject):
    playerStateChanged = pyqtSignal()
    settingsChanged = pyqtSignal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._playlist_model = PlaylistModel(self)
    
    @pyqtProperty(bool, notify=playerStateChanged)
    def isPlaying(self): return False
    
    @pyqtProperty(QObject, notify=settingsChanged)
    def settings(self): return self

    @pyqtSlot()
    def initialize(self): pass
    @pyqtSlot()
    def close(self): pass
