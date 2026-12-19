import sys

# Adiciona o caminho do projeto para importar o serviço
sys.path.append(r"x:\Programas\PLAYOUT IA")
sys.path.append(r"x:\Programas\PLAYOUT IA\src")

from src.modules.news.config.sources import RSS_SOURCES
from src.modules.news.services.cache_service import CacheService
from src.modules.news.services.scraper_service import ScraperService

cache = CacheService()
service = ScraperService(cache)

print("\n--- TESTE DE FONTES MULTIMÍDIA V4.0 (MODULAR) ---")
print(f"Fontes Configuradas: {list(RSS_SOURCES.keys())}")

# Tenta atualizar o cache para as novas fontes
print("\nIniciando atualização de teste (pode demorar alguns segundos)...")
service.update_all(RSS_SOURCES)

all_news = cache.get_all_news()
# Flatten categories to verify total
total_news = sum(len(items) for items in all_news.values())
print(f"\nTotal de notícias no cache: {total_news}")

# Verifica presenca das novas fontes
sources_found = set(n.get("source") for n in all_news)
print(f"Fontes encontradas no cache: {sources_found}")

# Amostra de noticias com audio/imagem
print("\n--- AMOSTRA DE RESULTADOS ---")
count = 0
for news in all_news:
    source = news.get("source", "")
    has_audio = bool(news.get("audio_url"))
    has_image = bool(news.get("image_url"))

    if has_audio or "G1" in source:
        print(f"[{source}] {news['title']}")
        if has_audio: print(f"  -> Áudio: {news['audio_url']}")
        if has_image: print(f"  -> Imagem: {news['image_url']}")
        print("-" * 20)
        count += 1
        if count >= 10: break
