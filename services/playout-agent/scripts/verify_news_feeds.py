import asyncio
import os
import sys

# Add src to path
sys.path.append(os.path.abspath("src"))

from ai.services.news_cache_service import NewsCacheService


async def verify_feeds():
    print("Initializing NewsCacheService...")
    service = NewsCacheService()

    # We want to check if the new sources are there
    sources = service.RSS_SOURCES
    expected = ["gazeta_geral", "gazeta_corinthians", "gazeta_futebol"]

    for e in expected:
        if e in sources:
            print(f"✅ Source '{e}' found.")
        else:
            print(f"❌ Source '{e}' NOT found!")
            return False

    print("\nUpdating cache (this might take a few seconds)...")
    service.update_cache()

    # Check if we have sports news from Gazeta
    with service._lock:
        sports_news = service._cache.get("categories", {}).get("esportes", [])

    gazeta_news = [n for n in sports_news if "gazetaesportiva" in n.get("link", "")]

    if gazeta_news:
        print(f"✅ Found {len(gazeta_news)} news items from Gazeta Esportiva in 'esportes' category.")
        for i, news in enumerate(gazeta_news[:3], 1):
            print(f"   {i}. {news.get('title')}")
    else:
        print("❌ No news items found from Gazeta Esportiva.")
        return False

    return True

if __name__ == "__main__":
    success = asyncio.run(verify_feeds())
    if success:
        print("\nVerification SUCCESSFUL")
    else:
        print("\nVerification FAILED")
        sys.exit(1)
