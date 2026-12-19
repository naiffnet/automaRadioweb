"""
═══════════════════════════════════════════════════════════════════════════════
                    NewsSourceRegistry - Registro de Fontes
═══════════════════════════════════════════════════════════════════════════════

Auto-descoberta e registro de fontes de notícias.
Permite adicionar/remover fontes sem modificar código existente.
"""

from typing import Dict, List, Optional

from .base.source import NewsSource


class NewsSourceRegistry:
    """
    Registro central de fontes de notícias.
    
    Uso:
        # Registrar uma fonte
        NewsSourceRegistry.register(G1Source())
        
        # Buscar fonte por nome
        g1 = NewsSourceRegistry.get("g1")
        
        # Listar todas as fontes
        sources = NewsSourceRegistry.all()
    """

    _sources: Dict[str, NewsSource] = {}
    _initialized: bool = False

    @classmethod
    def register(cls, source: NewsSource) -> None:
        """
        Registra uma fonte de notícias.
        
        Args:
            source: Instância de NewsSource
        """
        key = source.name.lower()
        cls._sources[key] = source
        print(f"[NewsRegistry] Fonte registrada: {source.name}")

    @classmethod
    def unregister(cls, name: str) -> bool:
        """
        Remove uma fonte do registro.
        
        Args:
            name: Nome da fonte
            
        Returns:
            True se removida, False se não existia
        """
        key = name.lower()
        if key in cls._sources:
            del cls._sources[key]
            return True
        return False

    @classmethod
    def get(cls, name: str) -> Optional[NewsSource]:
        """
        Busca uma fonte pelo nome.
        
        Args:
            name: Nome da fonte (case-insensitive)
            
        Returns:
            NewsSource ou None se não encontrada
        """
        cls._ensure_initialized()
        return cls._sources.get(name.lower())

    @classmethod
    def all(cls) -> List[NewsSource]:
        """Retorna lista de todas as fontes registradas"""
        cls._ensure_initialized()
        return list(cls._sources.values())

    @classmethod
    def names(cls) -> List[str]:
        """Retorna lista de nomes das fontes registradas"""
        cls._ensure_initialized()
        return [s.name for s in cls._sources.values()]

    @classmethod
    def count(cls) -> int:
        """Retorna número de fontes registradas"""
        return len(cls._sources)

    @classmethod
    def clear(cls) -> None:
        """Remove todas as fontes (útil para testes)"""
        cls._sources.clear()
        cls._initialized = False

    @classmethod
    def _ensure_initialized(cls) -> None:
        """Garante que as fontes padrão estão registradas"""
        if cls._initialized:
            return

        # Importa e registra fontes padrão
        try:
            from .sources import register_all_sources
            register_all_sources()
        except ImportError as e:
            print(f"[NewsRegistry] Aviso: Não foi possível carregar fontes: {e}")

        cls._initialized = True

    @classmethod
    def get_categories(cls, source_name: str) -> List[str]:
        """Retorna categorias disponíveis para uma fonte"""
        source = cls.get(source_name)
        if source:
            return list(source.categories.keys())
        return []
