"""
═══════════════════════════════════════════════════════════════════════════════
                    G1 Source - Portal G1 (Globo)
═══════════════════════════════════════════════════════════════════════════════

Fonte de notícias do portal G1.
Suporta deep scraping para conteúdo completo.
"""

import re
from typing import Dict, List

import aiohttp
import feedparser
from bs4 import BeautifulSoup

from ..base.source import NewsItem, NewsSource
from ..rules import (
    clean_content,
    clean_html,
    detect_category,
    detect_region,
    is_breaking_news,
    is_clickbait,
    reconstruct_radio_text,
)


class G1Source(NewsSource):
    """
    Fonte G1 - Portal de notícias da Globo.
    
    Categorias disponíveis:
    - geral, politica, economia, tecnologia, ciencia, mundo
    """

    @property
    def name(self) -> str:
        return "G1"

    @property
    def base_url(self) -> str:
        return "https://g1.globo.com/rss/g1/"

    @property
    def categories(self) -> Dict[str, str]:
        return {
            "geral": "",
            "politica": "politica/",
            "economia": "economia/",
            "tecnologia": "tecnologia/",
            "ciencia": "ciencia-e-saude/",
            "mundo": "mundo/",
        }

    @property
    def trust_score(self) -> int:
        return 90  # Alta confiabilidade

    def supports_deep_scrape(self) -> bool:
        return True

    async def fetch(self, category: str = "geral") -> List[NewsItem]:
        """Busca notícias do G1"""
        url = self.get_category_url(category)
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

                # Descarta clickbait
                if is_clickbait(title):
                    continue

                # Limpa HTML
                summary = clean_html(description_raw)

                # Deep scrape para conteúdo completo
                if link:
                    deep_content = await self.deep_scrape(link)
                    if deep_content:
                        summary = reconstruct_radio_text(deep_content)

                # Limpa conteúdo (remove boilerplate)
                title = clean_content(title)
                summary = clean_content(summary)

                if not title or len(summary) < 50:
                    continue

                # Detecta categoria e região
                detected_cat = detect_category(title, summary, category)
                region = detect_region(title, summary, description_raw)

                # Calcula relevância
                relevance = self._calculate_relevance(title, summary)

                news_items.append(NewsItem(
                    title=title,
                    summary=summary,
                    url=link,
                    source_name=self.name,
                    category=detected_cat,
                    region=region,
                    relevance_score=relevance,
                    is_breaking=is_breaking_news(title),
                ))

        except Exception as e:
            print(f"[G1Source] Erro ao buscar {url}: {e}")

        return news_items

    async def deep_scrape(self, url: str) -> str:
        """Faz scraping profundo do conteúdo do G1"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=10) as response:
                    if response.status != 200:
                        return ""

                    html = await response.text()
                    soup = BeautifulSoup(html, 'html.parser')

                    # G1 usa geralmente .content-text__container
                    content_blocks = soup.find_all('div', class_=re.compile(r'content-text__container'))
                    if not content_blocks:
                        content_blocks = soup.find_all('p', class_='content-text__container')

                    if content_blocks:
                        paragraphs = [block.get_text().strip() for block in content_blocks if block.get_text().strip()]
                        return " ".join(paragraphs)

                    # Fallback: article body
                    article = soup.find('article')
                    if article:
                        for tag in article(['script', 'style', 'iframe', 'ins', 'form', 'button', 'svg', 'aside']):
                            tag.decompose()
                        return article.get_text(separator=' ').strip()

        except Exception as e:
            print(f"[G1Source] Erro no deep scrape: {e}")

        return ""

    def _calculate_relevance(self, title: str, summary: str) -> int:
        """Calcula score de relevância"""
        score = self.trust_score * 0.5

        if len(summary) > 100:
            score += 10
        if len(summary) > 200:
            score += 10
        if is_breaking_news(title):
            score += 20

        return min(100, int(score))
