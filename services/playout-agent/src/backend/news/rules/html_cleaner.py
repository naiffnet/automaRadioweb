"""
═══════════════════════════════════════════════════════════════════════════════
                    HTML Cleaner - Limpeza de Conteúdo
═══════════════════════════════════════════════════════════════════════════════

Funções para limpeza de HTML e remoção de boilerplate.
Extraído de news_cache_service.py para reutilização.
"""

import html
import re

# Padrões de Clickbait (títulos para ignorar)
CLICKBAIT_PATTERNS = [
    r"você não vai acreditar",
    r"veja o que aconteceu",
    r"choca a web",
    r"choca os internautas",
    r"deixa fãs preocupados",
    r"o motivo é inacreditável",
    r"saiba por que",
    r"entenda o caso",
    r"descubra o segredo",
    r"clique para ver",
    r"assista ao vídeo",
    r"surpreende a todos",
    r"revela o que pensa",
    r"manda indireta",
    r"detona o ex",
    r"mostra demais",
    r"após polêmica"
]

# Padrões de Conteúdo para Limpeza (Boilerplate/Lixo)
BOILERPLATE_PATTERNS = [
    r"tem alguma sugestão de reportagem\? mande para o g1.*",
    r"mande para o g1.*",
    r"siga o g1 nas redes sociais.*",
    r"veja mais notícias da região.*",
    r"ouça o podcast g1.*",
    r"inscreva-se no canal.*",
    r"leia mais no uol.*",
    r"as informações são do.*",
    r"reportagem de .* para o .*",
    r"compartilhe no whatsapp",
    r"compartilhe no telegram",
    r"siga-nos no.*",
    r"clique aqui para.*",
    r"visite o site.*",
    r"acompanhe ao vivo.*",
    r"confira a lista.*",
    r"leia também:.*",
    r"bate-papo no núcleohub.*",
    r"assine a nossa newsletter.*",
    r"apoie o jornalismo.*",
    r"este conteúdo foi útil\?.*"
]

# Keywords para detectar breaking news
BREAKING_KEYWORDS = [
    "urgente", "última hora", "breaking", "agora pouco",
    "acaba de", "ao vivo", "exclusivo", "confirmado",
    "atentado", "terremoto", "tragédia", "emergência"
]


def clean_html(text: str) -> str:
    """
    Remove tags HTML e decodifica entidades.
    
    Args:
        text: Texto bruto possivelmente contendo HTML
        
    Returns:
        Texto limpo sem tags
    """
    if not text:
        return ""

    # Remove tags HTML
    clean = re.sub(r'<[^>]+>', '', text)

    # Decodifica entidades HTML
    clean = html.unescape(clean)

    # Remove espaços extras
    clean = ' '.join(clean.split())

    return clean.strip()


def clean_content(text: str) -> str:
    """
    Remove boilerplate e lixo de texto usando regex.
    
    Args:
        text: Texto a limpar
        
    Returns:
        Texto sem boilerplate
    """
    if not text:
        return ""

    cleaned = text

    # Remove padrões de boilerplate (case insensitive)
    for pattern in BOILERPLATE_PATTERNS:
        cleaned = re.sub(pattern, "", cleaned, flags=re.IGNORECASE)

    # Limpeza específica do OGol (tags como {TEAM_LINK|...})
    cleaned = re.sub(r'\{[A-Z_]+\|[0-9]+\|([^}]+)\}', r'\1', cleaned)

    # Limpezas extras (espaços duplos, pontuação solta no final)
    cleaned = re.sub(r'\s+', ' ', cleaned).strip()
    cleaned = re.sub(r'[\s\-\|:]+$', '', cleaned).strip()

    return cleaned


def is_clickbait(title: str) -> bool:
    """
    Verifica se o título é clickbait.
    
    Args:
        title: Título a verificar
        
    Returns:
        True se for clickbait
    """
    title_lower = title.lower()
    for pattern in CLICKBAIT_PATTERNS:
        if re.search(pattern, title_lower):
            return True
    return False


def is_breaking_news(title: str) -> bool:
    """
    Detecta se é notícia urgente.
    
    Args:
        title: Título a verificar
        
    Returns:
        True se for breaking news
    """
    title_lower = title.lower()
    return any(kw in title_lower for kw in BREAKING_KEYWORDS)


def reconstruct_radio_text(text: str, max_length: int = 1200) -> str:
    """
    Reconstrói o texto para ter Começo, Meio e Fim.
    Ideal para textos longos servirem à rádio.
    
    Args:
        text: Texto longo para reconstruir
        max_length: Tamanho máximo aproximado
        
    Returns:
        Texto reconstruído com início, meio e fim
    """
    if not text or len(text) < 300:
        return text

    # Divide por parágrafos/blocos
    paragraphs = [p.strip() for p in re.split(r'\n+|\r+', text) if len(p.strip()) > 40]

    # Se não houver múltiplos parágrafos, tenta dividir por sentenças
    if len(paragraphs) < 3:
        sentences = [s.strip() + "." for s in re.split(r'\.\s+', text) if len(s.strip()) > 30]
        if len(sentences) < 3:
            return text[:800]  # Fallback simples

        # Reconstrói a partir das sentenças
        beginning = sentences[0]
        middle = sentences[len(sentences)//2]
        conclusion = sentences[-1]
    else:
        # Reconstrói a partir dos parágrafos
        beginning = paragraphs[0]
        middle = paragraphs[len(paragraphs)//2]
        conclusion = paragraphs[-1]

    # Limita tamanhos
    def limit(t, max_l):
        return t[:max_l] + "..." if len(t) > max_l else t

    # Início (~350), Meio (~500), Fim (~350) = ~1200 chars
    final = f"{limit(beginning, 350)} {limit(middle, 500)} {limit(conclusion, 350)}"
    return final.strip()
