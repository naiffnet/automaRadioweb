"""
═══════════════════════════════════════════════════════════════════════════════
                    Category Detector - Detecção de Categoria
═══════════════════════════════════════════════════════════════════════════════

Detecta automaticamente a categoria de uma notícia baseado em keywords.
"""

import re
from typing import Dict, List

# Keywords para categorização automática
CATEGORY_KEYWORDS: Dict[str, List[str]] = {
    "politica": [
        "presidente", "congresso", "senado", "câmara", "stf", "ministro",
        "governo", "eleição", "lula", "bolsonaro", "prefeito", "vereador", "voto"
    ],
    "economia": [
        "dólar", "bolsa", "ibovespa", "inflação", "selic", "pib", "mercado",
        "investimento", "banco", "imposto", "taxa", "comércio"
    ],
    "esportes": [
        "futebol", "gol", "campeonato", "seleção", "time", "técnico", "jogador",
        "partida", "copa", "libertadores", "brasileirão", "vôlei", "basquete",
        "tênis", "boxe", "atletismo", "olimpíadas", "arena", "estádio"
    ],
    "tecnologia": [
        "ia", "inteligência artificial", "google", "apple", "microsoft",
        "startup", "app", "celular", "iphone", "software", "internet", "redes sociais"
    ],
    "entretenimento": [
        "famoso", "celebridade", "novela", "filme", "série", "música", "show",
        "bbb", "carnaval", "sambódromo", "bloco", "sapucaí", "anhembi",
        "desfile", "ator", "atriz", "reality"
    ],
    "agronegocio": [
        "soja", "milho", "boi", "agro", "safra", "colheita", "commodities",
        "exportação", "fazenda", "cepea", "agricultura", "pecuária"
    ],
    "ciencia": [
        "pesquisa", "estudo", "cientista", "descoberta", "universidade",
        "fapesp", "cnpq", "laboratório", "nasa", "espaço", "saúde"
    ],
    "educacao": [
        "enem", "vestibular", "escola", "universidade", "estudante",
        "professor", "mec", "educação", "ensino", "prouni", "fies"
    ],
    "internacional": [
        "eua", "trump", "biden", "china", "europa", "onu",
        "guerra", "mundo", "itamaraty", "israel", "rússia", "ucrânia"
    ],
    "previsao_do_tempo": [
        "previsão do tempo", "boletim do tempo", "previsão climática", "alerta meteorológico",
        "clima e tempo", "previsão diária", "meteorologia informa", "previsão para hoje",
        "previsão para amanhã", "nublado com chuva", "pancadas de chuva", "onda de calor",
        "frente fria", "geada prevista", "ciclone extratropical", "alerta de temporal"
    ],
    "loterias": [
        "lotofácil", "megasena", "mega-sena", "quina", "lotomania", "dupla sena", 
        "timemania", "dia de sorte", "loteria federal", "super sete", "milionária",
        "concurso", "resultado da loteria", "prêmio acumulado"
    ]
}


def detect_category(title: str, summary: str, default_category: str = "geral") -> str:
    """
    Detecta categoria baseado em keywords com limites de palavras.
    
    Args:
        title: Título da notícia
        summary: Resumo/descrição
        default_category: Categoria padrão se nenhuma for detectada
        
    Returns:
        Nome da categoria detectada
    """
    text = (title + " " + summary).lower()

    # Rankings de match
    scores: Dict[str, int] = {}

    for cat, keywords in CATEGORY_KEYWORDS.items():
        count = 0
        for kw in keywords:
            # Usa \b (word boundary) para evitar falsos positivos
            pattern = rf'\b{re.escape(kw)}\b'
            matches = len(re.findall(pattern, text))
            if matches > 0:
                # Peso extra para previsao_do_tempo se houver match em termos compostos ou importantes
                weight = 2 if cat == "previsao_do_tempo" and len(kw.split()) > 1 else 1
                count += (matches * weight)

        if count > 0:
            scores[cat] = count

    if not scores:
        return default_category

    # Se houver empate, prioriza categorias funcionais da rádio (loterias e tempo no topo)
    priority_order = ["loterias", "previsao_do_tempo", "gov", "politica", "economia", "agronegocio"]
    
    # Ordena pelo score decrescente e pela ordem de prioridade no desempate
    sorted_cats = sorted(
        scores.keys(), 
        key=lambda c: (scores[c], 100 - (priority_order.index(c) if c in priority_order else 99)), 
        reverse=True
    )
    
    return sorted_cats[0]


def get_available_categories() -> List[str]:
    """Retorna lista de categorias disponíveis"""
    return list(CATEGORY_KEYWORDS.keys())
