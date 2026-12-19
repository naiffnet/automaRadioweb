from abc import ABC, abstractmethod
from typing import Any, Dict, List


class BaseScraper(ABC):
    """Base para todos os capturadores de notícias."""

    def __init__(self, session=None):
        import requests
        self.session = session or requests.Session()
        if not self.session.headers.get('User-Agent'):
            self.session.headers.update({
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            })

    @abstractmethod
    def fetch(self) -> List[Dict[str, Any]]:
        """Busca notícias da fonte."""
        pass

    def _clean_html(self, text: str) -> str:
        """Limpa tags HTML simples."""
        if not text: return ""
        import html
        import re
        text = re.sub(r'<[^>]+>', '', text)
        return html.unescape(text).strip()
