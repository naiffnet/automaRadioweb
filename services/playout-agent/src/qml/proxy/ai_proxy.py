from PyQt6.QtCore import pyqtProperty, pyqtSlot, QObject
from src.qml.proxy.base_proxy import BaseProxyMixin

class AiProxyMixin:
    @pyqtProperty(QObject, constant=True)
    def weather_forecast(self): return getattr(self._active_inst, "weather_forecast", None)
    
    @pyqtProperty(bool, notify=BaseProxyMixin.newsUpdatingChanged)
    def newsUpdating(self): return getattr(self._active_inst, "newsUpdating", False)

    # --- SLOTS ---
    @pyqtSlot(result=list)
    def getNewsCategories(self): 
        return self._active_inst.getNewsCategories() if self._active_inst else []
        
    @pyqtSlot(str, str, list, str, result=list)
    def getFilteredNews(self, c, k, p, r): 
        return self._active_inst.getFilteredNews(c, k, p, r) if self._active_inst else []
        
    @pyqtSlot()
    def forceNewsUpdate(self): 
        if self._active_inst: self._active_inst.forceNewsUpdate()
        
    @pyqtSlot()
    def updateNewsCache(self):
        if self._active_inst: self._active_inst.updateNewsCache()

    @pyqtSlot(str, str)
    def toggleNewsRead(self, category, news_id):
        if self._active_inst and hasattr(self._active_inst, "toggleNewsRead"):
            self._active_inst.toggleNewsRead(category, news_id)

    @pyqtSlot(str, str)
    def speakSingleNews(self, category, news_id):
        if self._active_inst and hasattr(self._active_inst, "speakSingleNews"):
            self._active_inst.speakSingleNews(category, news_id)

    @pyqtSlot(str, str)
    def deleteNews(self, category, news_id):
        if self._active_inst and hasattr(self._active_inst, "deleteNews"):
            self._active_inst.deleteNews(category, news_id)

    @pyqtSlot(str, str, int)
    def addAiTask(self, t, s, i):
        if self._active_inst: self._active_inst.addAiTask(t, s, i)

    @pyqtSlot(result=list)
    def getEvents(self): 
        return self._active_inst.getEvents() if self._active_inst else []
        
    @pyqtSlot(result=list)
    def getDailyQueue(self): 
        return self._active_inst.getDailyQueue() if self._active_inst else []
        
    @pyqtSlot(result=list)
    def getDailyQueueFull(self): 
        return self._active_inst.getDailyQueueFull() if self._active_inst else []
    
    @pyqtSlot(int)
    def toggleEvent(self, i):
        if self._active_inst: self._active_inst.toggleEvent(i)
        
    @pyqtSlot(int)
    def removeEvent(self, i):
        if self._active_inst: self._active_inst.removeEvent(i)
        
    @pyqtSlot('QVariantMap')
    def addEvent(self, d):
        if self._active_inst: self._active_inst.addEvent(d)
        
    @pyqtSlot(int, 'QVariantMap')
    def updateEvent(self, i, d):
        if self._active_inst: self._active_inst.updateEvent(i, d)
        
    @pyqtSlot(str, result=bool)
    def exportEcadReport(self, p):
        return self._active_inst.exportEcadReport(p) if self._active_inst else False

    @pyqtSlot()
    def playHistoryFact(self):
        if self._active_inst: self._active_inst.playHistoryFact()
        
    @pyqtSlot(result=list)
    def getAiVoices(self):
        return self._active_inst.getAiVoices() if self._active_inst else []
        
    @pyqtSlot(str, str)
    def testVoice(self, voice_id, text):
        if self._active_inst: self._active_inst.testVoice(voice_id, text)

    # --- PROPERTIES FOR PLAYLIST AUTOMATION ---
    @pyqtProperty(bool, notify=BaseProxyMixin.settingsChanged)
    def songAnnouncerEnabled(self):
        return getattr(self._active_inst, "songAnnouncerEnabled", False)

    @pyqtProperty(bool, notify=BaseProxyMixin.settingsChanged)
    def vinhetasEnabled(self):
        return getattr(self._active_inst, "vinhetasEnabled", False)

    @pyqtProperty(str, notify=BaseProxyMixin.settingsChanged)
    def vinhetasPath(self):
        return getattr(self._active_inst, "vinhetasPath", "")

    @pyqtProperty(bool, notify=BaseProxyMixin.settingsChanged)
    def carimbosEnabled(self):
        return getattr(self._active_inst, "carimbosEnabled", False)

    @pyqtProperty(str, notify=BaseProxyMixin.settingsChanged)
    def carimbosPath(self):
        return getattr(self._active_inst, "carimbosPath", "")

    @pyqtProperty(int, notify=BaseProxyMixin.settingsChanged)
    def carimbosOffset(self):
        val = getattr(self._active_inst, "carimbosOffset", 5)
        try: return int(val) if val is not None else 5
        except: return 5

    @pyqtSlot(str, bool)
    def pickSettingPath(self, key, folder):
        if self._active_inst and hasattr(self._active_inst, "pickSettingPath"):
            self._active_inst.pickSettingPath(key, folder)

    @pyqtSlot(str)
    def previewComposition(self, prefix):
        if self._active_inst and hasattr(self._active_inst, "previewComposition"):
            self._active_inst.previewComposition(prefix)

    @pyqtSlot(str, float)
    def previewVoice(self, voice, speed):
        if self._active_inst and hasattr(self._active_inst, "previewVoice"):
            self._active_inst.previewVoice(voice, speed)

    @pyqtSlot(result=bool)
    def isPreviewBusy(self):
        return bool(self._active_inst and hasattr(self._active_inst, "isPreviewBusy") and self._active_inst.isPreviewBusy())

    @pyqtSlot(str)
    def previewPath(self, path):
        if self._active_inst and hasattr(self._active_inst, "previewPath"):
            self._active_inst.previewPath(path)

    # --- SLOTS FOR PLAYLIST AUTOMATION DIALOGS ---
    @pyqtSlot()
    def openVinhetaFileDialog(self):
        if self._active_inst and hasattr(self._active_inst, "openVinhetaFileDialog"):
            self._active_inst.openVinhetaFileDialog()

    @pyqtSlot()
    def openVinhetaFolderDialog(self):
        if self._active_inst and hasattr(self._active_inst, "openVinhetaFolderDialog"):
            self._active_inst.openVinhetaFolderDialog()

    @pyqtSlot()
    def openCarimboFileDialog(self):
        if self._active_inst and hasattr(self._active_inst, "openCarimboFileDialog"):
            self._active_inst.openCarimboFileDialog()

    @pyqtSlot()
    def openCarimboFolderDialog(self):
        if self._active_inst and hasattr(self._active_inst, "openCarimboFolderDialog"):
            self._active_inst.openCarimboFolderDialog()
