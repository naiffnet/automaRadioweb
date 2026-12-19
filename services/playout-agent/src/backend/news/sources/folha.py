"""
═══════════════════════════════════════════════════════════════════════════════
                    Folha Source - Folha de São Paulo
═══════════════════════════════════════════════════════════════════════════════

Fonte de notícias da Folha de São Paulo.
"""

from typing import Dict, List

import feedparser

from ..base.source import NewsItem, NewsSource
from ..rules import clean_content, clean_html, detect_category, detect_region, is_breaking_news, is_clickbait


class FolhaSource(NewsSource):
    """
    Fonte Folha de São Paulo.
    
    Categorias:
    - geral, brasil, mundo, economia
    """

    @property
    def name(self) -> str:
        return "Folha"

    @property
    def base_url(self) -> str:
        return "https://feeds.folha.uol.com.br/"

    @property
    def categories(self) -> Dict[str, str]:
        return {
            "geral": "emcimadahora/rss091.xml",
            "brasil": "poder/rss091.xml",
            "mundo": "mundo/rss091.xml",
            "economia": "mercado/rss091.xml",
        }

    @property
    def trust_score(self) -> int:
        return 90

    async def fetch(self, category: str = "geral") -> List[NewsItem]:
        """Busca notícias da Folha"""
        url = self.get_category_url(category)
        news_items = []

        try:
            feed = feedparser.parse(url)

            for entry in feed.entries[:30]:
                title = entry.get("title", "").strip()
                description_raw = (entry.get("summary") or entry.get("description") or "").strip()
                link = entry.get("link", "")

                if not title:
                    continue

                if is_clickbait(title):
                    continue

                summary = clean_html(description_raw)
                title = clean_content(title)
                summary = clean_content(summary)

                if not title or len(summary) < 50:
                    continue

                detected_cat = detect_category(title, summary, category)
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
            print(f"[FolhaSource] Erro ao buscar {url}: {e}")

        return news_items
