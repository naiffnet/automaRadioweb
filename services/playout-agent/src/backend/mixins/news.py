from datetime import datetime

from PyQt6.QtCore import pyqtSlot


class BackendNewsMixin:
    """Mixin para lógica da Aba de Notícias."""

    @pyqtSlot(result=list)
    def getNewsCategories(self):
        """Retorna categorias de notícias com contagem real."""
        if not hasattr(self, 'news_cache') or self.news_cache is None:
            return [{"id": "favoritos", "name": "⭐ FAVORITOS", "count": 0}]

        enabled_cats = self.settings_service.get("newsCategories", [])

        with self.news_cache._lock:
            categories_data = self.news_cache._cache.get("categories", {})
            result = []

            for cat_id, news_list in categories_data.items():
                local = cat_id in ("regional", "times")  # portal personalizado: sempre visível
                if cat_id not in enabled_cats and not local:
                    continue

                min_len = 0 if local else 50  # Google News traz resumos curtos
                count = len([n for n in news_list if len((n.get("summary", "") or n.get("description", "")).strip()) >= min_len])
                if count > 0:
                    friendly_names = {
                        "geral": "Geral", "politica": "Política", "economia": "Economia",
                        "esportes": "Esportes", "tecnologia": "Tecnologia", "entretenimento": "Entretenimento",
                        "internacional": "Mundo", "ciencia": "Ciência", "natureza": "Natureza",
                        "educacao": "Educação", "turismo": "Turismo", "loterias": "Loterias",
                        "curiosidades": "Curiosidades", "agronegocio": "Agronegócio",
                        "jogos_do_dia": "⚽ Jogos do Dia", "gov": "🏛️ .GOV",
                        "previsao_do_tempo": "⛅ Previsão do Tempo",
                        "regional": "📍 Minha Cidade", "times": "⚽ Meus Times"
                    }

                    result.append({
                        "id": cat_id,
                        "name": friendly_names.get(cat_id, cat_id.capitalize()),
                        "count": count
                    })

            order = {"regional": 0, "times": 1}  # Minha Cidade e Meus Times primeiro
            result = sorted(result, key=lambda x: (order.get(x["id"], 2), x["name"]))
            result.insert(0, {"id": "favoritos", "name": "⭐ FAVORITOS", "count": 0})
            return result

    def _format_news_item(self, n):
        source = n.get("source", "Desconhecido")
        pub_date = n.get("published", "")
        res_subtitle = n.get("subtitle", "")
        res_description = n.get("description", "")
        res_content = n.get("summary", "") or n.get("description", "")
        
        nid = n.get("id", "")
        if not nid:
            import hashlib
            unique_str = f"{n.get('title','')}{n.get('url','')}"
            nid = hashlib.md5(unique_str.encode()).hexdigest()[:12]

        if not res_subtitle:
            res_subtitle = f"{source} • {n.get('category', '').capitalize()} • {pub_date[:16] if pub_date else ''}"

        if res_description and res_content.startswith(res_description):
            res_description = ""

        return {
            "id": nid,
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
    def getNewsByCategory(self, category):
        with self.news_cache._lock:
            news_list = self.news_cache._cache.get("categories", {}).get(category, [])
            return [self._format_news_item(n) for n in news_list]

    @pyqtSlot(str, str, list, str, result=list)
    def getFilteredNews(self, category, keywords, priority_categories, selected_region="nacional"):
        # A aba Notícias pode pedir dados antes do módulo de notícias subir (ex.: app reaberto nessa aba).
        # Sem esta guarda o AttributeError dentro do slot derrubava o app inteiro (PyQt6 aborta).
        if getattr(self, 'news_cache', None) is None:
            return []
        keywords = keywords.strip().lower()
        search_terms = keywords.split() if keywords else []
        selected_region = selected_region.lower()

        with self.news_cache._lock:
            categories_data = self.news_cache._cache.get("categories", {})

            if category == "favoritos" and not search_terms:
                all_raw_list = []
                for p_cat in priority_categories:
                    all_raw_list.extend(categories_data.get(p_cat, []))
                
                all_raw_map = {}
                for n in all_raw_list:
                    nid = n.get("id") or f"gen_{hash(n.get('title',''))}"
                    all_raw_map[nid] = n
                all_raw = all_raw_map.values()
            elif search_terms:
                all_raw_list = []
                for cat_news in categories_data.values():
                    all_raw_list.extend(cat_news)
                
                all_raw_map = {}
                for n in all_raw_list:
                    nid = n.get("id") or f"gen_{hash(n.get('title',''))}"
                    all_raw_map[nid] = n
                all_raw = all_raw_map.values()
            else:
                all_raw = categories_data.get(category, [])

            result = []
            for n in all_raw:
                formatted = self._format_news_item(n)
                if selected_region != "nacional" and formatted["region"] != selected_region:
                    continue
                if search_terms:
                    text_to_search = (formatted["title"] + " " + formatted["summary"]).lower()
                    if not all(term in text_to_search for term in search_terms):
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

    @pyqtSlot(str, str)
    def toggleNewsRead(self, category, news_id):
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
    def markNewsAsRead(self, category, news_id):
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
    def updateNewsData(self, category, news_id, new_description, new_summary):
        with self.news_cache._lock:
            news_list = self.news_cache._cache.get("categories", {}).get(category, [])
            for news in news_list:
                if news.get("id") == news_id:
                    news["description"] = new_description
                    news["summary"] = new_summary
                    self.news_cache._save_cache()
                    break

    @pyqtSlot(str, str)
    def speakSingleNews(self, category, news_id):
        print(f"[NewsMixin] speakSingleNews: cat={category}, id={news_id}")
        if self._current_news_id == news_id:
            self.stopOverlay()
            return

        news_item = self.news_cache.get_news_by_id(category, news_id)
        if not news_item:
            print(f"[NewsMixin] ERRO: Notícia {news_id} não encontrada na categoria '{category}'!")
            return

        if self._current_news_id:
            self.stopOverlay()

        self._current_news_id = news_id
        title = news_item.get("title", "")
        subtitle = news_item.get("subtitle", "")
        content = news_item.get("summary", "")

        reading_text = f"{title}. "
        if subtitle and subtitle not in content[:100]:
            reading_text += f"{subtitle}. "
        reading_text += content[:1500] if len(content) > 1500 else content

        voice_id = self.settings_service.get("newsVoice", "cadu")
        speed = self.settings_service.get("newsSpeed", 1.0)
        reading_text = self.news_cache._normalize_for_tts(reading_text)

        self.voice_engine.synthesize(reading_text, voice_id, category="news_manual", speed_override=speed)
        self.news_cache.mark_as_read(category, news_id)

    @pyqtSlot(str, str)
    def deleteNews(self, category: str, news_id: str):
        self.news_cache.delete_news(category, news_id)

    @pyqtSlot()
    def forceNewsUpdate(self):
        print(f"[NewsMixin] forceNewsUpdate chamado. news_module={getattr(self, 'news_module', None)}")
        if hasattr(self, 'news_module') and self.news_module:
            services = self.news_module.get_services()
            print("[NewsMixin] Chamando update_cache com limpeza...")
            services["update_cache"](clear_first=True)
        else:
            print("[NewsMixin] ERRO: news_module não encontrado!")

    @pyqtSlot()
    def updateNewsCache(self):
        if hasattr(self, 'news_module') and self.news_module:
            services = self.news_module.get_services()
            services["update_cache"](clear_first=True)

    @pyqtSlot(result=str)
    def getNewsScript(self):
        source = self.settings_service.get("newsHourSource", "g1")
        return self.ai_service.news_hour.getNewsScript(source, "geral")

