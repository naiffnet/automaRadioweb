import re
from typing import Any, Dict, List, Optional

from bs4 import BeautifulSoup

from .base import BaseScraper


class GovScraper(BaseScraper):
    """
    Scraper especializado para fontes EBC (Agência Brasil e Rádio Gov).
    Focado em extrair links de áudio (.mp3) via Deep Scraping.
    """

    def fetch(self) -> List[Dict[str, Any]]:
        # A busca inicial é via RSS no ScraperService
        return []

    def fetch_deep_audio(self, url: str) -> Optional[str]:
        """
        Abre a página da notícia e tenta encontrar o link real de download do áudio.
        Retorna a URL do .mp3 ou None.
        """
        try:
            response = self.session.get(url, timeout=12)
            if response.status_code != 200:
                return None

            soup = BeautifulSoup(response.text, 'html.parser')
            
            # 1. Procura por links diretos para .mp3 (comum no Rádio Gov)
            for a in soup.find_all('a', href=True):
                href = a['href']
                # Filtra domínios conhecidos da EBC para evitar links externos
                if ".mp3" in href.lower() and "ebc.com.br" in href.lower():
                    return href
            
            # 2. Procura por contêineres de áudio específicos da EBC
            audio_btn = soup.find('div', class_='btn-audio') or \
                        soup.find('div', class_='audio-player') or \
                        soup.find('a', class_='download-audio')
            
            if audio_btn:
                link = audio_btn.find('a', href=True) if hasattr(audio_btn, 'find') else audio_btn
                if link and ".mp3" in link.get('href', '').lower():
                    return link['href']

            # 3. Busca em scripts (fallback para players JS)
            for script in soup.find_all('script'):
                if script.string and ".mp3" in script.string:
                    # Regex para encontrar URLs de áudio
                    matches = re.findall(r'https?://[^\s<>"]+\.mp3', script.string)
                    if matches:
                        return matches[0]

        except Exception as e:
            print(f"[GovScraper] Erro ao buscar áudio em {url}: {e}")
        
        return None
