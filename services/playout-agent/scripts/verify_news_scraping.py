import os
import sys
import time

# Adiciona o diretório raiz ao path
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT_DIR)

from src.modules.news.config.sources import RSS_SOURCES
from src.modules.news.services.cache_service import CacheService
from src.modules.news.services.scraper_service import ScraperService


def test_manual_update():
    print("Iniciando Verificação Manual de Scraping...")
    
    cache = CacheService()
    scraper = ScraperService(cache)
    
    # Reduzindo fontes para um teste mais rápido, mas incluindo uma nova categoria
    test_sources = {
        "ge_rs": RSS_SOURCES["ge_rs"],
        "g1_loterias": RSS_SOURCES["g1_loterias"],
        "portal_gov": RSS_SOURCES["portal_gov"]
    }
    
    print(f"Fontes de teste: {[s['name'] for s in test_sources.values()]}")
    scraper.update_all(test_sources)
    
    # Aguarda a thread terminar (máx 60s)
    start = time.time()
    while scraper._running and time.time() - start < 60:
        time.sleep(1)
    
    if scraper._running:
        print("Erro: Scraping demorou muito!")
        return
        
    print("Scraping finalizado. Verificando cache...")
    all_news_dict = cache.get_all_news()
    
    # Achata o dicionário em uma lista única de notícias
    all_news = []
    for news_list in all_news_dict.values():
        all_news.extend(news_list)
    
    found_loterias = any(n.get('category') == 'loterias' for n in all_news)
    found_esportes = any(n.get('category') == 'esportes' for n in all_news)
    found_gov = any(n.get('category') == 'gov' for n in all_news)
    
    print(f"Notícias no total: {len(all_news)}")
    print(f"Categoria 'loterias' encontrada: {found_loterias}")
    print(f"Categoria 'esportes' encontrada: {found_esportes}")
    print(f"Categoria 'gov' encontrada: {found_gov}")
    
    if found_loterias and found_esportes and found_gov:
        print("\n✅ VERIFICAÇÃO MANUAL COMPLETA COM SUCESSO!")
    else:
        print("\n❌ FALHA: Alguma categoria não foi populada.")

if __name__ == "__main__":
    test_manual_update()
