"""
═══════════════════════════════════════════════════════════════════════════════
                   MEDIA INDEX SERVICE - Serviço de Indexação
═══════════════════════════════════════════════════════════════════════════════

Otimiza a busca de arquivos criando um índice local em SQLite.
"""

import os
import sqlite3
import threading
from typing import Any, Dict, List, Optional

from PyQt6.QtCore import QObject, pyqtSignal, pyqtSlot
from src.utils.audio_utils import safe_log

from src.utils.media import get_metadata


class MediaIndexService(QObject):
    """Gerencia o banco de dados de busca rápida de arquivos"""

    indexingFinished = pyqtSignal()
    indexingProgress = pyqtSignal(int, int) # current, total
    analysisProgress = pyqtSignal(int)      # tracks analysed so far (P2-1)

    def __init__(self, db_path: str = "media_cache.db", parent: Optional[QObject] = None) -> None:
        super().__init__(parent)
        self.db_path = db_path
        self.db_path = db_path
        self._is_indexing = False
        self._stop_event = threading.Event()
        self._init_db()

    def _get_connection(self):
        """Retorna uma conexão configurada com WAL e timeout"""
        conn = sqlite3.connect(self.db_path, timeout=20.0)
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        return conn

    def _init_db(self):
        """Inicializa a estrutura do banco de dados"""
        with self._get_connection() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS media (
                    path TEXT PRIMARY KEY,
                    filename TEXT,
                    title TEXT,
                    artist TEXT,
                    album TEXT,
                    duration TEXT,
                    last_modified REAL,
                    intro_ms INTEGER DEFAULT 0,
                    outro_ms INTEGER DEFAULT 0,
                    loudness REAL DEFAULT -14.0
                )
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_filename ON media(filename)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_title ON media(title)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_artist ON media(artist)")

            # Migração Automática: Verifica se colunas novas existem
            cursor = conn.cursor()
            cursor.execute("PRAGMA table_info(media)")
            columns = [info[1] for info in cursor.fetchall()]

            if "intro_ms" not in columns:
                safe_log("[MediaIndex] Migrando banco: Adicionando coluna intro_ms")
                conn.execute("ALTER TABLE media ADD COLUMN intro_ms INTEGER DEFAULT 0")
            if "outro_ms" not in columns:
                safe_log("[MediaIndex] Migrando banco: Adicionando coluna outro_ms")
                conn.execute("ALTER TABLE media ADD COLUMN outro_ms INTEGER DEFAULT 0")
            if "loudness" not in columns:
                safe_log("[MediaIndex] Migrando banco: Adicionando coluna loudness")
                conn.execute("ALTER TABLE media ADD COLUMN loudness REAL DEFAULT -14.0")
            # P2-1 / P2-2: real loudness (LUFS), true peak and cue points
            # P4-4 (H1): metadados estendidos para rotação e ECAD
            for col, ddl in (("lufs", "REAL"), ("true_peak", "REAL"), ("cue_in_ms", "INTEGER DEFAULT 0"),
                             ("segue_ms", "INTEGER DEFAULT 0"), ("analysis_version", "INTEGER DEFAULT 0"),
                             ("cues_manual", "INTEGER DEFAULT 0"),
                             ("isrc", "TEXT DEFAULT ''"), ("composers", "TEXT DEFAULT ''"),
                             ("performer", "TEXT DEFAULT ''"), ("record_label", "TEXT DEFAULT ''"),
                             ("language", "TEXT DEFAULT ''"), ("category", "TEXT DEFAULT 'MUSIC'"),
                             ("genre", "TEXT DEFAULT ''"), ("year", "INTEGER"), ("bpm", "REAL")):
                if col not in columns:
                    conn.execute(f"ALTER TABLE media ADD COLUMN {col} {ddl}")

            conn.commit()

    def update_track_metadata(self, path: str, fields: Dict[str, Any]) -> bool:
        """Atualiza metadados editáveis (P4-4: ISRC, compositores, intérprete, gravadora, idioma, etc.)."""
        allowed = {
            "title", "artist", "album", "category", "genre", "year", "bpm",
            "isrc", "composers", "performer", "record_label", "language",
        }
        clean = {k: v for k, v in (fields or {}).items() if k in allowed}
        if not clean:
            return False
        norm_path = os.path.normpath(path)
        assignments = ", ".join(f"{k} = ?" for k in clean)
        values = list(clean.values()) + [norm_path]
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.execute(f"UPDATE media SET {assignments} WHERE path = ?", values)
            if cur.rowcount == 0:
                cols = ["path", "filename"] + list(clean.keys())
                placeholders = ", ".join("?" for _ in cols)
                conn.execute(
                    f"INSERT INTO media ({', '.join(cols)}) VALUES ({placeholders})",
                    [norm_path, os.path.basename(norm_path)] + list(clean.values()),
                )
            conn.commit()
        return True

    def get_track_metadata(self, path: str) -> Dict[str, Any]:
        """Retorna metadados completos de uma faixa indexada (P4-4)."""
        norm_path = os.path.normpath(path)
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            row = conn.execute(
                """
                SELECT path, filename, title, artist, album, duration,
                       category, genre, year, bpm, isrc, composers,
                       performer, record_label, language,
                       lufs, true_peak, cue_in_ms, intro_ms, segue_ms, outro_ms
                FROM media WHERE path = ?
                """,
                (norm_path,),
            ).fetchone()
            return dict(row) if row else {}

    def start_indexing(self, root_path: str):
        """Inicia a indexação em segundo plano"""
        if self._is_indexing or not os.path.exists(root_path):
            return

        self._is_indexing = True
        self._stop_event.clear()
        thread = threading.Thread(target=self._index_worker, args=(root_path,), daemon=True)
        thread.start()

    @pyqtSlot()
    def stop_indexing(self):
        """Para o processo de indexação e encerra imediatamente o pool de análise."""
        self._stop_event.set()
        self._is_indexing = False
        pool = getattr(self, "_analysis_pool", None)
        if pool is not None:
            try:
                pool.shutdown(wait=False, cancel_futures=True)
            except Exception:
                pass
            # Termina processos filhos pendentes para o app não travar 30s ao fechar
            for proc in list((getattr(pool, "_processes", None) or {}).values()):
                try:
                    proc.terminate()
                except Exception:
                    pass
            self._analysis_pool = None

    def _index_worker(self, root_path: str):
        """Worker que percorre os arquivos e atualiza o banco (Resiliência Extrema)"""
        safe_log(f"[MediaIndex] Iniciando indexação em: {root_path}")
        
        # Captura referências locais para evitar dependência de 'self' se o objeto for deletado
        stop_event = self._stop_event
        db_path = self.db_path
        audio_eng = getattr(self, 'audio_engineer', None)

        files_to_index = []
        for root, _, files in os.walk(root_path):
            if stop_event.is_set(): return
            for f in files:
                if f.lower().endswith(('.mp3', '.wav', '.ogg', '.flac', '.m4a', '.wma')):
                    files_to_index.append(os.path.join(root, f))

        total = len(files_to_index)
        if total == 0:
            self._is_indexing = False
            self.indexingFinished.emit()
            return

        try:
            # Uso de conexão local com o path copiado
            conn = sqlite3.connect(db_path, timeout=20.0)
            conn.execute("PRAGMA journal_mode=WAL;")
            conn.execute("PRAGMA synchronous=NORMAL;")
            
            with conn:
                batch_size = 50
                for i in range(0, total, batch_size):
                    if stop_event.is_set(): break

                    batch = files_to_index[i:i+batch_size]
                    self._process_batch_safe(conn, batch, audio_eng)

                    import time
                    time.sleep(0.01)

                    # Emissão de sinal - se falhar aqui, o except RuntimeError pega
                    self.indexingProgress.emit(i + len(batch), total)

            self._is_indexing = False
            self.indexingFinished.emit()
        except RuntimeError:
            return # Objeto deletado, sai em silêncio
        except Exception as e:
            safe_log(f"[MediaIndex] Erro fatal na indexação: {e}")
        finally:
            try: conn.close()
            except: pass
        
        safe_log("[MediaIndex] Indexação concluída.")
        self._analysis_pass(db_path, stop_event)

    # ── P2-1 / P2-2: loudness and cue analysis ──────────────────────────────
    ANALYZABLE = ('.mp3', '.wav', '.ogg', '.flac')  # what miniaudio decodes (FFmpeg adds more)

    def request_analysis(self, paths) -> None:
        """Puts these tracks (e.g. the playlist) at the front of the analysis queue."""
        queue = self.__dict__.setdefault("_priority", [])
        for p in paths or []:
            p = (p or "").replace('\\', '/')
            if p and "://" not in p and p not in queue:
                queue.append(p)

    def pending_analysis(self, conn, limit: int = 1000) -> List[str]:
        from src.audio.analysis import ANALYSIS_VERSION
        queue = self.__dict__.get("_priority") or []
        first = []
        while queue and len(first) < limit:
            p = queue.pop(0)
            row = conn.execute("SELECT COALESCE(analysis_version, 0) FROM media WHERE path = ?", (p,)).fetchone()
            if row and row[0] < ANALYSIS_VERSION:
                first.append(p)
        if first:
            return first
        rows = conn.execute(
            "SELECT path FROM media WHERE COALESCE(analysis_version, 0) < ? LIMIT ?",
            (ANALYSIS_VERSION, limit)).fetchall()
        return [r[0] for r in rows]

    @staticmethod
    def requeue_ffmpeg_formats(conn) -> int:
        """Once FFmpeg is installed, m4a/aac/wma marked "not analysable" go back to the queue.

        Runs once per database (flag in ``index_flags``), so a broken file is not
        re-decoded at every start. Returns how many rows were reopened.
        """
        from src.audio.analysis import FFMPEG_EXTENSIONS, ffmpeg_binary
        if not ffmpeg_binary():
            return 0
        conn.execute("CREATE TABLE IF NOT EXISTS index_flags (key TEXT PRIMARY KEY, value TEXT)")
        if conn.execute("SELECT 1 FROM index_flags WHERE key = 'ffmpeg_requeue'").fetchone():
            return 0
        like = " OR ".join("LOWER(path) LIKE ?" for _ in FFMPEG_EXTENSIONS)
        cur = conn.execute(
            f"UPDATE media SET analysis_version = 0 WHERE lufs IS NULL AND ({like})",
            tuple(f"%{ext}" for ext in FFMPEG_EXTENSIONS))
        conn.execute("INSERT INTO index_flags (key, value) VALUES ('ffmpeg_requeue', '1')")
        conn.commit()
        if cur.rowcount:
            safe_log(f"[MediaIndex] FFmpeg encontrado: {cur.rowcount} faixas m4a/aac/wma voltam para a medição.")
        return cur.rowcount

    @staticmethod
    def store_analysis(conn, path: str, result: Optional[dict]) -> None:
        """Writes an analysis (or marks the file as not analysable) - never invents values."""
        from src.audio.analysis import ANALYSIS_VERSION
        if result is None:
            conn.execute("UPDATE media SET analysis_version = ? WHERE path = ?", (ANALYSIS_VERSION, path))
            return
        # Cues edited by the operator (P2-4) are never overwritten by the automatic analysis
        conn.execute(
            """UPDATE media SET lufs = ?, true_peak = ?,
                   cue_in_ms = CASE WHEN COALESCE(cues_manual, 0) = 1 THEN cue_in_ms ELSE ? END,
                   segue_ms  = CASE WHEN COALESCE(cues_manual, 0) = 1 THEN segue_ms  ELSE ? END,
                   intro_ms  = CASE WHEN COALESCE(cues_manual, 0) = 1 THEN intro_ms  ELSE ? END,
                   outro_ms  = CASE WHEN COALESCE(cues_manual, 0) = 1 THEN outro_ms  ELSE ? END,
                   loudness = COALESCE(?, loudness), analysis_version = ? WHERE path = ?""",
            (result["lufs"], result["true_peak_dbtp"], result["cue_in_ms"], result["segue_ms"],
             result["intro_ms"], result["segue_ms"], result["lufs"], ANALYSIS_VERSION, path))

    def save_analysis(self, path: str, result: Optional[dict]) -> bool:
        """Grava a medição de uma faixa que vai tocar, mesmo fora da biblioteca indexada."""
        path = (path or "").replace('\\', '/')
        if not path or result is None:
            return False
        result = {"cue_in_ms": 0, "segue_ms": 0, "intro_ms": 0, **result}
        try:
            with self._get_connection() as conn:
                # A reprodução lê com "/" e os metadados (pasta monitorada) com o
                # separador do sistema: a medição vale para as duas formas do caminho.
                variants = {path, os.path.normpath(path)}
                marks = ",".join("?" * len(variants))
                if not conn.execute(f"SELECT 1 FROM media WHERE path IN ({marks})", tuple(variants)).fetchone():
                    conn.execute("INSERT INTO media (path, filename) VALUES (?, ?)",
                                 (path, os.path.basename(path)))
                for variant in variants:
                    self.store_analysis(conn, variant, result)
                conn.commit()
            return True
        except sqlite3.Error as e:
            safe_log(f"[MediaIndex] Erro ao gravar medição de {os.path.basename(path)}: {e}")
            return False

    def save_manual_cues(self, path: str, cue_in_ms: int, intro_ms: int, segue_ms: int) -> bool:
        """Operator-edited cues (P2-4). Validated: 0 <= cue_in <= intro <= segue."""
        cue_in_ms, intro_ms, segue_ms = int(cue_in_ms), int(intro_ms), int(segue_ms)
        if not (0 <= cue_in_ms <= intro_ms <= segue_ms) or segue_ms <= 0:
            return False
        try:
            with self._get_connection() as conn:
                cur = conn.execute(
                    """UPDATE media SET cue_in_ms = ?, intro_ms = ?, segue_ms = ?, outro_ms = ?, cues_manual = 1
                       WHERE path = ?""", (cue_in_ms, intro_ms, segue_ms, segue_ms, path.replace('\\', '/')))
                return cur.rowcount == 1
        except sqlite3.Error as e:
            safe_log(f"[MediaIndex] Erro ao salvar cues: {e}")
            return False

    def _analysis_pass(self, db_path: str, stop_event) -> None:
        """Analyses pending tracks in a separate process (keeps the UI and audio threads free)."""
        from concurrent.futures import ProcessPoolExecutor

        from src.audio.analysis import analyze_file

        try:
            conn = sqlite3.connect(db_path, timeout=20.0)
        except sqlite3.Error as e:
            safe_log(f"[MediaIndex] Análise de loudness indisponível: {e}")
            return
        done = 0
        try:
            self.requeue_ffmpeg_formats(conn)
        except sqlite3.Error as e:
            safe_log(f"[MediaIndex] Não foi possível reabrir m4a/aac/wma para análise: {e}")
        try:
            # One low-priority worker: the on-air machine must never starve the audio
            pool = ProcessPoolExecutor(max_workers=1, initializer=_lower_priority)
            self._analysis_pool = pool
            try:
                while not stop_event.is_set():
                    batch = self.pending_analysis(conn, limit=20)
                    if not batch:
                        # Library done: stay available for tracks added to the playlist later
                        if done:
                            safe_log(f"[MediaIndex] Loudness/cues analisados: {done} faixas.")
                            done = 0
                        stop_event.wait(5.0)
                        continue
                    for path, result in zip(batch, pool.map(_safe_analyze, batch)):
                        if stop_event.is_set():
                            break
                        self.store_analysis(conn, path, result)
                        done += 1
                    conn.commit()
                    self.analysisProgress.emit(done)
            finally:
                try:
                    pool.shutdown(wait=False, cancel_futures=True)
                except Exception:
                    pass
                if getattr(self, "_analysis_pool", None) is pool:
                    self._analysis_pool = None
            if done:
                safe_log(f"[MediaIndex] Loudness/cues analisados: {done} faixas.")
        except RuntimeError:
            return
        except Exception as e:
            safe_log(f"[MediaIndex] Erro na análise de loudness: {e}")
        finally:
            conn.close()

    def get_track_analysis(self, path: str) -> Optional[dict]:
        """LUFS, true peak and cues of an indexed track; None when not analysed yet."""
        try:
            with self._get_connection() as conn:
                fwd = path.replace('\\', '/')
                # Linhas gravadas com "/" (varredura) ou com "\" (pasta monitorada)
                row = conn.execute(
                    "SELECT lufs, true_peak, cue_in_ms, segue_ms, intro_ms, COALESCE(analysis_version, 0) "
                    "FROM media WHERE path IN (?, ?) ORDER BY COALESCE(analysis_version, 0) DESC LIMIT 1",
                    (fwd, os.path.normpath(fwd))).fetchone()
        except sqlite3.Error:
            return None
        if not row or not row[5]:
            return None
        return {"lufs": row[0], "true_peak_dbtp": row[1], "cue_in_ms": row[2] or 0,
                "segue_ms": row[3] or 0, "intro_ms": row[4] or 0}
    def _process_batch_safe(self, conn, file_paths: List[str], audio_engineer=None):
        """Processa lote sem capturar RuntimeError internamente"""
        cursor = conn.cursor()
        for path in file_paths:
            if self._stop_event.is_set(): break
            
            try:
                mtime = os.path.getmtime(path)
                cursor.execute("SELECT last_modified FROM media WHERE path = ?", (path,))
                row = cursor.fetchone()

                if row and row[0] == mtime: continue

                meta = get_metadata(path)
                # Loudness/cues come from the analysis pass (P2-1): 0/NULL until analysed
                intro_ms, outro_ms, loudness = 0, 0, None
                data = (
                    path.replace('\\', '/'),
                    os.path.basename(path),
                    meta.get('title', ''),
                    meta.get('artist', ''),
                    meta.get('album', ''),
                    meta.get('duration_str', '--:--'),
                    mtime, intro_ms, outro_ms, loudness
                )

                cursor.execute("""
                    INSERT OR REPLACE INTO media (path, filename, title, artist, album, duration, last_modified, intro_ms, outro_ms, loudness)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, data)
            except (sqlite3.Error, OSError) as e:
                safe_log(f"[MediaIndex] Erro ao processar {os.path.basename(path)}: {e}")
            # NOTA: RuntimeError NÃO é capturado aqui para subir ao worker e parar a thread
        conn.commit()

    def search(self, query: str, mode: str = "all", limit: int = 500, master_folder: str = "") -> List[Dict[str, Any]]:
        """Busca rápida no banco de dados com limite de diretório"""
        if not query:
            return []

        query = f"%{query.lower()}%"
        results = []

        conditions = []
        params = []

        if mode == "artist":
            conditions.append("LOWER(artist) LIKE ?")
            params.append(query)
        elif mode == "title":
            conditions.append("LOWER(title) LIKE ?")
            params.append(query)
        else: # "all"
            conditions.append("(LOWER(filename) LIKE ? OR LOWER(title) LIKE ? OR LOWER(artist) LIKE ?)")
            params.extend([query, query, query])

        if master_folder:
            # Normaliza caminhos de diretório para o padrão de barras do banco
            m_folder = master_folder.replace('\\', '/').rstrip('/')
            conditions.append("(path LIKE ? OR path = ?)")
            params.extend([f"{m_folder}/%", m_folder])

        sql = "SELECT filename, path, title, artist, duration, lufs FROM media WHERE "
        sql += " AND ".join(conditions)
        sql += f" LIMIT {limit}"

        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(sql, params)
                for row in cursor.fetchall():
                    results.append({
                        'name': row[0],
                        'path': row[1],
                        'title': row[2],
                        'artist': row[3],
                        'duration': row[4],
                        'loudness': row[5],
                        'isFolder': False
                    })
        except Exception as e:
            safe_log(f"[MediaIndex] Erro na busca: {e}")

        return results

    @pyqtSlot()
    def clear_index(self):
        """Limpa todo o banco de dados"""
        with self._get_connection() as conn:
            conn.execute("DELETE FROM media")
            conn.commit()


def _safe_analyze(path: str):
    """Runs in the analysis worker process; a broken file must not kill the batch."""
    import os as _os
    from src.audio.analysis import analyze_file, analyzable_extensions
    if not path.lower().endswith(analyzable_extensions()) or not _os.path.exists(path):
        return None
    try:
        return analyze_file(path)
    except Exception:
        return None


def _lower_priority():
    """Analysis worker runs below normal priority (Windows) / niced (POSIX)."""
    try:
        import os as _os
        import sys as _sys
        if _sys.platform == "win32":
            import ctypes
            from ctypes import wintypes
            BELOW_NORMAL_PRIORITY_CLASS = 0x00004000
            k32 = ctypes.WinDLL("kernel32", use_last_error=True)
            k32.GetCurrentProcess.restype = wintypes.HANDLE   # 64-bit pseudo-handle, not a C int
            k32.SetPriorityClass.argtypes = (wintypes.HANDLE, wintypes.DWORD)
            k32.SetPriorityClass.restype = wintypes.BOOL
            k32.SetPriorityClass(k32.GetCurrentProcess(), BELOW_NORMAL_PRIORITY_CLASS)
        else:
            _os.nice(10)
    except Exception:
        pass
