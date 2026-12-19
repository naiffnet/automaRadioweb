"""
═══════════════════════════════════════════════════════════════════════════════
                    NewsSource - Classe Base Abstrata
═══════════════════════════════════════════════════════════════════════════════

Define o contrato que todas as fontes de notícias devem seguir.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Optional


@dataclass
class NewsItem:
    """Representa uma notícia padronizada"""
    title: str
    summary: str
    url: str
    source_name: str
    category: str = "geral"
    region: str = ""
    published: Optional[datetime] = None
    audio_url: Optional[str] = None
    relevance_score: int = 50
    is_breaking: bool = False
    raw_content: str = ""

    def to_dict(self) -> Dict:
        """Converte para dicionário (compatibilidade com código legado)"""
        return {
            "title": self.title,
            "summary": self.summary,
            "url": self.url,
            "source": self.source_name,
            "category": self.category,
            "region": self.region,
            "published": self.published.isoformat() if self.published else None,
            "audio_url": self.audio_url,
            "relevance": self.relevance_score,
            "is_breaking": self.is_breaking,
        }


class NewsSource(ABC):
    """
    Classe base abstrata para fontes de notícias.
    
    Cada fonte (G1, UOL, Folha, etc.) deve herdar desta classe
    e implementar os métodos abstratos.
    
    Exemplo de uso:
        class G1Source(NewsSource):
            name = "G1"
            base_url = "https://g1.globo.com/rss/g1/"
            ...
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Nome da fonte (ex: 'G1', 'UOL')"""
        pass

    @property
    @abstractmethod
    def base_url(self) -> str:
        """URL base do feed RSS"""
        pass

    @property
    @abstractmethod
    def categories(self) -> Dict[str, str]:
        """
        Mapeamento de categorias para paths/URLs.
        Ex: {"geral": "", "brasil": "brasil/", "mundo": "mundo/"}
        """
        pass

    @property
    def trust_score(self) -> int:
        """Score de confiabilidade (0-100). Default: 70"""
        return 70

    @property
    def timeout(self) -> int:
        """Timeout em segundos para requisições. Default: 10"""
        return 10

    @abstractmethod
    async def fetch(self, category: str = "geral") -> List[NewsItem]:
        """
        Busca notícias da fonte.
        
        Args:
            category: Categoria para buscar (deve existir em self.categories)
            
        Returns:
            Lista de NewsItem
        """
        pass

    def supports_deep_scrape(self) -> bool:
        """Indica se a fonte suporta scraping profundo de conteúdo"""
        return False

    async def deep_scrape(self, url: str) -> str:
        """
        Faz scraping profundo do conteúdo de uma URL.
        Só é chamado se supports_deep_scrape() retornar True.
        
        Args:
            url: URL da notícia para fazer scraping
            
        Returns:
            Conteúdo completo da notícia
        """
        return ""

    def get_category_url(self, category: str) -> str:
        """Monta a URL completa para uma categoria"""
        cat_path = self.categories.get(category, "")
        if cat_path.startswith("http"):
            return cat_path
        return self.base_url + cat_path

    def __repr__(self) -> str:
        return f"<NewsSource: {self.name}>"
