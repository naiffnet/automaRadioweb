import re
from typing import Any, Dict, List

from bs4 import BeautifulSoup

from .base import BaseScraper


class Brasil61Scraper(BaseScraper):
    """Scraper focado no Brasil 61 com Autenticação e Deep Scraping."""

    def __init__(self, session=None):
        super().__init__(session)
        self._logged_in = False

    def authenticate(self) -> bool:
        """Faz login no Brasil 61 usando apenas o e-mail."""
        if self._logged_in: return True
        if getattr(self, "_login_failed", False): return False  # não repete o login (baixava+parseava a página a cada notícia)
        try:
            login_url = "https://brasil61.com/login"
            r = self.session.get(login_url, timeout=10)
            soup = BeautifulSoup(r.text, 'html.parser')
            token = soup.find('input', {'name': 'authenticity_token'}).get('value', "")

            data = {
                "authenticity_token": token,
                "email": "metropolitanaeldorado@gmail.com",
                "commit": "Entrar"
            }
            resp = self.session.post(login_url, data=data, timeout=10)
            if resp.status_code == 200:
                self._logged_in = True
                return True
        except Exception as e:
            print(f"[Brasil61Scraper] Falha ao logar: {e}")
        self._login_failed = True
        return False

    def fetch(self) -> List[Dict[str, Any]]:
        # A busca inicial é via RSS, então o ScraperService deve coordenar isso.
        return []

    def fetch_deep_data(self, url: str) -> Dict[str, str]:
        """Raspagem PROFUNDA do Brasil 61 (Texto + Áudio)."""
        result = {"content": "", "audio_url": ""}
        try:
            self.authenticate()
            response = self.session.get(url, timeout=10)
            if response.status_code != 200: return result

            soup = BeautifulSoup(response.text, 'html.parser')

            # Extrai Áudio (vários padrões possíveis)
            audio_link = soup.find('a', href=re.compile(r'/download/final/')) or \
                         soup.find('a', href=re.compile(r'\.mp3')) or \
                         soup.find('a', string=re.compile(r'Baixar|Download|Ouvir'))
            
            if audio_link and audio_link.has_attr('href'):
                href = audio_link['href']
                if not href.startswith('http'):
                    result["audio_url"] = "https://brasil61.com" + (href if href.startswith('/') else '/' + href)
                else:
                    result["audio_url"] = href

            # Extrai Conteúdo
            body = soup.find('div', class_='materia-body') or \
                   soup.find('div', class_='conteudo-materias') or \
                   soup.find('div', id='conteudo-materia') or \
                   soup.find('div', class_='materia-content') or \
                   soup.find('article')

            if body:
                for tag in body(['script', 'style', 'iframe', 'ins', 'form', 'button', 'svg']):
                    tag.decompose()
                result["content"] = re.sub(r'\s+', ' ', body.get_text(separator=' ').strip())
        except Exception as e:
            print(f"[Brasil61Scraper] Erro no deep scraping ({url}): {e}")
        return result
