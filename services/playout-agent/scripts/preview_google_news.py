import html
import os
import re
import sys

import feedparser
import requests
from bs4 import BeautifulSoup

# Adiciona o diretório raiz ao path para importar módulos se necessário
sys.path.append(os.getcwd())

def clean_html(t):
    if not t: return ""
    t = re.sub(r'<[^>]+>', '', t)
    return html.unescape(t).strip()

def clean_content(text):
    if not text:
        return ""
    # Remove padrões comuns de boilerplate
    boilerplate = [
        r"tem alguma sugestão de reportagem\?.*",
        r"mande para o g1.*",
        r"siga o .* nas redes sociais.*",
        r"leia mais no .*",
        r"clique aqui para.*"
    ]
    cleaned = text
    for pattern in boilerplate:
        cleaned = re.sub(pattern, "", cleaned, flags=re.IGNORECASE)

    cleaned = re.sub(r'\s+', ' ', cleaned).strip()
    return cleaned

def reconstruct_radio_text(text):
    if not text or len(text) < 300:
        return text

    # Divide por parágrafos/blocos
    paragraphs = [p.strip() for p in re.split(r'\n+|\r+', text) if len(p.strip()) > 40]

    if len(paragraphs) < 3:
        sentences = [s.strip() + "." for s in re.split(r'\.\s+', text) if len(s.strip()) > 30]
        if len(sentences) < 3:
            return text[:800]

        beginning = sentences[0]
        middle = sentences[len(sentences)//2]
        conclusion = sentences[-1]
    else:
        beginning = paragraphs[0]
        middle = paragraphs[len(paragraphs)//2]
        conclusion = paragraphs[-1]

    def limit(t, max_l):
        return t[:max_l] + "..." if len(t) > max_l else t

    final = f"{limit(beginning, 350)} {limit(middle, 500)} {limit(conclusion, 350)}"
    return final.strip()

def fetch_content(url):
    try:
        session = requests.Session()
        session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        })
        # Google News RSS links are redirects
        response = session.get(url, timeout=15, allow_redirects=True)
        if response.status_code != 200:
            return f"Erro HTTP {response.status_code}"

        soup = BeautifulSoup(response.text, 'html.parser')

        # Remove elements known to contain boilerplate
        for tag in soup(['script', 'style', 'iframe', 'ins', 'form', 'button', 'svg', 'aside', 'nav', 'header', 'footer']):
            tag.decompose()

        # Look for the main content area
        article = soup.find('article') or \
                  soup.find('div', class_=re.compile(r'article|post|content|body|materia|story', re.I)) or \
                  soup.find('main')

        if article:
            # Often news sites use <div> for paragraphs or <span> inside <div>
            paragraphs = article.find_all(['p', 'div', 'section'])
            content_list = []
            seen = set()
            for p in paragraphs:
                txt = p.get_text().strip()
                # Filter short snippets and duplicate text (often caused by nested divs)
                if len(txt) > 40 and txt not in seen:
                    # Ignore common navigation or UI text
                    if not any(noise in txt.lower() for noise in ['clique aqui', 'compartilhe', 'inscreva-se', 'leia também', 'publicidade']):
                        content_list.append(txt)
                        seen.add(txt)

            text = " ".join(content_list)
            if len(text) > 150:
                return text

        # Fallback to general paragraph search
        all_paragraphs = soup.find_all(['p', 'div'])
        text = " ".join([p.get_text().strip() for p in all_paragraphs if len(p.get_text().strip()) > 60])
        return text

    except Exception as e:
        return f"Erro ao raspar: {e}"

def preview_google_news():
    rss_url = "https://news.google.com/rss?hl=pt-BR&gl=BR&ceid=BR:pt-419"
    report_path = "x:/Programas/PLAYOUT IA/scripts/google_news_preview_results.md"

    print(f"Buscando RSS: {rss_url}\n")

    feed = feedparser.parse(rss_url)
    entries = feed.entries[:8]  # Aumenta para 8 notícias

    if not entries:
        print("Nenhuma notícia encontrada no RSS.")
        return

    with open(report_path, "w", encoding="utf-8") as f:
        f.write("# Preview de Notícias - Google News\n\n")
        f.write(f"**URL do RSS:** {rss_url}\n")
        f.write(f"**Total de notícias encontradas:** {len(feed.entries)}\n\n")

        print(f"Encontradas {len(feed.entries)} notícias. Processando 8...\n")

        for i, entry in enumerate(entries, 1):
            title = clean_html(entry.get("title", "Sem título"))
            link = entry.get("link", "")
            pub_date = entry.get("published", "Data desconhecida")

            print(f"[{i}] Processando: {title[:50]}...")

            raw_content = fetch_content(link)
            cleaned_content = clean_content(raw_content)
            radio_ready_text = reconstruct_radio_text(cleaned_content)

            f.write(f"## {i}. {title}\n")
            f.write(f"- **Data:** {pub_date}\n")
            f.write(f"- **URL original:** {link}\n\n")
            f.write("### Conteúdo Processado (Preview de Locução):\n")
            f.write(f"> {radio_ready_text}\n\n")
            f.write("---\n\n")

    print(f"\nRelatório gerado em: {report_path}")

if __name__ == "__main__":
    preview_google_news()
