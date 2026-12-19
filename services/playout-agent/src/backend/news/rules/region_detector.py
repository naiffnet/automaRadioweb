"""
═══════════════════════════════════════════════════════════════════════════════
                    Region Detector - Detecção de Região
═══════════════════════════════════════════════════════════════════════════════

Detecta automaticamente a região geográfica de uma notícia.
"""

import re
from typing import Dict, List

# Keywords para detectar regiões do Brasil
REGION_KEYWORDS: Dict[str, List[str]] = {
    "norte": [
        "acre", "amapá", "amazonas", "pará", "rondonia", "roraima", "tocantins",
        "manaus", "belém", "palmas", "porto velho", "macapá", "boa vista",
        "norte do brasil", "região norte",
        "ac", "am", "ap", "pa", "ro", "rr", "to"
    ],
    "nordeste": [
        "alagoas", "bahia", "ceará", "maranhão", "paraíba", "pernambuco",
        "piauí", "rio grande do norte", "sergipe",
        "salvador", "recife", "fortaleza", "maceió", "aracaju", "natal",
        "joão pessoa", "teresina", "são luís",
        "nordeste brasileiro", "região nordeste",
        "ba", "ce", "ma", "pb", "pe", "pi", "rn"
    ],
    "centro-oeste": [
        "distrito federal", "goiás", "mato grosso", "mato grosso do sul",
        "brasília", "goiânia", "cuiabá", "campo grande",
        "centro-oeste", "região centro-oeste", "centro oeste",
        "df", "go", "mt", "ms"
    ],
    "sudeste": [
        "espírito santo", "minas gerais", "rio de janeiro", "são paulo",
        "bh", "belo horizonte", "vitoria",
        "rj", "sp", "mg", "es",
        "sudeste brasileiro", "região sudeste", "sudeste do país"
    ],
    "sul": [
        "paraná", "rio grande do sul", "santa catarina",
        "curitiba", "porto alegre", "florianópolis",
        "rs", "sc", "pr",
        "região sul", "sul do brasil", "serra gaúcha",
        "litoral gaúcho", "vales", "fronteira oeste"
    ]
}


def detect_region(title: str, summary: str, description: str = "") -> str:
    """
    Detecta região geográfica baseada em keywords.
    
    Args:
        title: Título da notícia
        summary: Resumo
        description: Descrição adicional
        
    Returns:
        Nome da região ou "nacional" se não detectada
    """
    # Combina todo o texto disponível
    combined_text = f" {title} {summary} {description} ".lower()

    # Rankings de match por região
    scores: Dict[str, int] = {}

    for region, keywords in REGION_KEYWORDS.items():
        count = 0
        for kw in keywords:
            # Normaliza keyword para regex (hífen pode ser espaço ou hífen)
            pattern_str = re.escape(kw).replace(r"\-", r"[- ]")
            pattern = re.compile(rf'\b{pattern_str}\b', re.IGNORECASE)

            matches = len(pattern.findall(combined_text))
            if matches > 0:
                # Peso 2 para siglas (2-3 chars) ou termos explícitos como 'centro-oeste'
                weight = 2 if len(kw) <= 3 or "-" in kw else 1
                count += matches * weight

        if count > 0:
            scores[region] = count

    if not scores:
        return "nacional"

    return max(scores, key=scores.get)


def get_available_regions() -> List[str]:
    """Retorna lista de regiões disponíveis"""
    return list(REGION_KEYWORDS.keys()) + ["nacional"]
