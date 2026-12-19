from typing import Any, Dict, List

from bs4 import BeautifulSoup

from .base import BaseScraper


class OlharDigitalScraper(BaseScraper):
    """Scraper para jogos do dia no Olhar Digital."""

    def fetch(self) -> List[Dict[str, Any]]:
        url = "https://olhardigital.com.br/esportes/jogos/"
        news_items = []
        try:
            response = self.session.get(url, timeout=15)
            if response.status_code != 200: return []

            soup = BeautifulSoup(response.text, 'html.parser')
            for h2 in soup.find_all('h2'):
                teams = h2.get_text(" ", strip=True)
                if not teams or " vs " not in teams.lower(): continue

                time_str = h2.find_next('p').get_text(strip=True) if h2.find_next('p') else ""

                channels = "Não informado"
                h3 = h2.find_next('h3')
                if h3 and "assistir" in h3.get_text().lower():
                    chan_p = h3.find_next(['p', 'div'])
                    if chan_p: channels = chan_p.get_text(" ", strip=True).replace("\n", " ").strip()

                if teams and time_str:
                    news_items.append({
                        "title": f"{teams} ({time_str})",
                        "description": f"Onde assistir: {channels}",
                        "source": "Olhar Digital (Agenda)",
                        "url": url,
                        "category": "jogos_do_dia",
                        "image_url": "https://upload.wikimedia.org/wikipedia/commons/thumb/d/d3/Soccerball.svg/512px-Soccerball.svg.png",
                        "trust_score": 85
                    })
        except Exception as e:
            print(f"[OlharDigitalScraper] Erro ao buscar jogos: {e}")
        return news_items
