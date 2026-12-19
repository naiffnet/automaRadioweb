"""
═══════════════════════════════════════════════════════════════════════════════
                    EXPLORER SERVICE - Serviço de Exploração
═══════════════════════════════════════════════════════════════════════════════

Gerencia a navegação no sistema de arquivos e busca de mídia, desacoplado do Backend.
"""

import os
from typing import Any, Dict, List, Optional

from PyQt6.QtCore import QObject

from src.utils.media import get_metadata


class ExplorerService(QObject):
    """Serviço responsável pela lógica de exploração de arquivos"""

    def __init__(self, parent: Optional[QObject] = None) -> None:
        super().__init__(parent)

    def list_dir(self, path: str, search_query: str = "", mode: str = "all", indexer: Any = None, master_folder: str = "") -> List[Dict[str, Any]]:
        """
        Lista diretórios e arquivos de áudio, com suporte a busca rápida indexada.
        """
        items: List[Dict[str, Any]] = []
        search_query = search_query.lower() if search_query else ""

        # Normaliza o path para Windows: D: -> D:/
        if path and len(path) == 2 and path[1] == ':' and os.name == 'nt':
            path += '/'

        try:
            # Caso especial: Lista drives no Windows se o caminho estiver vazio
            if not path or path == "":
                if os.name == 'nt':
                    import string
                    for drive in string.ascii_uppercase:
                        drive_path = f"{drive}:/"
                        if os.path.exists(drive_path):
                            items.append({
                                'name': drive_path,
                                'path': drive_path,
                                'isFolder': True,
                                'duration': "",
                                'title': drive_path
                            })
                return items
            
            # Se o path não existir, tenta listar drives como fallback
            if not os.path.exists(path):
                print(f"[ExplorerService] Path não existe: {path}. Retornando drives.")
                return self.list_dir("")

            # --- MODO 1: NAVEGAÇÃO NORMAL (Sem busca) ---
            if not search_query:
                scanned_files = []
                
                for entry in os.scandir(path):
                    try:
                        is_folder = entry.is_dir()
                        clean_path = entry.path.replace('\\', '/')

                        if is_folder:
                             items.append({
                                'name': entry.name,
                                'path': clean_path,
                                'isFolder': True,
                                'duration': "",
                                'title': entry.name
                            })
                        elif entry.name.lower().endswith(('.mp3', '.wav', '.ogg', '.flac', '.m4a', '.wma')):
                            scanned_files.append((entry.name, clean_path))
                        elif entry.name.lower().endswith('.mpl'):
                            items.append({
                                'name': entry.name,
                                'path': clean_path,
                                'isFolder': False,
                                'duration': '📋 Playlist',
                                'title': entry.name
                            })
                    except PermissionError:
                        pass

                # Consulta em lote as durações no banco de dados para velocidade instantânea (v24.0)
                cached_durations = {}
                if indexer and scanned_files:
                    try:
                        paths_to_query = [f[1] for f in scanned_files]
                        with indexer._get_connection() as conn:
                            for offset in range(0, len(paths_to_query), 500):
                                batch = paths_to_query[offset:offset+500]
                                placeholders = ",".join(["?"] * len(batch))
                                cursor = conn.execute(f"SELECT path, duration FROM media WHERE path IN ({placeholders})", batch)
                                for r_path, r_duration in cursor.fetchall():
                                    cached_durations[r_path] = r_duration
                    except Exception as e:
                        print(f"[ExplorerService] Erro ao buscar durações do cache: {e}")

                # Processa os arquivos de áudio aplicando os metadados cacheados
                for filename, clean_path in scanned_files:
                    duration = cached_durations.get(clean_path)
                    if duration is None:
                        # Fallback síncrono apenas se o arquivo não estiver indexado
                        meta = get_metadata(clean_path)
                        duration = meta.get('duration_str', "--:--")
                        
                    items.append({
                        'name': filename,
                        'path': clean_path,
                        'isFolder': False,
                        'duration': duration,
                        'title': filename
                    })

                # Ordena: Pastas primeiro, depois arquivos (AZ)
                items.sort(key=lambda x: (not x['isFolder'], x['name'].lower()))
                return items

            # --- MODO 2: BUSCA INDEXADA (SQLite) ---
            if indexer:
                results = indexer.search(search_query, mode, master_folder=master_folder)
                if results:
                    return results

            # --- MODO 3: FALLBACK BUSCA RECURSIVA (Se index não achou nada ou não existe) ---
            count = 0
            for root, dirs, files in os.walk(path):
                if count > 300: break # Limite reduzido para evitar travamentos longos

                for f in files:
                    if not f.lower().endswith(('.mp3', '.wav', '.ogg', '.flac', '.m4a', '.wma')):
                        continue

                    file_path = os.path.join(root, f)
                    meta = get_metadata(file_path)
                    match = False

                    if mode == "artist":
                        match = search_query in meta.get('artist', "").lower()
                    elif mode == "title":
                        match = search_query in meta.get('title', "").lower()
                    else: # "all"
                        match = (search_query in f.lower() or
                                search_query in meta.get('title', "").lower() or
                                search_query in meta.get('artist', "").lower())

                    if match:
                        items.append({
                            'name': f,
                            'path': file_path.replace('\\', '/'),
                            'isFolder': False,
                            'duration': meta.get('duration_str', "--:--"),
                            'title': f
                        })
                        count += 1
                        if count > 300: break

            items.sort(key=lambda x: (not x['isFolder'], x['name'].lower()))

        except Exception as e:
            print(f"[ExplorerService] Erro ao listar diretório: {e}")

        return items

    def get_parent_dir(self, path: str) -> str:
        """Retorna o diretório pai formatado"""
        if not path: return ""
        
        # Se for um root de drive (ex: D:/), o pai é a lista de drives (vazio)
        path = path.replace('\\', '/')
        if len(path) <= 3 and path.endswith(':/'):
            return ""
            
        parent = os.path.dirname(path.rstrip('/'))
        if not parent or parent == path:
            # Fallback para Windows drives se o dirname falhar em strings curtas
            if ':' in path and '/' not in path.split(':')[1]:
                return ""
            return ""
            
        res = parent.replace('\\', '/')
        # Garante que se o pai for um root de drive, ele mantenha a barra (ex: D: -> D:/)
        if len(res) == 2 and res[1] == ':':
            res += '/'
            
        return res
