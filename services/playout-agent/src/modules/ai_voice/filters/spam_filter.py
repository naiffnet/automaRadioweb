"""
═══════════════════════════════════════════════════════════════════════════════
                    SPAM FILTER - Filtro de Spam e Pegadinhas
═══════════════════════════════════════════════════════════════════════════════

Detecta mensagens de spam, pegadinhas e conteúdo inadequado.
"""

import re
from typing import List, Tuple


class SpamFilter:
    """
    Filtro de spam, pegadinhas e conteúdo suspeito.
    
    Detecta:
    - Links suspeitos
    - Pegadinhas conhecidas
    - Spam promocional
    - Mensagens repetitivas
    - Conteúdo político/religioso controverso
    """

    # Padrões de links
    LINK_PATTERNS = [
        r'https?://[^\s]+',
        r'www\.[^\s]+',
        r'bit\.ly/[^\s]+',
        r'tinyurl\.com/[^\s]+',
    ]

    # Pegadinhas conhecidas
    PRANK_PATTERNS = [
        r'liga\s+pra\s+\d+',  # "liga pra 190"
        r'manda\s+pix',       # golpe de pix
        r'ganhei\s+\d+\s*(mil|reais)',  # "ganhei 10 mil"
        r'clique\s+aqui',
        r'ganhe\s+dinheiro',
        r'renda\s+extra',
        r'trabalhe\s+em\s+casa',
        r'vagas\s+abertas',
        r'oportunidade\s+única',
    ]

    # Spam promocional
    PROMO_PATTERNS = [
        r'promoção',
        r'desconto\s+de\s+\d+%',
        r'grátis',
        r'de\s+graça',
        r'últimas\s+unidades',
        r'compre\s+agora',
        r'não\s+perca',
        r'oferta\s+imperdível',
    ]

    # Conteúdo político/religioso controverso
    CONTROVERSIAL_PATTERNS = [
        r'vot[ae]\s+(no|na|em)',
        r'candidato',
        r'eleição',
        r'político',
        r'partido',
        # Evitar temas religiosos controversos
        r'(jesus|deus|allah)\s+(salva|condena)',
    ]

    # Mensagens muito curtas ou suspeitas
    MIN_LENGTH = 10
    MAX_CAPS_RATIO = 0.5  # Máximo 50% em maiúsculas

    def __init__(self):
        self._link_regex = [re.compile(p, re.IGNORECASE) for p in self.LINK_PATTERNS]
        self._prank_regex = [re.compile(p, re.IGNORECASE) for p in self.PRANK_PATTERNS]
        self._promo_regex = [re.compile(p, re.IGNORECASE) for p in self.PROMO_PATTERNS]
        self._controversial_regex = [re.compile(p, re.IGNORECASE) for p in self.CONTROVERSIAL_PATTERNS]

    def is_safe(self, text: str) -> bool:
        """Verifica se o texto é seguro"""
        result, _ = self.check(text)
        return result

    def check(self, text: str) -> Tuple[bool, List[str]]:
        """
        Verifica texto e retorna problemas encontrados.
        
        Returns:
            (is_safe, list_of_issues)
        """
        if not text:
            return False, ["Mensagem vazia"]

        issues = []

        # Verifica tamanho mínimo
        if len(text.strip()) < self.MIN_LENGTH:
            issues.append("Mensagem muito curta")

        # Verifica excesso de maiúsculas (GRITANDO)
        if len(text) > 10:
            caps_count = sum(1 for c in text if c.isupper())
            if caps_count / len(text) > self.MAX_CAPS_RATIO:
                issues.append("Excesso de maiúsculas")

        # Verifica links
        for pattern in self._link_regex:
            if pattern.search(text):
                issues.append("Contém link")
                break

        # Verifica pegadinhas
        for pattern in self._prank_regex:
            if pattern.search(text):
                issues.append("Possível pegadinha/golpe")
                break

        # Verifica spam promocional
        promo_count = 0
        for pattern in self._promo_regex:
            if pattern.search(text):
                promo_count += 1
        if promo_count >= 2:  # Duas ou mais palavras promocionais
            issues.append("Spam promocional")

        # Verifica conteúdo controverso
        for pattern in self._controversial_regex:
            if pattern.search(text):
                issues.append("Conteúdo político/religioso")
                break

        # Verifica caracteres repetidos (aaaaaaa)
        if re.search(r'(.)\1{5,}', text):
            issues.append("Caracteres repetidos")

        # Verifica emojis excessivos
        emoji_pattern = re.compile(r'[\U0001F600-\U0001F64F\U0001F300-\U0001F5FF\U0001F680-\U0001F6FF]')
        emoji_count = len(emoji_pattern.findall(text))
        if emoji_count > 5:
            issues.append("Excesso de emojis")

        return len(issues) == 0, issues

    def get_safety_score(self, text: str) -> float:
        """
        Retorna score de segurança (0.0 a 1.0).
        
        1.0 = Completamente seguro
        0.0 = Muito suspeito
        """
        if not text:
            return 0.0

        is_safe, issues = self.check(text)

        if is_safe:
            return 1.0

        # Cada issue reduz 0.2 do score
        score = max(0.0, 1.0 - (len(issues) * 0.2))
        return score

    def sanitize(self, text: str) -> str:
        """Remove elementos suspeitos do texto"""
        result = text

        # Remove links
        for pattern in self._link_regex:
            result = pattern.sub('[link removido]', result)

        # Remove caracteres repetidos excessivos
        result = re.sub(r'(.)\1{4,}', r'\1\1\1', result)

        return result.strip()
