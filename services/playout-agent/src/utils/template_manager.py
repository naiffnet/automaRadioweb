"""
═══════════════════════════════════════════════════════════════════════════════
                    Template Manager - Gerenciador de Templates
═══════════════════════════════════════════════════════════════════════════════

Carrega e gerencia templates de locução de arquivos JSON externos.
Permite customização sem modificar código.
"""

import json
import os
import random
from typing import Any, Dict, List, Optional


class TemplateManager:
    """
    Gerenciador de templates de locução.
    
    Carrega templates de arquivos JSON e fornece interface para formatação.
    
    Uso:
        manager = TemplateManager()
        templates = manager.load("announcer/styles")
        text = manager.format_random("natural", artist="Roberto Carlos", title="Detalhes")
    """

    _cache: Dict[str, Dict] = {}
    _base_path: str = ""

    def __init__(self, base_path: str = None):
        """
        Inicializa o gerenciador de templates.
        
        Args:
            base_path: Diretório base para templates. Se None, usa data/templates/
        """
        if base_path is None:
            # Calcula caminho relativo ao projeto
            # src/utils/template_manager.py -> src/utils -> src -> project_root
            current_dir = os.path.dirname(os.path.abspath(__file__))
            project_root = os.path.dirname(os.path.dirname(current_dir))
            base_path = os.path.join(project_root, "data", "templates")

        self._base_path = base_path
        print(f"[TemplateManager] Inicializado em: {base_path}")

    def load(self, template_path: str) -> Dict:
        """
        Carrega templates de um arquivo JSON.
        
        Args:
            template_path: Caminho relativo ao diretório base (sem extensão .json)
                          Ex: "announcer/styles" ou "news/scripts"
        
        Returns:
            Dicionário com templates carregados
        """
        # Verifica cache
        if template_path in self._cache:
            return self._cache[template_path]

        # Constrói caminho completo
        full_path = os.path.join(self._base_path, f"{template_path}.json")

        try:
            with open(full_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                self._cache[template_path] = data
                print(f"[TemplateManager] Carregado: {template_path}")
                return data
        except FileNotFoundError:
            print(f"[TemplateManager] Arquivo não encontrado: {full_path}")
            return {}
        except json.JSONDecodeError as e:
            print(f"[TemplateManager] Erro ao parsear JSON: {e}")
            return {}

    def get(self, template_path: str, key: str, default: Any = None) -> Any:
        """
        Obtém um valor específico de um template.
        
        Args:
            template_path: Caminho do template
            key: Chave dentro do template
            default: Valor padrão se não encontrado
        
        Returns:
            Valor do template ou default
        """
        templates = self.load(template_path)
        return templates.get(key, default)

    def get_list(self, template_path: str, key: str) -> List[str]:
        """
        Obtém uma lista de templates.
        
        Args:
            template_path: Caminho do template
            key: Chave da lista
        
        Returns:
            Lista de templates ou lista vazia
        """
        result = self.get(template_path, key, [])
        return result if isinstance(result, list) else []

    def get_random(self, template_path: str, key: str) -> str:
        """
        Obtém um template aleatório de uma lista.
        
        Args:
            template_path: Caminho do template
            key: Chave da lista
        
        Returns:
            Template aleatório ou string vazia
        """
        templates = self.get_list(template_path, key)
        if not templates:
            return ""
        return random.choice(templates)

    def format_random(self, template_path: str, key: str, **kwargs) -> str:
        """
        Obtém template aleatório e formata com os argumentos.
        
        Args:
            template_path: Caminho do template
            key: Chave da lista
            **kwargs: Argumentos para formatação
        
        Returns:
            Texto formatado
        """
        template = self.get_random(template_path, key)
        if not template:
            return ""

        try:
            return template.format(**kwargs)
        except KeyError as e:
            print(f"[TemplateManager] Chave faltando na formatação: {e}")
            return template

    def format_all(self, template_path: str, key: str, **kwargs) -> List[str]:
        """
        Formata todos os templates de uma lista.
        
        Args:
            template_path: Caminho do template
            key: Chave da lista
            **kwargs: Argumentos para formatação
        
        Returns:
            Lista de textos formatados
        """
        templates = self.get_list(template_path, key)
        result = []
        for template in templates:
            try:
                result.append(template.format(**kwargs))
            except KeyError:
                result.append(template)
        return result

    def clear_cache(self) -> None:
        """Limpa o cache de templates."""
        self._cache.clear()
        print("[TemplateManager] Cache limpo")

    def reload(self, template_path: str) -> Dict:
        """
        Recarrega um template do disco.
        
        Args:
            template_path: Caminho do template
        
        Returns:
            Templates recarregados
        """
        if template_path in self._cache:
            del self._cache[template_path]
        return self.load(template_path)


# Instância global para uso em todo o projeto
_default_manager: Optional[TemplateManager] = None


def get_template_manager() -> TemplateManager:
    """Retorna a instância global do TemplateManager."""
    global _default_manager
    if _default_manager is None:
        _default_manager = TemplateManager()
    return _default_manager
