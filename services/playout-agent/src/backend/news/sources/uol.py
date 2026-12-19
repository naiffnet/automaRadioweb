"""
═══════════════════════════════════════════════════════════════════════════════
                    UOL Source - Portal UOL
═══════════════════════════════════════════════════════════════════════════════

Fonte de notícias do portal UOL.
"""

from typing import Dict, List

import feedparser

from ..base.source import NewsItem, NewsSource
from ..rules import clean_content, clean_html, detect_category, detect_region, is_breaking_news, is_clickbait


class UOLSource(NewsSource):
    """
    Fonte UOL - Portal de notícias.
    """

    @property
    def name(self) -> str:
        return "UOL"

    @property
    def base_url(self) -> str:
        return "https://rss.uol.com.br/feed/noticias.xml"

    @property
    def categories(self) -> Dict[str, str]:
        return {
            "geral": "",
        }

    @property
    def trust_score(self) -> int:
        return 85

    async def fetch(self, category: str = "geral") -> List[NewsItem]:
        """Busca notícias do UOL"""
        url = self.base_url  # UOL não tem categorias no RSS
        news_items = []

        try:
            feed = feedparser.parse(url)

            for entry in feed.entries[:30]:
                title = entry.get("title", "").strip()
                description_raw = (entry.get("summary") or entry.get("description") or "").strip()
                link = entry.get("link", "")
                published = entry.get("published", entry.get("updated", ""))

                if not title:
                    continue

                if is_clickbait(title):
                    continue

                summary = clean_html(description_raw)
                title = clean_content(title)
                summary = clean_content(summary)

                if not title or len(summary) < 50:
                    continue

                detected_cat = detect_category(title, summary, "geral")
                region = detect_region(title, summary)

                relevance = int(self.trust_score * 0.5)
                if len(summary) > 100:
                    relevance += 10
                if is_breaking_news(title):
                    relevance += 20

                news_items.append(NewsItem(
                    title=title,
                    summary=summary,
                    url=link,
                    source_name=self.name,
                    category=detected_cat,
                    region=region,
                    relevance_score=min(100, relevance),
                    is_breaking=is_breaking_news(title),
                ))

        except Exception as e:
            print(f"[UOLSource] Erro ao buscar {url}: {e}")

        return news_items
