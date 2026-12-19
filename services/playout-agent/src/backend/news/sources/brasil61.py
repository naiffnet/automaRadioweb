"""
═══════════════════════════════════════════════════════════════════════════════
                    Brasil 61 Source
═══════════════════════════════════════════════════════════════════════════════

Fonte Brasil 61 com suporte a autenticação e áudio.
"""

import re
from typing import Dict, List

import feedparser
import requests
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


class Brasil61Source(NewsSource):
    """
    Fonte Brasil 61.
    
    Features:
    - Suporte a autenticação para conteúdo completo
    - Extração de áudio das matérias
    - Deep scraping
    """

    def __init__(self):
        self._session = requests.Session()
        self._session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        self._logged_in = False

    @property
    def name(self) -> str:
        return "Brasil 61"

    @property
    def base_url(self) -> str:
        return "https://brasil61.com/noticias/rss"

    @property
    def categories(self) -> Dict[str, str]:
        return {
            "geral": "",
        }

    @property
    def trust_score(self) -> int:
        return 85

    def supports_deep_scrape(self) -> bool:
        return True

    def _authenticate(self) -> bool:
        """Faz login no Brasil 61"""
        if self._logged_in:
            return True

        try:
            login_url = "https://brasil61.com/login"
            r = self._session.get(login_url, timeout=10)
            soup = BeautifulSoup(r.text, 'html.parser')
            token_input = soup.find('input', {'name': 'authenticity_token'})
            token = token_input.get('value') if token_input else ""

            data = {
                "authenticity_token": token,
                "email": "metropolitanaeldorado@gmail.com",
                "commit": "Entrar"
            }

            resp = self._session.post(login_url, data=data, timeout=10)
            if resp.status_code == 200:
                print("[Brasil61Source] Login realizado com sucesso")
                self._logged_in = True
                return True
        except Exception as e:
            print(f"[Brasil61Source] Falha no login: {e}")
        return False

    async def fetch(self, category: str = "geral") -> List[NewsItem]:
        """Busca notícias do Brasil 61"""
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
                audio_url = None

                # Deep scrape para conteúdo completo e áudio
                if link:
                    deep_data = await self.deep_scrape(link)
                    if isinstance(deep_data, dict):
                        if deep_data.get("content"):
                            summary = reconstruct_radio_text(deep_data["content"])
                        audio_url = deep_data.get("audio_url")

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
                    audio_url=audio_url,
                ))

        except Exception as e:
            print(f"[Brasil61Source] Erro ao buscar: {e}")

        return news_items

    async def deep_scrape(self, url: str) -> Dict:
        """Faz scraping profundo do Brasil 61 (Texto + Áudio)"""
        result = {"content": "", "audio_url": None}

        try:
            self._authenticate()

            response = self._session.get(url, timeout=10)
            if response.status_code != 200:
                return result

            soup = BeautifulSoup(response.text, 'html.parser')

            # Extrai Áudio
            audio_link = soup.find('a', href=re.compile(r'/download/final/'))
            if audio_link:
                href = audio_link['href']
                result["audio_url"] = "https://brasil61.com" + href if href.startswith('/') else href

            # Extrai Conteúdo
            body = (soup.find('div', class_='materia-body') or
                    soup.find('div', class_='conteudo-materias') or
                    soup.find('div', id='conteudo-materia') or
                    soup.find('article'))

            if body:
                for tag in body(['script', 'style', 'iframe', 'ins', 'form', 'button', 'svg']):
                    tag.decompose()

                text = body.get_text(separator=' ').strip()
                text = re.sub(r'\s+', ' ', text)
                result["content"] = text

        except Exception as e:
            print(f"[Brasil61Source] Erro no deep scrape: {e}")

        return result
