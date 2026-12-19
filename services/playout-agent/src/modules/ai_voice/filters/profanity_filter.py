"""
═══════════════════════════════════════════════════════════════════════════════
                    PROFANITY FILTER - Filtro de Palavrões
═══════════════════════════════════════════════════════════════════════════════

Filtro de conteúdo impróprio para evitar palavrões e ofensas no ar.
"""

import re
from typing import List, Set, Tuple


class ProfanityFilter:
    """
    Filtro de palavrões e conteúdo impróprio.
    
    Usa uma lista de palavras bloqueadas com detecção de variações.
    """

    # Lista de palavras bloqueadas (censuradas aqui, mas funcionais)
    # NOTA: Em produção, carregar de arquivo externo
    BLOCKED_WORDS: Set[str] = {
        # Palavrões comuns
        "porra", "merda", "caralho", "cacete", "foda", "fodase",
        "puta", "putaria", "viado", "veado", "bicha", "viadinho",
        "cuzao", "cuzão", "cu", "bosta", "arrombado", "desgraça",
        "filhodaputa", "filho da puta", "fdp", "pqp", "vsf", "tnc",
        "buceta", "xoxota", "piroca", "rola", "pau", "cabaço",

        # Ofensas
        "idiota", "imbecil", "babaca", "otario", "otário", "trouxa",
        "burro", "retardado", "mongoloide", "débil", "debil",

        # Discriminação
        "negro" + "de merda",  # Contexto racista
        "preto" + "safado",
        "macaco",  # Contexto racista
        "viado",

        # Variações comuns
        "p0rra", "m3rda", "c4ralho", "put4", "fod4",
    }

    # Padrões regex para detecção de variações
    PATTERNS = [
        r"f+[o0]+d+[a@]+",  # foda, f0da, fooda
        r"p+[u]+t+[a@]+",   # puta, puuta, put@
        r"m+[e3]+r+d+[a@]+", # merda, m3rda
        r"c+[a@]+r+[a@]+l+h+[o0]+",  # caralho
    ]

    def __init__(self):
        self._compiled_patterns = [re.compile(p, re.IGNORECASE) for p in self.PATTERNS]

    def is_safe(self, text: str) -> bool:
        """Verifica se o texto é seguro para locução"""
        result, _ = self.check(text)
        return result

    def check(self, text: str) -> Tuple[bool, List[str]]:
        """
        Verifica texto e retorna palavras problemáticas.
        
        Returns:
            (is_safe, list_of_blocked_words)
        """
        if not text:
            return True, []

        text_lower = text.lower()
        text_normalized = self._normalize(text_lower)
        found_words = []

        # Verifica palavras bloqueadas
        for word in self.BLOCKED_WORDS:
            if word in text_normalized:
                found_words.append(word)

        # Verifica padrões regex
        for pattern in self._compiled_patterns:
            match = pattern.search(text_normalized)
            if match:
                found_words.append(match.group())

        return len(found_words) == 0, list(set(found_words))

    def _normalize(self, text: str) -> str:
        """Normaliza texto para detecção (remove acentos, etc)"""
        replacements = {
            'á': 'a', 'à': 'a', 'ã': 'a', 'â': 'a',
            'é': 'e', 'è': 'e', 'ê': 'e',
            'í': 'i', 'ì': 'i', 'î': 'i',
            'ó': 'o', 'ò': 'o', 'õ': 'o', 'ô': 'o',
            'ú': 'u', 'ù': 'u', 'û': 'u',
            'ç': 'c',
            '@': 'a', '4': 'a',
            '3': 'e',
            '1': 'i', '!': 'i',
            '0': 'o',
            '$': 's', '5': 's',
        }

        for old, new in replacements.items():
            text = text.replace(old, new)

        # Remove espaços e caracteres especiais para pegar "f o d a"
        text_no_spaces = re.sub(r'[^a-z0-9]', '', text)

        return text_no_spaces

    def censor(self, text: str, replacement: str = "***") -> str:
        """Censura palavras impróprias no texto"""
        _, blocked = self.check(text)

        result = text
        for word in blocked:
            # Substitui mantendo case
            pattern = re.compile(re.escape(word), re.IGNORECASE)
            result = pattern.sub(replacement, result)

        return result

    def add_word(self, word: str) -> None:
        """Adiciona palavra à lista de bloqueio"""
        self.BLOCKED_WORDS.add(word.lower())

    def remove_word(self, word: str) -> None:
        """Remove palavra da lista de bloqueio"""
        self.BLOCKED_WORDS.discard(word.lower())
