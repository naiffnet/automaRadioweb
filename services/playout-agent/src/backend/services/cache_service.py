import os
import shutil
import threading
import time
from PyQt6.QtCore import QObject, QTimer, pyqtSlot, pyqtSignal
from src.utils.audio_utils import safe_log

class CacheService(QObject):
    """
    Serviço de Cache Rotativo (H-1/H+1).
    Garante que os arquivos da Master Library sejam pré-carregados para o storage local.
    """
    cacheStatusChanged = pyqtSignal(str)

    def __init__(self, backend, master_root="/app/storage/master", private_root="/app/storage/private", parent=None):
        super().__init__(parent)
        self.backend = backend
        self.master_root = master_root
        self.private_root = private_root
        self.cache_dir = os.path.join(private_root, "cache")
        
        if not os.path.exists(self.cache_dir):
            os.makedirs(self.cache_dir, exist_ok=True)

        self._check_timer = QTimer(self)
        self._check_timer.timeout.connect(self.sync_cache)
        self._check_timer.start(60000) # Verifica a cada 1 minuto

    @pyqtSlot()
    def sync_cache(self):
        """Analisa a playlist e sincroniza o cache local."""
        if not self.backend or not hasattr(self.backend, 'playlist'):
            return

        # Pega os próximos itens da playlist (H+1 window - aprox 60 min de áudio)
        # Por simplicidade, pegamos os próximos 20 itens.
        curr_idx = self.backend.playlist.current_index
        items_to_cache = self.backend.playlist.items[curr_idx : curr_idx + 20]

        threading.Thread(target=self._run_sync, args=(items_to_cache,), daemon=True).start()

    def _run_sync(self, items):
        safe_log(f"[Cache] Validating storage for {len(items)} upcoming tracks...")
        
        cached_count = 0
        for item in items:
            path = item.get('path', '')
            if not path or not path.startswith(self.master_root):
                continue
            
            # Determina o caminho de destino no cache local
            rel_path = os.path.relpath(path, self.master_root)
            dest_path = os.path.join(self.cache_dir, rel_path)
            
            if os.path.exists(dest_path):
                # Se já existe, atualizamos o atime para evitar deleção por limpeza de cache
                os.utime(dest_path, None)
                continue
                
            # Copia para o cache local
            try:
                os.makedirs(os.path.dirname(dest_path), exist_ok=True)
                safe_log(f"[Cache] Pre-loading: {os.path.basename(path)}")
                shutil.copy2(path, dest_path)
                cached_count += 1
            except Exception as e:
                safe_log(f"[Cache] Error pre-loading {path}: {e}")

        if cached_count > 0:
            safe_log(f"[Cache] Sync complete. {cached_count} new tracks cached.")
            self.cacheStatusChanged.emit(f"Sincronizado: {cached_count} novos arquivos.")

    def clean_old_cache(self, max_age_days=1):
        """Limpa arquivos de cache que não foram acessados recentemente (H-1)."""
        now = time.time()
        for root, dirs, files in os.walk(self.cache_dir):
            for f in files:
                f_path = os.path.join(root, f)
                if os.stat(f_path).st_atime < now - (max_age_days * 86400):
                    try:
                        os.remove(f_path)
                        safe_log(f"[Cache] Removed old file: {f}")
                    except:
                        pass
