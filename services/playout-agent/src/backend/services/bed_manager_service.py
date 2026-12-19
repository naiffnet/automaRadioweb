import os
import random
import shutil
from typing import Dict, List

from PyQt6.QtCore import QObject, pyqtSignal, pyqtSlot


class BedManagerService(QObject):
    """
    Serviço responsável por gerenciar trilhas de fundo (beds).
    Permite listar, importar e excluir arquivos da pasta data/beds/news.
    """

    bedsChanged = pyqtSignal()

    def __init__(self, beds_dir: str = "data/beds/news"):
        super().__init__()
        self.beds_dir = os.path.join(os.getcwd(), beds_dir)
        os.makedirs(self.beds_dir, exist_ok=True)

    @pyqtSlot(result=list)
    def list_beds(self) -> List[Dict[str, str]]:
        """Retorna lista de arquivos de trilha disponíveis"""
        beds = []
        if not os.path.exists(self.beds_dir):
            return beds

        for filename in os.listdir(self.beds_dir):
            if filename.lower().endswith(('.mp3', '.wav', '.m4a')):
                path = os.path.join(self.beds_dir, filename)
                size = os.path.getsize(path)
                beds.append({
                    "name": filename,
                    "path": path,
                    "size": f"{size / 1024 / 1024:.1f} MB"
                })
        return beds

    @pyqtSlot(str, result=bool)
    def import_bed(self, source_path: str) -> bool:
        """Copia um arquivo externo para a pasta de trilhas"""
        try:
            # Remove prefixo file:/// se presente (comum em QML)
            if source_path.startswith("file:///"):
                source_path = source_path[8:]
            elif source_path.startswith("file:"):
                source_path = source_path[5:]

            # Corrige caminhos no Windows se necessário
            if os.name == 'nt' and source_path.startswith('/') and source_path[2] == ':':
                source_path = source_path[1:]

            if not os.path.exists(source_path):
                print(f"[BedManager] Erro: Arquivo fonte não existe: {source_path}")
                return False

            filename = os.path.basename(source_path)
            dest_path = os.path.join(self.beds_dir, filename)

            shutil.copy2(source_path, dest_path)
            print(f"[BedManager] Importado com sucesso: {filename}")
            self.bedsChanged.emit()
            return True
        except Exception as e:
            print(f"[BedManager] Erro ao importar: {e}")
            return False

    @pyqtSlot(str, result=str)
    def get_random_bed(self, category: str = None) -> str:
        """Sorteia uma trilha aleatória. No momento ignora a categoria e usa a pasta news."""
        try:
            beds = []
            if not os.path.exists(self.beds_dir):
                return ""

            for filename in os.listdir(self.beds_dir):
                if filename.lower().endswith(('.mp3', '.wav', '.m4a')):
                    beds.append(os.path.join(self.beds_dir, filename))

            if not beds:
                return ""

            return random.choice(beds)
        except Exception as e:
            print(f"[BedManager] Erro ao sortear trilha: {e}")
            return ""

    @pyqtSlot(str, result=bool)
    def delete_bed(self, filename: str) -> bool:
        """Remove um arquivo de trilha"""
        try:
            path = os.path.join(self.beds_dir, filename)
            if os.path.exists(path):
                os.remove(path)
                self.bedsChanged.emit()
                return True
            return False
        except Exception as e:
            print(f"[BedManager] Erro ao excluir: {e}")
            return False
