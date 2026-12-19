"""
═══════════════════════════════════════════════════════════════════════════════
                    METADATA SERVICE - Qualificações (Estrelas)
═══════════════════════════════════════════════════════════════════════════════

Gerencia o arquivo de curadoria manual (notas de 1 a 5 estrelas) das músicas.
"""

import json
import os
from datetime import datetime
from typing import Any, Dict, Optional

from PyQt6.QtCore import QObject, pyqtSignal
from src.utils.audio_utils import safe_log


class MetadataService(QObject):
    """Serviço para gerenciar notas e metadados de usuário para a biblioteca"""
    
    ratingChanged = pyqtSignal(str, int)  # (path, score)

    def __init__(self, data_path: str = "data/library_metadata.json"):
        super().__init__()
        self._data_path = data_path
        self._ratings: Dict[str, int] = {}
        self._metadata: Dict[str, Dict[str, Any]] = {}
        self.load()

    def load(self):
        """Carrega os dados do arquivo JSON"""
        if not os.path.exists(self._data_path):
            os.makedirs(os.path.dirname(self._data_path), exist_ok=True)
            self._save_empty()
            return

        try:
            with open(self._data_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                self._ratings = data.get("ratings", {})
                self._metadata = data.get("metadata", {})
                safe_log(f"[MetadataService] {len(self._ratings)} qualificações carregadas.")
        except Exception as e:
            safe_log(f"[MetadataService] Erro ao carregar metadados: {e}")
            self._ratings = {}
            self._metadata = {}

    def save(self):
        """Salva os dados no arquivo JSON"""
        try:
            data = {
                "version": "1.0",
                "last_update": datetime.now().isoformat(),
                "ratings": self._ratings,
                "metadata": self._metadata
            }
            with open(self._data_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
        except Exception as e:
            safe_log(f"[MetadataService] Erro ao salvar metadados: {e}")

    def _save_empty(self):
        self._ratings = {}
        self._metadata = {}
        self.save()

    def get_rating(self, path: str) -> int:
        """Retorna a nota de uma música (0-5)"""
        # Normalização de path para evitar duplicatas por causa de barras
        norm_path = path.replace("\\", "/")
        return self._ratings.get(norm_path, 0)

    def set_rating(self, path: str, score: int) -> bool:
        """Define a nota de uma música e salva"""
        if not (0 <= score <= 5):
            return False
        
        norm_path = path.replace("\\", "/")
        self._ratings[norm_path] = score
        
        # Atualiza timestamp de última modificação para este item
        if norm_path not in self._metadata:
            self._metadata[norm_path] = {}
        self._metadata[norm_path]["rated_at"] = datetime.now().isoformat()
        
        self.save()
        self.ratingChanged.emit(norm_path, score)
        
        # Sincronização em Segundo Plano (Tags no Arquivo) 🔄
        import threading

        from src.utils.media import set_file_rating
        threading.Thread(
            target=set_file_rating, 
            args=(path, score), 
            daemon=True
        ).start()
        
        safe_log(f"[MetadataService] Nota {score} atribuída e sincronizada para: {os.path.basename(norm_path)}")
        return True
