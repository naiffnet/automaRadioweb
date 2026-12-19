import json
import os
import re
import threading
from datetime import datetime, timedelta
from difflib import SequenceMatcher
from typing import Any, Dict, List, Optional

from ....backend.news.rules.content_filter import clean_media_title, media_reason


def filter_radio_news(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Tira playlists de vídeo/galerias e limpa a marca "VÍDEO" dos títulos."""
    kept = []
    for n in items:
        reason = media_reason(n)
        if reason:
            print(f"[CacheService] Fora do boletim ({reason}): {str(n.get('title', ''))[:60]}")
            continue
        if n.get("title"):
            n["title"] = clean_media_title(n["title"])
        kept.append(n)
    return kept


class CacheService:
    """Gerencia o armazenamento, deduplicação e ranqueamento das notícias."""

    def __init__(self, cache_path: str = "data/cache/news_cache.json"):
        self.cache_path = cache_path
        self._cache = self._load_cache()
        self._lock = threading.RLock()
        self.max_news_per_category = 20
        self.rotation_hours = 4

    def _load_cache(self) -> Dict:
        try:
            if os.path.exists(self.cache_path):
                with open(self.cache_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                # Migração: adiciona categorias que faltam e garante que todos tenham ID
                import hashlib
                expected = self._create_empty_cache()
                modified = False
                for cat, items in list(data.get("categories", {}).items()):
                    # Itens que não são notícia (playlist de vídeos etc.) saem do cache salvo
                    kept = filter_radio_news(items)
                    if len(kept) != len(items):
                        data["categories"][cat] = kept
                        modified = True
                    items = kept
                    for n in items:
                        if not n.get("id"):
                            unique_str = f"{n.get('title','')}{n.get('url','')}"
                            n["id"] = hashlib.md5(unique_str.encode()).hexdigest()[:12]
                            modified = True
                
                # Garante categorias básicas
                for cat in expected["categories"]:
                    if cat not in data.get("categories", {}):
                        data.setdefault("categories", {})[cat] = []
                        print(f"[CacheService] Nova categoria migrada: {cat}")
                        modified = True
                
                if modified:
                    self._cache = data
                    self._save_cache()
                return data
        except Exception as e:
            print(f"[CacheService] Erro ao carregar: {e}")
        return self._create_empty_cache()

    def _save_cache(self):
        try:
            os.makedirs(os.path.dirname(self.cache_path), exist_ok=True)
            with open(self.cache_path, 'w', encoding='utf-8') as f:
                json.dump(self._cache, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"[CacheService] Erro ao salvar: {e}")

    def _create_empty_cache(self) -> Dict:
        return {
            "last_update": None,
            "categories": {cat: [] for cat in [
                "geral", "politica", "economia", "esportes", "tecnologia",
                "entretenimento", "agronegocio", "ciencia", "educacao",
                "internacional", "previsao_do_tempo", "loterias", "curiosidades",
                "jogos_do_dia", "gov"
            ]},
            "read_history": []
        }

    LOCAL_CATS = ("regional", "times")  # saem com menos frequência: janela de 3 dias

    def _is_fresh(self, item: Dict, cat: str = "") -> bool:
        pub = item.get("published") or item.get("fetched_at") or datetime.now().isoformat()
        if (cat or item.get("category")) in self.LOCAL_CATS:
            try:
                dt = datetime.fromisoformat(str(pub).replace("Z", "+00:00")).replace(tzinfo=None)
                return dt > datetime.now() - timedelta(days=3)
            except Exception:
                return True
        return self._is_today(pub)

    def _is_today(self, date_str: str) -> bool:
        if not date_str:
            return False
        try:
            # Tenta ler formato ISO
            dt = datetime.fromisoformat(date_str)
            return dt.date() == datetime.now().date()
        except Exception:
            # Fallback para data no formato brasileiro dd/mm/yyyy hh:mm
            try:
                if "/" in date_str:
                    parts = date_str.split()[0].split("/")
                    if len(parts) == 3:
                        day = int(parts[0])
                        month = int(parts[1])
                        year = int(parts[2])
                        now = datetime.now()
                        return day == now.day and month == now.month and year == now.year
            except Exception:
                pass
        return False

    def process_and_save(self, raw_news: List[Dict[str, Any]], clear_first: bool = False):
        """Deduplica, ranqueia, MERGE com existentes, limpa velhas e salva."""
        with self._lock:
            # Filtra apenas notícias publicadas/geradas no dia de hoje
            raw_news = [n for n in raw_news if self._is_fresh(n)]
            # E só o que é notícia para ler no ar (sem playlist de vídeos, galerias...)
            raw_news = filter_radio_news(raw_news)
            
            if clear_first:
                print("[CacheService] Limpando cache antes de processar novas notícias...")
                for cat in self._cache["categories"]:
                    self._cache["categories"][cat] = []
            
            processed = self._deduplicate_and_rank(raw_news)
            self._cache["last_update"] = datetime.now().isoformat()
            # MERGE: mescla novas com existentes (não substitui!)
            existing = self._cache.get("categories", {})
            for cat, new_items in processed.items():
                if cat not in existing:
                    existing[cat] = new_items
                else:
                    # Adiciona apenas notícias realmente novas
                    existing_titles = set()
                    for n in existing[cat]:
                        existing_titles.add(re.sub(r'[^\w\s]', '', n.get("title", "").lower().strip()))
                    for item in new_items:
                        t = re.sub(r'[^\w\s]', '', item.get("title", "").lower().strip())
                        is_dup = False
                        for et in existing_titles:
                            if SequenceMatcher(None, t, et).ratio() > 0.8:
                                is_dup = True
                                break
                        if not is_dup:
                            existing[cat].append(item)
                            existing_titles.add(t)
                    # Ordena e limita
                    existing[cat] = sorted(
                        existing[cat],
                        key=lambda x: (x.get("is_breaking", False), x.get("relevance_score", 0)),
                        reverse=True
                    )[:self.max_news_per_category]
            self._cache["categories"] = existing
            self._cleanup_old_news()
            self._save_cache()

    def _deduplicate_and_rank(self, all_news: List[Dict]) -> Dict[str, List[Dict]]:
        categories_data = {cat: [] for cat in self._cache["categories"].keys()}
        unique_news: Dict[str, Dict] = {}

        for news in all_news:
            title_norm = re.sub(r'[^\w\s]', '', news["title"].lower().strip())
            
            # Atalho rápido O(1) para títulos idênticos
            if title_norm in unique_news:
                unique_news[title_norm]["relevance_score"] = min(100, unique_news[title_norm].get("relevance_score", 0) + 15)
                continue
                
            is_new = True
            len_title = len(title_norm)

            for seen_title, existing in unique_news.items():
                len_seen = len(seen_title)
                # Se a diferença de comprimento for maior que 20%, a similaridade fuzzy nunca passará de 0.8
                max_len = max(len_title, len_seen)
                if max_len > 0 and abs(len_title - len_seen) / max_len > 0.2:
                    continue

                if SequenceMatcher(None, title_norm, seen_title).ratio() > 0.8:
                    existing["relevance_score"] = min(100, existing.get("relevance_score", 0) + 15)
                    is_new = False
                    break

            if is_new:
                if not news.get("id"):
                    import hashlib
                    news["id"] = hashlib.md5((news["title"] + news.get("url", "")).encode()).hexdigest()[:12]
                if "fetched_at" not in news:
                    news["fetched_at"] = datetime.now().isoformat()
                unique_news[title_norm] = news

        for news in unique_news.values():
            cat = news.get("category", "geral")
            if cat not in categories_data:
                categories_data[cat] = []
            categories_data[cat].append(news)

        return categories_data

    def get_news_for_bulletin(self, count: int, categories: List[str]) -> List[Dict]:
        """Seleciona notícias para um boletim, respeitando rotação."""
        with self._lock:
            eligible = []
            rotation_cutoff = datetime.now() - timedelta(hours=self.rotation_hours)

            for cat in categories:
                for news in self._cache["categories"].get(cat, []):
                    last_read = news.get("last_read")
                    if last_read and datetime.fromisoformat(last_read) > rotation_cutoff:
                        continue
                    eligible.append(news)

            # Se não houver elegíveis, reseta rotação
            if not eligible:
                for cat in categories:
                    eligible.extend(self._cache["categories"].get(cat, []))

            selected = sorted(eligible, key=lambda x: x.get("relevance_score", 0), reverse=True)[:count]

            # Marca como lidas
            now_iso = datetime.now().isoformat()
            for news in selected:
                news["last_read"] = now_iso
                news["read_count"] = news.get("read_count", 0) + 1

            self._save_cache()
            return selected

    def get_news(self, category: str = "geral") -> List[Dict]:
        """Retorna notícias filtradas por categoria."""
        cat_key = category.lower().strip()
        return self._cache.get("categories", {}).get(cat_key, [])

    def get_all_news(self) -> Dict[str, List[Dict]]:
        return self._cache.get("categories", {})

    def _cleanup_old_news(self, max_hours: int = 48):
        """Remove notícias com mais de max_hours horas ou que não sejam do dia vigente."""
        cutoff = datetime.now() - timedelta(hours=max_hours)
        for cat in self._cache["categories"]:
            original = self._cache["categories"][cat]
            if cat in self.LOCAL_CATS:
                self._cache["categories"][cat] = [n for n in original if self._is_fresh(n, cat)]
                continue
            filtered = []
            for n in original:
                pub = n.get("published") or n.get("fetched_at")
                if pub:
                    try:
                        # Para manter, deve ter sido publicada hoje e estar dentro das últimas max_hours horas
                        dt = datetime.fromisoformat(pub)
                        if dt.date() == datetime.now().date() and dt > cutoff:
                            filtered.append(n)
                            continue
                    except (ValueError, TypeError):
                        # Caso de fallback usando a checagem flexível de data
                        if self._is_today(pub):
                            filtered.append(n)
                            continue
                else:
                    # Sem data, mantém preventivamente
                    filtered.append(n)
            self._cache["categories"][cat] = filtered

    def delete_news(self, category_or_id: str, news_id: str = None):
        """Remove notícia por id. Aceita (category, id) ou apenas (id)."""
        with self._lock:
            if news_id is None:
                # Chamado com apenas 1 arg: delete_news(news_id)
                target_id = category_or_id
                for cat in self._cache["categories"]:
                    self._cache["categories"][cat] = [n for n in self._cache["categories"][cat] if n.get("id") != target_id]
            else:
                # Chamado com 2 args: delete_news(category, news_id)
                cat = category_or_id
                if cat in self._cache["categories"]:
                    self._cache["categories"][cat] = [n for n in self._cache["categories"][cat] if n.get("id") != news_id]
            self._save_cache()

    def get_news_by_id(self, category: str, news_id: str) -> Optional[Dict]:
        """Busca notícia por ID dentro de uma categoria, com fallback global."""
        with self._lock:
            # Primeiro tenta na categoria especificada
            news_list = self._cache.get("categories", {}).get(category, [])
            for n in news_list:
                if n.get("id") == news_id:
                    return n
            # Fallback: busca em todas as categorias
            for cat, cat_news in self._cache.get("categories", {}).items():
                if cat == category:
                    continue
                for n in cat_news:
                    if n.get("id") == news_id:
                        return n
        return None

    def mark_as_read(self, category: str, news_id: str):
        """Marca notícia como lida."""
        with self._lock:
            news_list = self._cache.get("categories", {}).get(category, [])
            for n in news_list:
                if n.get("id") == news_id:
                    n["last_read"] = datetime.now().isoformat()
                    n["read_count"] = n.get("read_count", 0) + 1
                    self._save_cache()
                    return

    def _normalize_for_tts(self, text: str) -> str:
        """Normaliza texto para TTS (expande siglas, moedas)."""
        try:
            from .normalization_service import NormalizationService
            return NormalizationService().normalize(text)
        except Exception:
            return text

    def get_count(self) -> int:
        """Total de notícias em todas as categorias."""
        total = 0
        for cat_news in self._cache.get("categories", {}).values():
            total += len(cat_news)
        return total

    def download_audio(self, url: str, news_id: str) -> Optional[str]:
        """Baixa áudio de URL para cache local. Retorna path local ou None."""
        try:
            import requests
            audio_dir = os.path.join(os.path.dirname(self.cache_path), "news_audio")
            os.makedirs(audio_dir, exist_ok=True)
            ext = ".mp3" if ".mp3" in url else ".wav"
            local_path = os.path.join(audio_dir, f"{news_id}{ext}")
            if os.path.exists(local_path):
                return local_path
            resp = requests.get(url, timeout=30, stream=True)
            if resp.status_code == 200:
                with open(local_path, 'wb') as f:
                    for chunk in resp.iter_content(8192):
                        f.write(chunk)
                print(f"[CacheService] Áudio baixado: {os.path.basename(local_path)}")
                return local_path
        except Exception as e:
            print(f"[CacheService] Erro ao baixar áudio: {e}")
        return None
