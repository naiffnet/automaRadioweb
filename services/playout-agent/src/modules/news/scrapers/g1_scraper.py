import re

from bs4 import BeautifulSoup

from .rss_scraper import RSSScraper


class G1Scraper(RSSScraper):
    """Scraper focado no G1 com Deep Scraping."""

    def fetch_deep_content(self, url: str) -> str:
        """Raspagem profunda do conteúdo da matéria G1."""
        try:
            response = self.session.get(url, timeout=10)
            if response.status_code != 200: return ""

            soup = BeautifulSoup(response.text, 'html.parser')
            content_blocks = soup.find_all('div', class_=re.compile(r'content-text__container'))
            if not content_blocks:
                content_blocks = soup.find_all('p', class_='content-text__container')

            if content_blocks:
                return " ".join([b.get_text().strip() for b in content_blocks if b.get_text().strip()])

            article = soup.find('article')
            if article:
                for tag in article(['script', 'style', 'iframe', 'ins', 'form', 'button', 'svg', 'aside']):
                    tag.decompose()
                return article.get_text(separator=' ').strip()
        except Exception as e:
            print(f"[G1Scraper] Erro no deep scraping ({url}): {e}")
        return ""
