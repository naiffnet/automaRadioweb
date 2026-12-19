"""
═══════════════════════════════════════════════════════════════════════════════
                    Google News Source
═══════════════════════════════════════════════════════════════════════════════

Fonte Google News com deep scraping genérico.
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


class GoogleNewsSource(NewsSource):
    """
    Fonte Google News Brasil.
    
    Features:
    - Agrega notícias de múltiplas fontes
    - Deep scraping genérico
    """

    @property
    def name(self) -> str:
        return "Google News"

    @property
    def base_url(self) -> str:
        return "https://news.google.com/rss?hl=pt-BR&gl=BR&ceid=BR:pt-419"

    @property
    def categories(self) -> Dict[str, str]:
        return {
            "geral": "",
        }

    @property
    def trust_score(self) -> int:
        return 80  # Variável pois agrega múltiplas fontes

    def supports_deep_scrape(self) -> bool:
        return True

    async def fetch(self, category: str = "geral") -> List[NewsItem]:
        """Busca notícias do Google News"""
        news_items = []

        try:
            feed = feedparser.parse(self.base_url)

            for entry in feed.entries[:30]:
                title = entry.get("title", "").strip()
                description_raw = (entry.get("summary") or entry.get("description") or "").strip()
                link = entry.get("link", "")

                if not title:
                    continue

                if is_clickbait(title):
                    continue

                summary = clean_html(description_raw)

                # Deep scrape se conteúdo for curto
                if link and len(summary) < 200:
                    deep_content = await self.deep_scrape(link)
                    if deep_content:
                        summary = reconstruct_radio_text(deep_content)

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
            print(f"[GoogleNewsSource] Erro ao buscar: {e}")

        return news_items

    async def deep_scrape(self, url: str) -> str:
        """Faz scraping genérico de qualquer site"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=10, allow_redirects=True) as response:
                    if response.status != 200:
                        return ""

                    html = await response.text()
                    soup = BeautifulSoup(html, 'html.parser')

                    # Remove elementos indesejados
                    for tag in soup(['script', 'style', 'iframe', 'ins', 'form', 'button', 'svg', 'aside', 'nav', 'header', 'footer']):
                        tag.decompose()

                    # Busca corpo principal
                    article = (soup.find('article') or
                               soup.find('div', class_=re.compile(r'article|post|content|body|materia', re.I)) or
                               soup.find('main'))

                    if article:
                        paragraphs = article.find_all('p')
                        if paragraphs:
                            text = " ".join([p.get_text().strip() for p in paragraphs if len(p.get_text().strip()) > 30])
                            return text

                    # Fallback: todos os parágrafos relevantes
                    all_paragraphs = soup.find_all('p')
                    text = " ".join([p.get_text().strip() for p in all_paragraphs if len(p.get_text().strip()) > 40])
                    return text

        except Exception as e:
            print(f"[GoogleNewsSource] Erro no deep scrape ({url}): {e}")

        return ""
