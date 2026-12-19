import json
import os
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from PyQt6.QtCore import QObject, pyqtSignal, pyqtSlot

LOGS_DIR = "logs"
RANKING_DIR = os.path.join(LOGS_DIR, "ranking")

class RankingService(QObject):
    """Serviço de Ranking Dinâmico com cache JSON diário e histórico persistente."""
    
    changed = pyqtSignal()

    def __init__(self, parent: Optional[QObject] = None) -> None:
        super().__init__(parent)
        self._ranking: Dict[str, Dict[str, Any]] = {}
        self._current_date: str = datetime.now().strftime("%Y-%m-%d")
        self._ensure_dirs()
        self._load_today_cache()

    def _ensure_dirs(self):
        os.makedirs(RANKING_DIR, exist_ok=True)

    def _get_file_for_date(self, date_str: str) -> str:
        return os.path.join(RANKING_DIR, f"ranking_{date_str}.json")

    def _get_today_file(self) -> str:
        return self._get_file_for_date(self._current_date)

    def _load_today_cache(self):
        # Rotação automática: verifica se mudou o dia
        today = datetime.now().strftime("%Y-%m-%d")
        if today != self._current_date:
            self._current_date = today
            self._ranking = {}  # Novo dia, lista limpa

        file_path = self._get_today_file()
        if os.path.exists(file_path):
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    self._ranking = json.load(f)
            except Exception as e:
                print(f"[RankingService] Erro ao carregar cache: {e}")
                self._ranking = {}

    def _save_cache(self):
        # Apenas salva o estado atual no arquivo do dia atual
        # A rotação agora é feita proativamente em register_play/load
        file_path = self._get_today_file()
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(self._ranking, f, indent=4, ensure_ascii=False)
        except Exception as e:
            print(f"[RankingService] Erro ao salvar cache: {e}")

    def _get_audio_duration_seconds(self, path: str) -> float:
        """Obtém duração do arquivo de áudio em segundos via mutagen."""
        try:
            if not path or not os.path.exists(path):
                return 0.0
            from mutagen import File
            audio = File(path)
            if audio and audio.info:
                return audio.info.length
        except Exception:
            pass
        return 0.0

    def register_play(self, title: str, artist: str, path: str):
        """Registra a execução de uma música com filtro de duração (> 90s) e desduplicação."""
        if not title: return

        # FIX v38.1: Rotação de data proativa para evitar KeyError
        today = datetime.now().strftime("%Y-%m-%d")
        if today != self._current_date:
            print(f"[RankingService] Virada de dia detectada ({self._current_date} -> {today}). Resetando ranking.")
            self._current_date = today
            self._ranking = {}  # Limpa para o novo dia ANTES de adicionar

        duration = self._get_audio_duration_seconds(path)
        if duration < 90.0:
            return

        key = f"{artist.strip().lower()}|{title.strip().lower()}"
        
        if key in self._ranking:
            self._ranking[key]['count'] += 1
            self._ranking[key]['path'] = path
        else:
            self._ranking[key] = {
                'title': title,
                'artist': artist or 'Desconhecido',
                'path': path,
                'count': 1,
                'first_played': datetime.now().isoformat()
            }
        
        self._save_cache()
        self.changed.emit()
        
        # Safe access para print
        if key in self._ranking:
             print(f"[RankingService] +1 para {artist} - {title} (Total: {self._ranking[key]['count']})")

    def get_top_list(self, limit: int = 20) -> List[Dict[str, Any]]:
        """Retorna as top N músicas ordenadas por execuções."""
        sorted_items = sorted(
            self._ranking.values(), 
            key=lambda x: x['count'], 
            reverse=True
        )
        return sorted_items[:limit]

    # ══════════════════════════════════════════════════════════════════════════
    # HISTÓRICO
    # ══════════════════════════════════════════════════════════════════════════

    def get_available_dates(self) -> List[str]:
        """Lista todas as datas com ranking salvo, em ordem decrescente."""
        dates = []
        for f in os.listdir(RANKING_DIR):
            if f.startswith("ranking_") and f.endswith(".json"):
                date_str = f.replace("ranking_", "").replace(".json", "")
                dates.append(date_str)
        return sorted(dates, reverse=True)

    def get_ranking_for_date(self, date_str: str) -> List[Dict[str, Any]]:
        """Retorna ranking de um dia específico."""
        file_path = self._get_file_for_date(date_str)
        if not os.path.exists(file_path):
            return []
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            items = sorted(data.values(), key=lambda x: x['count'], reverse=True)
            return [{'rank': i+1, **item} for i, item in enumerate(items)]
        except Exception:
            return []

    def get_historical_ranking(self, days: int = 7, limit: int = 50) -> List[Dict[str, Any]]:
        """Consolida rankings dos últimos N dias, somando contagens."""
        consolidated: Dict[str, Dict[str, Any]] = {}
        today = datetime.now()

        for day_offset in range(days):
            date = today - timedelta(days=day_offset)
            date_str = date.strftime("%Y-%m-%d")
            file_path = self._get_file_for_date(date_str)

            if not os.path.exists(file_path):
                continue

            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    day_data = json.load(f)
                for key, item in day_data.items():
                    if key in consolidated:
                        consolidated[key]['count'] += item['count']
                        consolidated[key]['days_active'] += 1
                    else:
                        consolidated[key] = {
                            'title': item['title'],
                            'artist': item['artist'],
                            'path': item['path'],
                            'count': item['count'],
                            'days_active': 1
                        }
            except Exception:
                continue

        sorted_items = sorted(consolidated.values(), key=lambda x: x['count'], reverse=True)
        return [{'rank': i+1, **item} for i, item in enumerate(sorted_items[:limit])]

    # ══════════════════════════════════════════════════════════════════════════
    # SLOTS QML
    # ══════════════════════════════════════════════════════════════════════════

    @pyqtSlot(result=list)
    def getTopRanking(self):
        """Ranking do dia para QML."""
        res = []
        top = self.get_top_list(50)
        for i, item in enumerate(top):
            res.append({
                'rank': i + 1,
                'title': item['title'],
                'artist': item['artist'],
                'count': item['count'],
                'path': item['path']
            })
        return res

    @pyqtSlot(result=list)
    def getWeeklyRanking(self):
        """Ranking semanal consolidado para QML."""
        return self.get_historical_ranking(days=7, limit=50)

    @pyqtSlot(result=list)
    def getMonthlyRanking(self):
        """Ranking mensal consolidado para QML."""
        return self.get_historical_ranking(days=30, limit=50)

    @pyqtSlot(result=list)
    def getAvailableDates(self):
        """Lista datas com ranking para QML."""
        return self.get_available_dates()

    @pyqtSlot(str, result=list)
    def getRankingForDate(self, date_str: str):
        """Ranking de uma data específica para QML."""
        return self.get_ranking_for_date(date_str)

    def clear_today(self):
        self._ranking = {}
        self._save_cache()
        self.changed.emit()

