import sys

# Adiciona o caminho do projeto
sys.path.append(r"x:\Programas\PLAYOUT IA")
sys.path.append(r"x:\Programas\PLAYOUT IA\src")

from ai.services.news_cache_service import NewsCacheService

print("--- DIAGNÓSTICO DE FONTES NOVAS ---")
service = NewsCacheService()
print(f"UF Detectada: {service._station_uf}")

# Identifica quais são as novas fontes
target_keys = ["radio_gov", "radioagencia_nacional", "radioagencia_camara"]
# Adiciona G1 Regional se existir
regional_key = f"g1_{service._station_uf.lower()}"
if regional_key in service.RSS_SOURCES:
    target_keys.append(regional_key)

print(f"Fontes Alvo: {target_keys}")

# Filtra RSS_SOURCES para manter APENAS as novas
service.RSS_SOURCES = {k: v for k, v in service.RSS_SOURCES.items() if k in target_keys}
print(f"RSS_SOURCES filtrado: {list(service.RSS_SOURCES.keys())}")

# Executa atualização
print("Iniciando atualização focada...")
service.update_cache()

# Verifica resultados
all_news = service._get_all_news()
print(f"\nTotal de notícias após update: {len(all_news)}")

for key in target_keys:
    # Busca notícias dessa fonte
    source_name = service.RSS_SOURCES[key]["name"]
    news_from_source = [n for n in all_news if n["source"] == source_name]
    print(f"Fonte '{source_name}': {len(news_from_source)} notícias")

    # Verifica multimídia
    audio_count = sum(1 for n in news_from_source if n.get("audio_url"))
    image_count = sum(1 for n in news_from_source if n.get("image_url"))
    if len(news_from_source) > 0:
        print(f"  -> {audio_count} com áudio, {image_count} com imagem")
        # Mostra um exemplo
        print(f"  -> Exemplo: {news_from_source[0]['title']}")
        print(f"  -> Audio URL: {news_from_source[0].get('audio_url')}")

print("\n--- FONTES ENCONTRADAS NO CACHE FINAL ---")
found_sources = set(n.get("source") for n in all_news)
print(found_sources)

print("\n--- FIM DO TESTE ---")
