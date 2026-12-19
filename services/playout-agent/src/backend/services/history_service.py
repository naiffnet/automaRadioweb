import csv
import os
from datetime import datetime
from typing import Any, Dict, List, Optional

from PyQt6.QtCore import QObject, pyqtSignal
from src.utils.audio_utils import safe_log

LOGS_DIR = "logs"
HISTORY_FILE = os.path.join(LOGS_DIR, "playback_history.csv")


class HistoryService(QObject):
    """Serviço responsável pelo histórico de reprodução com persistência física."""

    changed = pyqtSignal()

    def __init__(self, parent: Optional[QObject] = None) -> None:
        super().__init__(parent)
        self._history: List[Dict[str, Any]] = []
        self._ensure_logs_dir()
        self._load_from_csv()

    def _ensure_logs_dir(self):
        if not os.path.exists(LOGS_DIR):
            os.makedirs(LOGS_DIR, exist_ok=True)

    def _load_from_csv(self):
        """Carrega as últimas 100 entradas do CSV para a memória."""
        if not os.path.exists(HISTORY_FILE):
            return
        
        try:
            with open(HISTORY_FILE, mode='r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                rows = list(reader)
                # Pega os últimos 100
                self._history = rows[-100:]
                self._history.reverse() # Mais recente primeiro na UI
        except Exception as e:
            safe_log(f"[HistoryService] Erro ao carregar CSV: {e}")

    @property
    def items(self) -> List[Dict[str, Any]]:
        return self._history

    @property
    def count(self) -> int:
        return len(self._history)

    def add_entry(self, title: str, artist: str, path: str, isrc: str = "", album: str = "") -> None:
        """Adiciona entrada, salva no CSV e notifica UI."""
        now = datetime.now()
        entry: Dict[str, Any] = {
            'date': now.strftime('%Y-%m-%d'),
            'time': now.strftime('%H:%M:%S'),
            'title': title,
            'artist': artist or 'Desconhecido',
            'isrc': isrc,
            'album': album,
            'path': path
        }
        
        # 1. Memória (UI)
        self._history.insert(0, entry)
        if len(self._history) > 100:
            self._history = self._history[:100]
        
        # 2. Persistência Física
        self._append_to_csv(entry)
        
        
        self.changed.emit()
        safe_log(f"[HistoryService] LOG: {entry['date']} {entry['time']} - {entry['artist']} - {entry['title']}")

    def _append_to_csv(self, entry: Dict[str, Any]):
        file_exists = os.path.exists(HISTORY_FILE)
        try:
            with open(HISTORY_FILE, mode='a', encoding='utf-8', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=entry.keys())
                if not file_exists:
                    writer.writeheader()
                writer.writerow(entry)
        except Exception as e:
            safe_log(f"[HistoryService] Erro ao gravar CSV: {e}")

    def export_ecad_report(self, target_path: str) -> bool:
        """Gera um relatório profissional formatado para o Ecad."""
        if not os.path.exists(HISTORY_FILE):
            return False
            
        try:
            # No futuro podemos filtrar por data aqui
            import shutil
            shutil.copy2(HISTORY_FILE, target_path)
            safe_log(f"[HistoryService] Relatório Ecad exportado: {target_path}")
            return True
        except Exception as e:
            safe_log(f"[HistoryService] Erro na exportação: {e}")
            return False

    def clear(self) -> None:
        self._history.clear()
        if os.path.exists(HISTORY_FILE):
            try: os.remove(HISTORY_FILE)
            except: pass
        self.changed.emit()
