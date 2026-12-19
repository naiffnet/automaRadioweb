"""
=====================================================================
NOME DO MÓDULO: SettingsController
DESCRIÇÃO: Ponte entre as propriedades de configuração do QML e o disco.
RESPONSABILIDADE: Expor @pyqtProperty para a interface gráfica.
MANUTENÇÃO: Limite este arquivo a lógica de exposição e validação simples.
=====================================================================
"""

from PyQt6.QtCore import QObject, pyqtProperty, pyqtSignal, pyqtSlot


class SettingsController(QObject):
    settingsChanged = pyqtSignal()

    def __init__(self, settings_service, parent=None):
        super().__init__(parent)
        self.svc = settings_service

    # --- Propriedades Gerais ---
    @pyqtProperty(str, notify=settingsChanged)
    def masterFolder(self): return self.svc.get("masterFolder", "")

    @pyqtProperty(str, notify=settingsChanged)
    def stationName(self): return self.svc.get("stationName", "MediaPlayout")

    @pyqtProperty(str, notify=settingsChanged)
    def stationLogo(self): return self.svc.get("stationLogo", "")

    @pyqtProperty(str, notify=settingsChanged)
    def themeName(self): return self.svc.get("themeName", "obsidian")

    # --- Áudio ---
    @pyqtProperty(str, notify=settingsChanged)
    def audioMode(self): return self.svc.get("audioMode", "auto")

    @pyqtProperty(float, notify=settingsChanged)
    def audioPreamp(self): return self.svc.get("audioPreamp", 0.0)

    # --- IA Radio ---
    @pyqtProperty(bool, notify=settingsChanged)
    def aiEnabled(self): return self.svc.get("aiEnabled", True)

    @pyqtProperty(bool, notify=settingsChanged)
    def weatherEnabled(self): return self.svc.get("weatherEnabled", True)

    @pyqtProperty(str, notify=settingsChanged)
    def weatherCity(self): return self.svc.get("weatherCity", "São Paulo")

    @pyqtSlot('QVariant')
    def update(self, data):
        """Atualiza múltiplos campos e salva no disco"""
        if hasattr(data, 'toVariant'): data = data.toVariant()
        if isinstance(data, dict):
            self.svc.save(data)
            self.settingsChanged.emit()
            return True
        return False

    # Nota: Adicionar as demais 50+ propriedades de forma agrupada se necessário
    # para não ultrapassar 500 linhas neste arquivo.
