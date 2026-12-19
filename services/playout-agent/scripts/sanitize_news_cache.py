import json
import os
import sys

# Adiciona o caminho do projeto para importar o serviço
sys.path.append(r"x:\Programas\PLAYOUT IA")
sys.path.append(r"x:\Programas\PLAYOUT IA\src")

from ai.services.news_cache_service import NewsCacheService

cache_path = r"x:\Programas\PLAYOUT IA\data\cache\news_cache.json"

if not os.path.exists(cache_path):
    print(f"Cache não encontrado em: {cache_path}")
    sys.exit(1)

service = NewsCacheService()

with open(cache_path, 'r', encoding='utf-8') as f:
    cache = json.load(f)

count = 0
categories = cache.get("categories", {})
for cat_id, news_list in categories.items():
    for news in news_list:
        # Remove emojis primeiro em todos os campos
        for field in ["title", "summary", "description"]:
            if field in news:
                old_val = news[field]
                new_val = service._remove_emojis(old_val)
                if old_val != new_val:
                    news[field] = new_val
                    count += 1

        # Normaliza título
        if "title" in news:
            old_title = news["title"]
            new_title = service._normalize_for_tts(old_title)
            if old_title != new_title:
                news["title"] = new_title
                count += 1

        # Normaliza sumário
        if "summary" in news:
            old_summary = news["summary"]
            new_summary = service._normalize_for_tts(old_summary)
            if old_summary != new_summary:
                news["summary"] = new_summary
                count += 1

        # Normaliza descrição (lead)
        if "description" in news:
            old_desc = news["description"]
            new_desc = service._normalize_for_tts(old_desc)
            if old_desc != new_desc:
                news["description"] = new_desc
                count += 1

# Salva cache atualizado
with open(cache_path, 'w', encoding='utf-8') as f:
    json.dump(cache, f, indent=2, ensure_ascii=False)

print(f"Saneamento concluído! {count} campos foram normalizados no cache.")
