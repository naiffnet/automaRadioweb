"""
═══════════════════════════════════════════════════════════════════════════════
                    NEWS CONTROLLER - Controlador de Notícias
═══════════════════════════════════════════════════════════════════════════════

Centraliza toda a lógica de notícias: cache, categorias, filtros e reprodução.
Extraído do monolítico backend.py na Fase 6 da refatoração modular.
"""

from datetime import datetime
from typing import TYPE_CHECKING, Any, Dict, List, Optional

from PyQt6.QtCore import QObject, pyqtSignal, pyqtSlot

if TYPE_CHECKING:
    from src.backend.context import AppContext
    from src.backend.services.settings_service import SettingsService
    from src.modules.ai_voice.services.voice_service import VoiceEngine
    from src.modules.news.services.cache_service import CacheService


class NewsController(QObject):
    """Controlador de notícias para cache, categorias, filtros e reprodução."""

    # Signals
    newsUpdated = pyqtSignal()
    newsUpdatingChanged = pyqtSignal(bool)
    newsPlaybackStarted = pyqtSignal(str)  # news_id
    newsPlaybackStopped = pyqtSignal()

    # Mapeamento de categorias para nomes amigáveis
    CATEGORY_NAMES = {
        "geral": "Geral", "politica": "Política", "economia": "Economia",
        "esportes": "Esportes", "tecnologia": "Tecnologia", "entretenimento": "Entretenimento",
        "internacional": "Mundo", "ciencia": "Ciência", "natureza": "Natureza",
        "educacao": "Educação", "turismo": "Turismo", "loterias": "Loterias",
        "curiosidades": "Curiosidades", "agronegocio": "Agronegócio",
        "jogos_do_dia": "⚽ Jogos do Dia", "gov": "🏛️ .GOV"
    }

    def __init__(
        self,
        news_cache: "CacheService",
        voice_engine: "VoiceEngine",
        settings: "SettingsService",
        context: Optional["AppContext"] = None,
        parent: Optional[QObject] = None
    ):
        super().__init__(parent)
        self.news_cache = news_cache
        self.voice_engine = voice_engine
        self.settings = settings
        self._context = context

        # Estado interno
        self._updating = False
        self._current_news_id = None

    # ═══════════════════════════════════════════════════════════════════════════
    # PROPRIEDADES
    # ═══════════════════════════════════════════════════════════════════════════

    @property
    def is_updating(self) -> bool:
        return self._updating

    @property
    def current_news_id(self) -> Optional[str]:
        return self._current_news_id

    # ═══════════════════════════════════════════════════════════════════════════
    # CACHE
    # ═══════════════════════════════════════════════════════════════════════════

    @pyqtSlot()
    def update_cache(self):
        """Atualiza o cache de notícias via scraper."""
        if self._context:
            news_mod = self._context.get_module("news")
            if news_mod:
                services = news_mod.get_services()
                services["update_cache"]()

    @pyqtSlot(result=int)
    def get_cache_count(self) -> int:
        """Retorna a contagem total de notícias no cache."""
        return self.news_cache.get_count()

    @pyqtSlot(result=list)
    def get_sources(self) -> List[str]:
        """Retorna fontes de notícias disponíveis."""
        return ["g1", "cnn", "jovem_pan"]

    # ═══════════════════════════════════════════════════════════════════════════
    # CATEGORIAS
    # ═══════════════════════════════════════════════════════════════════════════

    @pyqtSlot(result=list)
    def get_categories(self) -> List[Dict[str, Any]]:
        """Retorna categorias de notícias com contagem real (filtrada)."""
        enabled_cats = self.settings.get("newsCategories", [])

        with self.news_cache._lock:
            categories_data = self.news_cache._cache.get("categories", {})
            result = []

            for cat_id, news_list in categories_data.items():
                if cat_id not in enabled_cats:
                    continue

                count = len([n for n in news_list if len(n.get("summary", "").strip()) >= 100])
                if count > 0:
                    result.append({
                        "id": cat_id,
                        "name": self.CATEGORY_NAMES.get(cat_id, cat_id.capitalize()),
                        "count": count
                    })

            result = sorted(result, key=lambda x: x["name"])
            result.insert(0, {"id": "favoritos", "name": "⭐ FAVORITOS", "count": 0})
            return result

    # ═══════════════════════════════════════════════════════════════════════════
    # LISTAGEM E FILTROS
    # ═══════════════════════════════════════════════════════════════════════════

    def _format_news_item(self, n: Dict) -> Dict[str, Any]:
        """Helper para formatar notícia do cache para a UI."""
        source = n.get("source", "Desconhecido")
        pub_date = n.get("published", "")
        res_subtitle = n.get("subtitle", "")
        res_description = n.get("description", "")
        res_content = n.get("summary", "")

        if not res_subtitle:
            res_subtitle = f"{source} • {n.get('category', '').capitalize()} • {pub_date[:16] if pub_date else ''}"

        if res_description and res_content.startswith(res_description):
            res_description = ""

        return {
            "id": n.get("id", ""),
            "title": n.get("title", "Sem título"),
            "subtitle": res_subtitle,
            "description": res_description,
            "summary": res_content,
            "source": source,
            "url": n.get("url", ""),
            "audio_url": n.get("audio_url", ""),
            "isRead": n.get("last_read") is not None,
            "isBreaking": n.get("is_breaking", False),
            "relevanceScore": n.get("relevance_score", 0),
            "category": n.get("category", ""),
            "region": n.get("region", "nacional"),
            "image_url": n.get("image_url", "")
        }

    @pyqtSlot(str, result=list)
    def get_by_category(self, category: str) -> List[Dict[str, Any]]:
        """Retorna notícias formatadas para a UI."""
        with self.news_cache._lock:
            news_list = self.news_cache._cache.get("categories", {}).get(category, [])
            return [self._format_news_item(n) for n in news_list]

    @pyqtSlot(str, str, list, str, result=list)
    def get_filtered(self, category: str, keywords: str, priority_categories: List[str], selected_region: str = "nacional") -> List[Dict[str, Any]]:
        """Retorna notícias filtradas por palavras-chave, priorizadas por categorias e região."""
        keywords = keywords.strip().lower()
        search_terms = keywords.split() if keywords else []
        selected_region = selected_region.lower()

        with self.news_cache._lock:
            categories_data = self.news_cache._cache.get("categories", {})

            if category == "favoritos" and not search_terms:
                all_raw_list = []
                for p_cat in priority_categories:
                    all_raw_list.extend(categories_data.get(p_cat, []))
                all_raw = {n["id"]: n for n in all_raw_list}.values()
            elif search_terms:
                all_raw_list = []
                for cat_news in categories_data.values():
                    all_raw_list.extend(cat_news)
                all_raw = {n["id"]: n for n in all_raw_list}.values()
            else:
                all_raw = categories_data.get(category, [])

            result = []
            for n in all_raw:
                formatted = self._format_news_item(n)

                if selected_region != "nacional" and formatted["region"] != selected_region:
                    continue

                if search_terms:
                    text = (formatted["title"] + " " + formatted["summary"]).lower()
                    if not all(term in text for term in search_terms):
                        continue

                score = formatted["relevanceScore"]
                if formatted["category"] in priority_categories:
                    score += 50
                    if formatted["category"] != category:
                        score += 50
                if search_terms:
                    score += 20

                formatted["relevanceScore"] = score
                result.append(formatted)

            return sorted(result, key=lambda x: (x["relevanceScore"], x["isBreaking"]), reverse=True)

    # ═══════════════════════════════════════════════════════════════════════════
    # MARCAÇÃO E EDIÇÃO
    # ═══════════════════════════════════════════════════════════════════════════

    @pyqtSlot(str, str)
    def toggle_read(self, category: str, news_id: str):
        """Alterna o status de lida de uma notícia."""
        with self.news_cache._lock:
            news_list = self.news_cache._cache.get("categories", {}).get(category, [])
            for news in news_list:
                if news.get("id") == news_id:
                    if news.get("last_read") is not None:
                        news["last_read"] = None
                    else:
                        news["last_read"] = datetime.now().isoformat()
                        news["read_count"] = news.get("read_count", 0) + 1
                    self.news_cache._save_cache()
                    break

    @pyqtSlot(str, str)
    def mark_as_read(self, category: str, news_id: str):
        """Marca uma notícia como lida."""
        with self.news_cache._lock:
            news_list = self.news_cache._cache.get("categories", {}).get(category, [])
            for news in news_list:
                if news.get("id") == news_id:
                    if news.get("last_read") is None:
                        news["last_read"] = datetime.now().isoformat()
                        news["read_count"] = news.get("read_count", 0) + 1
                        self.news_cache._save_cache()
                    break

    @pyqtSlot(str, str, str, str)
    def update_content(self, category: str, news_id: str, new_description: str, new_summary: str):
        """Atualiza a descrição e o conteúdo de uma notícia no cache."""
        with self.news_cache._lock:
            news_list = self.news_cache._cache.get("categories", {}).get(category, [])
            for news in news_list:
                if news.get("id") == news_id:
                    news["description"] = new_description
                    news["summary"] = new_summary
                    self.news_cache._save_cache()
                    print(f"[NewsController] Notícia {news_id} atualizada.")
                    break

    # ═══════════════════════════════════════════════════════════════════════════
    # REPRODUÇÃO
    # ═══════════════════════════════════════════════════════════════════════════

    @pyqtSlot(str, str)
    def speak(self, category: str, news_id: str):
        """Sintetiza e lê uma notícia específica (modo inline, com toggle)."""
        if self._current_news_id == news_id:
            print(f"[NewsController] Toggle: Interrompendo notícia {news_id}")
            self.stop_playback()
            return

        news_item = self.news_cache.get_news_by_id(category, news_id)
        if not news_item:
            return

        if self._current_news_id:
            self.stop_playback()

        self._current_news_id = news_id
        title = news_item.get("title", "")
        subtitle = news_item.get("subtitle", "")
        content = news_item.get("summary", "")

        reading_text = f"{title}. "
        if subtitle and subtitle not in content[:100]:
            reading_text += f"{subtitle}. "
        reading_text += content[:1500] if len(content) > 1500 else content

        voice_id = self.settings.get("newsVoice", "cadu")
        speed = self.settings.get("newsSpeed", 1.0)

        reading_text = self.news_cache._normalize_for_tts(reading_text)

        print(f"[NewsController] Lendo notícia: {news_id} (Voz: {voice_id})")
        self.voice_engine.synthesize(reading_text, voice_id, category="news_manual", speed_override=speed)
        self.news_cache.mark_as_read(category, news_id)
        self.newsPlaybackStarted.emit(news_id)

    @pyqtSlot()
    def stop_playback(self):
        """Para a reprodução de notícia atual."""
        self._current_news_id = None
        self.newsPlaybackStopped.emit()
