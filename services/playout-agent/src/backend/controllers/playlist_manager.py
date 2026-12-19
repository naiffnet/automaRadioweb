"""
═══════════════════════════════════════════════════════════════════════════════
                    PLAYLIST MANAGER - Gerenciamento de Lista
═══════════════════════════════════════════════════════════════════════════════

Gerencia a lista de músicas, ordem de reprodução (Shuffle/Sequencial).
"""

import hashlib
import os
import random
import tempfile
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from PyQt6.QtCore import QObject, pyqtSignal

from src.utils import audio_utils, extract_album_art, get_metadata
from src.utils.audio_utils import safe_log

COVER_CACHE_DIR = os.path.join(tempfile.gettempdir(), "mediaplayout_covers")

class PlaylistManager(QObject):
    """Gerenciador de playlist e metadados"""

    changed = pyqtSignal()

    def __init__(self, parent: Optional[QObject] = None) -> None:
        super().__init__(parent)
        self._playlist: List[Dict[str, Any]] = [] # List of dicts: {path, type, title}
        self._current_index = -1
        self._playback_mode = 1  # 0=Repeat, 1=Sequential, 2=Shuffle
        self._shuffle_order: List[int] = []
        self._shuffle_position = 0
        self.songs_played_in_block = 0  # Contador de músicas no bloco atual
        # P3-2: where the sequence resumes after a fixed-time item interrupted it
        self._sequence_anchor: Optional[int] = None
        self.pending_fixed_ids: List[str] = []  # soft starts waiting for the current item to end

    @property
    def items(self) -> List[Dict[str, Any]]: return self._playlist

    @property
    def count(self) -> int: return len(self._playlist)

    @property
    def current_index(self) -> int: return self._current_index

    @current_index.setter
    def current_index(self, value: int) -> None:
        if -1 <= value < len(self._playlist):
            self._current_index = value
            self._sequence_anchor = None
            self.changed.emit()

    @property
    def sequence_anchor(self) -> Optional[int]:
        return self._sequence_anchor

    def set_sequence_anchor(self, index: Optional[int]) -> None:
        """After a fixed-time item takes the air, the sequence resumes after `index`."""
        if index is None or 0 <= index < len(self._playlist):
            self._sequence_anchor = index

    @property
    def current_path(self) -> Optional[Dict[str, Any]]:
        """Retorna o dicionário do item atual"""
        if 0 <= self._current_index < len(self._playlist):
            return self._playlist[self._current_index]
        return None

    @property
    def playback_mode(self) -> int: return self._playback_mode

    def set_playback_mode(self, mode: int) -> None:
        self._playback_mode = mode
        if mode == 2: self._rebuild_shuffle()
        self.changed.emit()

    def add(self, path: str, item_type: str = 'file', title: Optional[str] = None, index: Optional[int] = None, category: str = 'musica') -> None:
        from urllib.parse import unquote
        if path.startswith("file:///"): path = unquote(path[8:])
        elif path.startswith("file:"): path = unquote(path[5:])
        else: path = unquote(path)
        
        path = path.replace("\\", "/") # Normalização Windows

        if not title:
            title = os.path.basename(path)
            if item_type == 'random_folder':
                title = f"{title}"

        new_item = {
            'path': path,
            'type': item_type,
            'title': title,
            'category': category
        }

        if index is not None:
            self._playlist.insert(index, new_item)
            if index <= self._current_index:
                self._current_index += 1
            if self._sequence_anchor is not None and index <= self._sequence_anchor:
                self._sequence_anchor += 1
        else:
            self._playlist.append(new_item)
            if self._current_index < 0: self._current_index = 0

        if self._playback_mode == 2: self._rebuild_shuffle()
        self.changed.emit()

    def resolve_path(self, index: int) -> str:
        """Retorna um caminho de arquivo real, sorteando se for pasta ou resolvendo ranking slots."""
        safe_log(f"[PlaylistManager] DEBUG: resolve_path solicitado para índice {index}")
        if not (0 <= index < len(self._playlist)):
            safe_log(f"[PlaylistManager] Erro: Índice {index} fora de alcance.")
            return ""

        item = self._playlist[index]
        safe_log(f"[PlaylistManager] Resolvendo item: {item['title']} (Tipo: {item['type']}, Caminho: {item['path']})")

        if item['type'] in ('file', 'ai_task'):
            return str(item['path'])

        if item['type'] == 'ranking_slot':
            # Resolve slot dinâmico: busca a música na posição do ranking atual
            rank_pos = item.get('rank_position', 1)
            if hasattr(self, '_ranking_service') and self._ranking_service:
                top = self._ranking_service.get_top_list(rank_pos)
                if len(top) >= rank_pos:
                    resolved = top[rank_pos - 1].get('path', '')
                    safe_log(f"[PlaylistManager] Ranking Slot #{rank_pos} resolvido: {resolved}")
                    return resolved
            safe_log(f"[PlaylistManager] FALHA: Ranking Slot #{rank_pos} sem dados disponíveis.")
            return ""

        if item['type'] == 'random_folder':
            # Sorteio feito antes (e já medido) pela preparação de volume
            pre = item.pop('prepicked_path', '')
            if pre and os.path.isfile(pre):
                safe_log(f"[PlaylistManager] Usando música já sorteada e medida: {pre}")
                return pre
            files = self._get_audio_files(item['path'])
            if files:
                chosen = random.choice(files)
                safe_log(f"[PlaylistManager] Sorteio realizado com sucesso em {len(files)} opções: {chosen}")
                return chosen
            else:
                safe_log(f"[PlaylistManager] FALHA: Nenhum áudio encontrado na pasta {item['path']}")
        return ""

    def _get_audio_files(self, folder_path: str) -> List[str]:
        """Lista arquivos de áudio em uma pasta e subpastas com LOG VERBOSO"""
        valid_exts = ('.mp3', '.wav', '.flac', '.ogg', '.m4a', '.wma', '.aac', '.mp4', '.mkv', '.avi')
        norm_path = os.path.normpath(folder_path)

        if not os.path.exists(norm_path):
            safe_log(f"[PlaylistManager] CRÍTICO: O caminho {norm_path} NÃO EXISTE para o Python.")
            return []

        files: List[str] = []
        try:
            safe_log(f"[PlaylistManager] Iniciando Varredura Recursiva em: {norm_path}")
            for root, dirs, filenames in os.walk(norm_path):
                for f in filenames:
                    ext = os.path.splitext(f)[1].lower()
                    if ext in valid_exts:
                        full_path = os.path.join(root, f).replace("\\", "/")
                        files.append(full_path)

                        if len(files) >= 1000:
                            break
                if len(files) >= 1000: break

            print(f"[PlaylistManager] Varredura finalizada. Total de áudios encontrados: {len(files)}")
            return files
        except Exception as e:
            print(f"[PlaylistManager] Erro durante a varredura de {norm_path}: {e}")
            return []

    def remove(self, index: int) -> None:
        if 0 <= index < len(self._playlist):
            self._playlist.pop(index)
            self._sequence_anchor = None
            if index < self._current_index: self._current_index -= 1
            elif index == self._current_index:
                if self._current_index >= len(self._playlist):
                    self._current_index = len(self._playlist) - 1
            if self._playback_mode == 2: self._rebuild_shuffle()
            self.changed.emit()

    def update_category(self, index: int, category: str) -> None:
        """Atualiza a categoria de um item na playlist."""
        if 0 <= index < len(self._playlist):
            self._playlist[index]['category'] = category
            self.changed.emit()

    def move(self, from_index: int, to_index: int) -> None:
        if 0 <= from_index < len(self._playlist) and 0 <= to_index < len(self._playlist):
            if from_index == to_index: return
            item = self._playlist.pop(from_index)
            self._playlist.insert(to_index, item)
            self._sequence_anchor = None
            if self._current_index == from_index: self._current_index = to_index
            elif from_index < self._current_index <= to_index: self._current_index -= 1
            elif to_index <= self._current_index < from_index: self._current_index += 1
            if self._playback_mode == 2: self._rebuild_shuffle()
            self.changed.emit()

    def peek_next_index(self) -> int:
        """Próximo item SEM avançar nada (get_next_index anda a ordem aleatória). Usado para pré-gerar voz."""
        from src.agent.fixed_time import is_fixed
        n = len(self._playlist)
        if not n or self._playback_mode == 0: return -1
        if self._playback_mode == 2:
            order = self._shuffle_order if len(self._shuffle_order) == n else []
            seq = [order[(self._shuffle_position + s) % n] for s in range(1, n + 1)] if order else []
        else:
            base = self._sequence_anchor if self._sequence_anchor is not None else self._current_index
            seq = [(base + s) % n for s in range(1, n + 1)]
        return next((i for i in seq if not is_fixed(self._playlist[i])), -1)

    def get_next_index(self) -> int:
        """Next item of the sequence. Fixed-time items (P3-2) are skipped: the clock plays them."""
        from src.agent.fixed_time import is_fixed

        if not self._playlist: return -1
        if self._playback_mode == 0: return self._current_index
        n = len(self._playlist)
        if self._playback_mode == 1:
            base = self._sequence_anchor if self._sequence_anchor is not None else self._current_index
            for step in range(1, n + 1):
                idx = (base + step) % n
                if not is_fixed(self._playlist[idx]):
                    return idx
            return -1
        if self._playback_mode == 2:
            if not self._shuffle_order or len(self._shuffle_order) != n: self._rebuild_shuffle()
            for _ in range(len(self._shuffle_order)):
                self._shuffle_position = (self._shuffle_position + 1) % len(self._shuffle_order)
                idx = self._shuffle_order[self._shuffle_position]
                if not is_fixed(self._playlist[idx]):
                    return idx
            return -1
        return -1
    def get_playlist_formatted(self, player, ai_service=None, indexer=None) -> List[Dict[str, Any]]:
        """
        Retorna a lista de reprodução formatada para o QML.
        Otimizado (v39.0) para usar cache do indexer e metadados rápidos (fast=True).
        """
        from src.agent.fixed_time import fixed_time_of, format_hhmmss, project_playlist_times

        res: List[Dict[str, Any]] = []
        durations: List[float] = []
        now = datetime.now()
        rem = (player.duration - player.position) / 1000 if (player and player.is_playing) else 0

        # Mapeamento de loudness em lote se o indexer estiver disponível
        loudness_cache = {}
        if indexer:
            # Pega todos os caminhos da playlist para uma busca otimizada
            paths = [item['path'] for item in self._playlist if item['type'] == 'file']
            if paths:
                # O indexer agora retorna loudness na busca, mas vamos fazer uma busca por caminhos
                # Para simplificar, vamos deixar o get_audio_info usar seu próprio cache interno
                # mas o indexer pode pré-popular esse cache.
                pass

        for i, item in enumerate(self._playlist):
            p = item['path']
            is_random = item['type'] == 'random_folder'
            is_ai = item['type'] == 'ai_task'
            is_ranking = item['type'] == 'ranking_slot'
            preview_text = ""

            resolved_path = item.get('resolved_path', '') if (is_random or is_ranking) else ''
            has_resolved_file = bool(resolved_path and os.path.isfile(resolved_path))

            if is_ranking and not has_resolved_file:
                rank_pos = item.get('rank_position', 1)
                m = {'title': item['title'], 'artist': f"RANKING DINÂMICO • Posição #{rank_pos}", 'duration': 180}
                dur = m['duration']
                loudness = None  # unknown until the item is resolved
            elif is_random and not has_resolved_file:
                m = {'title': item['title'], 'artist': "PASTA DINÂMICA", 'duration': 180}
                dur = m['duration']
                loudness = None
            elif (is_random or is_ranking) and has_resolved_file:
                m = get_metadata(resolved_path)
                folder_label = item.get('title', '')
                artist_str = m.get('artist', '')
                if folder_label:
                    artist_str = f"{artist_str} · {folder_label}" if artist_str else folder_label
                m = {**m, 'artist': artist_str}
                dur = m.get('duration', 0)
                loudness = None
                if indexer:
                    analysis = indexer.get_track_analysis(resolved_path)
                    if analysis:
                        loudness = analysis.get('lufs')
            elif is_ai:
                m = {'title': item['title'], 'artist': "INTELIGÊNCIA ARTIFICIAL", 'duration': 30}
                dur = m['duration']
                loudness = None

                # Gera preview para tarefas de IA. A prévia é só texto de apoio:
                # se falhar, fica vazia e a lista continua (antes derrubava o app).
                task_type = p.split("://")[1] if "://" in p else ""
                try:
                    if task_type == "weather" and ai_service:
                        preview_text = ai_service.weather.getFormattedFullInfo()
                    elif task_type == "news" and ai_service:
                        preview_text = ai_service.news_hour.generateScript()
                    elif task_type == "history" and ai_service:
                        artist = ""
                        if i + 1 < len(self._playlist):
                            next_path = self._playlist[i+1]['path']
                            if not next_path.startswith("ai_task"):
                                m_next = get_metadata(next_path)
                                artist = m_next.get('artist', '')
                        preview_text = ai_service.history.getFact(artist) or ai_service.history.getGenericFact()
                except Exception as e:
                    print(f"[PlaylistManager] Prévia de '{task_type}' indisponível: {e}")
                    preview_text = ""
            else:
                m = get_metadata(p)
                dur = m.get('duration', 0)
                
                # P2-1: integrated loudness (LUFS) from the index; None = not analysed yet
                loudness = None
                if indexer:
                    analysis = indexer.get_track_analysis(p)
                    if analysis:
                        loudness = analysis.get('lufs')

            durations.append(float(dur or 0))
            # Itens já tocados preservam a hora real de execução (ex.: 13:46:55)
            s = item.get("played_at_str") or "--:--:--"
            e = "--:--:--"

            effective_audio = resolved_path if has_resolved_file else p
            if is_ai:
                cover = ""
            else:
                cover = self.get_cover_path(effective_audio)

            # Busca qualificação (ESTRELAS)
            rating = 0
            if (not (is_random or is_ai or is_ranking)) or has_resolved_file:
                # Usamos o context para buscar o serviço de metadados se disponível
                if hasattr(self, '_metadata_service') and self._metadata_service:
                    rating = self._metadata_service.get_rating(effective_audio)

            ft = fixed_time_of(item)
            res.append({
                'title': m.get('title', ""), 'artist': m.get('artist', ""),
                'duration': f"{int(dur//60):02d}:{int(dur%60):02d}",
                'startTime': s, 'endTime': e,
                'coverPath': cover,
                'path': p, 'loudness': loudness, 'isRandom': is_random, 'isAiTask': is_ai, 'isRanking': is_ranking,
                'previewText': preview_text,
                'rating': rating,
                'category': item.get('category', 'musica'),
                'fixedTime': format_hhmmss(ft[1]) if ft else "",
                'timingMode': ft[0] if ft else "",
            })

        # P3-2: projected air times, with fixed-time items cutting (hard) or waiting (soft)
        try:
            projection = project_playlist_times(
                self._playlist, durations, self._current_index, self._sequence_anchor,
                rem, now, pending_ids=getattr(self, "pending_fixed_ids", ()),
            )
        except Exception as exc:  # the list must render even if the projection fails
            safe_log(f"[PlaylistManager] Projeção de horários falhou: {exc}")
            projection = {}
        for row, (start, end) in projection.items():
            if 0 <= row < len(res):
                res[row]['startTime'] = (now + timedelta(seconds=start)).strftime("%H:%M:%S")
                res[row]['endTime'] = (now + timedelta(seconds=end)).strftime("%H:%M:%S")
        return res

    def set_playlist_formatted(self, formatted_items: List[Dict[str, Any]]) -> None:
        """Importa uma lista formatada vinda de sincronização (v7.6)"""
        new_list = []
        for x in formatted_items:
            entry = {
                'path': x.get('path', ''),
                'type': x.get('type', 'file'),
                'title': x.get('title', x.get('name', '')),
                'category': x.get('category', 'musica')
            }
            for key in ('id', 'timing_mode', 'scheduled_time_sec', 'fired_date'):  # P3-2
                if x.get(key) is not None:
                    entry[key] = x[key]
            new_list.append(entry)
        self._playlist = new_list
        self._sequence_anchor = None
        self.changed.emit()

    def add_folder(self, path: str, mode: str, category: str = 'musica') -> None:
        """Adiciona pasta de forma inteligente: 'expand' ou 'random'"""
        if not path or len(path) < 3: return # Proteção contra caminhos inválidos (ex: "file://")

        from urllib.parse import unquote
        if path.startswith("file:///"):
            path = unquote(path[8:])
        else:
            path = unquote(path)

        path = os.path.normpath(path).replace("\\", "/")
        safe_log(f"[PlaylistManager] add_folder: {path} (mode: {mode})")

        if mode == 'expand':
            valid_exts = ('.mp3', '.wav', '.flac', '.ogg', '.m4a')
            try:
                files = os.listdir(path)
                for f in sorted(files):
                    if f.lower().endswith(valid_exts):
                        full_path = os.path.join(path, f).replace("\\", "/")
                        self.add(full_path, category=category)
            except Exception as e:
                print(f"Erro ao expandir pasta: {e}")

        elif mode == 'random':
            self.add(path, item_type='random_folder', category=category)

    def _rebuild_shuffle(self) -> None:
        self._shuffle_order = list(range(len(self._playlist)))
        random.shuffle(self._shuffle_order)
        self._shuffle_position = 0

    def get_cover_path(self, audio_path: str) -> str:
        from src.utils.media import extract_cover_to_file
        return extract_cover_to_file(audio_path, COVER_CACHE_DIR, size=160)

    def save_to_file(self, filepath: str) -> bool:
        """Salva a playlist atual em um arquivo JSON (.mpl)"""
        import json
        try:
            data = {
                "version": "2.0",
                "created_at": datetime.now().isoformat(),
                "items": self._playlist
            }
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
            safe_log(f"[PlaylistManager] Playlist salva com sucesso em: {filepath}")
            return True
        except Exception as e:
            safe_log(f"[PlaylistManager] Falha ao salvar playlist: {e}")
            return False

    def load_from_file(self, filepath: str) -> bool:
        """Carrega uma playlist de um arquivo JSON (.mpl) - Suporta V1 (Lista) e V2 (Dict)"""
        import json
        if not os.path.exists(filepath):
            print(f"[PlaylistManager] Arquivo não encontrado: {filepath}")
            return False

        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)

            # Suporte a V1 (Legacy - Lista direta)
            if isinstance(data, list):
                print("[PlaylistManager] Formato V1 detectado (Lista simples).")
                self._playlist = data
            # Suporte a V2 (Wrapper com metadata)
            elif isinstance(data, dict) and "items" in data and isinstance(data["items"], list):
                print("[PlaylistManager] Formato V2 detectado.")
                self._playlist = data["items"]
            else:
                print("[PlaylistManager] Formato desconhecido ou inválido.")
                return False

            # Pós-processamento comum
            self._sequence_anchor = None
            self._current_index = -1
            if self._playlist: self._current_index = 0
            if self._playback_mode == 2: self._rebuild_shuffle()
            self.changed.emit()
            print(f"[PlaylistManager] Playlist carregada com {len(self._playlist)} itens.")
            return True

        except Exception as e:
            safe_log(f"[PlaylistManager] Falha ao carregar playlist: {e}")
            return False
