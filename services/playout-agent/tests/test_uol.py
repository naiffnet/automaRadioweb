import html
import re

import feedparser

url = "https://rss.uol.com.br/feed/noticias.xml"
feed = feedparser.parse(url)

print(f"Buscando notícias de: {url}\n")

for entry in feed.entries[:5]:
    title = entry.get("title", "").strip()
    # A lógica corrigida no service:
    summary = (entry.get("summary") or entry.get("description") or "").strip()

    print(f"TÍTULO: {title}")

    # Check if raw summary was empty
    raw_s = entry.get("summary")
    raw_d = entry.get("description")
    print(f"DEBUG - Raw Summary exists: {raw_s is not None and len(raw_s) > 0}")
    print(f"DEBUG - Raw Description exists: {raw_d is not None and len(raw_d) > 0}")

    # Clean HTML
    clean = re.sub(r'<[^>]+>', '', summary)
    clean = html.unescape(clean).strip()

    print(f"CONTEÚDO FINAL: {clean[:200]}...")
    print("-" * 50)
