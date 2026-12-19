"""
═══════════════════════════════════════════════════════════════════════════════
                     TEASER SERVICE - Gerador de Teasers Musicais
═══════════════════════════════════════════════════════════════════════════════

Serviço para gerar teasers/previews de músicas de forma inteligente.
Encontra o trecho mais energético (refrão/clímax) e extrai com fades.
"""

import hashlib
import os
from typing import List, Optional

from pydub import AudioSegment
from PyQt6.QtCore import QObject, pyqtSignal, pyqtSlot

from src.audio.engineer import AudioEngineer


class TeaserService(QObject):
    """
    Serviço de geração inteligente de teasers musicais.
    
    Funcionalidades:
    - Teaser padrão: 20s do trecho mais energético
    - Mini teaser: 8s do clímax (para vinhetas/chamadas)
    - Preview: primeiros 30s com fade out
    """

    teaserGenerated = pyqtSignal(str)  # Caminho do teaser gerado
    teaserError = pyqtSignal(str)      # Mensagem de erro
    statusChanged = pyqtSignal(str)    # Status de progresso

    CACHE_DIR = os.path.join("data", "cache", "teasers")

    def __init__(self, parent: Optional[QObject] = None):
        super().__init__(parent)
        self._engineer = AudioEngineer()
        os.makedirs(self.CACHE_DIR, exist_ok=True)
        print("[TeaserService] Inicializado")

    def _cache_path(self, file_path: str, suffix: str = "teaser") -> str:
        file_hash = hashlib.md5(file_path.encode()).hexdigest()
        return os.path.join(self.CACHE_DIR, f"{suffix}_{file_hash}.mp3")

    @pyqtSlot(str, result=str)
    def generateTeaser(self, file_path: str) -> str:
        """Gera teaser de 20s do trecho mais energético (refrão)."""
        return self._generate(file_path, duration_s=20, fade_ms=500, suffix="teaser")

    @pyqtSlot(str, result=str)
    def generateMiniTeaser(self, file_path: str) -> str:
        """Gera mini teaser de 8s do clímax (para vinhetas/chamadas)."""
        return self._generate(file_path, duration_s=8, fade_ms=300, suffix="mini")

    @pyqtSlot(str, result=str)
    def generatePreview(self, file_path: str) -> str:
        """Gera preview dos primeiros 30s com fade out."""
        if not os.path.exists(file_path):
            return ""
        cache = self._cache_path(file_path, "preview")
        if os.path.exists(cache):
            return cache
        try:
            audio = AudioSegment.from_file(file_path)
            preview = audio[:30000]  # Primeiros 30s
            preview = preview.fade_out(1000)  # Fade out suave de 1s
            change = -14.0 - preview.dBFS
            preview = preview.apply_gain(change)
            preview.export(cache, format="mp3", bitrate="192k")
            self.teaserGenerated.emit(cache)
            return cache
        except Exception as e:
            self.teaserError.emit(str(e))
            return ""

    @pyqtSlot(str, result=list)
    def getEnergyProfile(self, file_path: str) -> List[float]:
        """Retorna perfil de energia normalizado (0-1) para visualização no QML."""
        energy_map = self._engineer.analyze_energy_map(file_path, chunk_ms=1000)
        if not energy_map:
            return []
        energies = [e["energy"] for e in energy_map]
        min_e = min(energies)
        max_e = max(energies)
        rng = max_e - min_e if max_e != min_e else 1
        return [(e - min_e) / rng for e in energies]

    def _generate(self, file_path: str, duration_s: int, fade_ms: int, suffix: str) -> str:
        if not os.path.exists(file_path):
            return ""
        cache = self._cache_path(file_path, suffix)
        if os.path.exists(cache):
            return cache
        try:
            self.statusChanged.emit(f"Gerando {suffix}...")
            result = self._engineer.generate_teaser(file_path, duration_s, fade_ms)
            if result:
                # Renomeia para cache correto
                if result != cache:
                    import shutil
                    shutil.copy2(result, cache)
                self.teaserGenerated.emit(cache)
                self.statusChanged.emit("Pronto!")
                return cache
            return ""
        except Exception as e:
            self.teaserError.emit(str(e))
            return ""

    @pyqtSlot()
    def clearCache(self):
        """Limpa cache de teasers."""
        try:
            for f in os.listdir(self.CACHE_DIR):
                os.remove(os.path.join(self.CACHE_DIR, f))
            print("[TeaserService] Cache limpo")
        except Exception as e:
            print(f"[TeaserService] Erro ao limpar cache: {e}")
