import json
import os

path = "data/cache/news_cache.json"
if not os.path.exists(path):
    print("Cache file not found!")
    exit()

with open(path, 'r', encoding='utf-8') as f:
    data = json.load(f)

print(f"Last Update: {data.get('last_update')}")
categories = data.get("categories", {})

source_counts = {}
multimedia_counts = {"audio": 0, "image": 0}

for cat, news_list in categories.items():
    for news in news_list:
        source = news.get("source", "Unknown")
        source_counts[source] = source_counts.get(source, 0) + 1

        if news.get("audio_url"):
            multimedia_counts["audio"] += 1
        if news.get("image_url"):
            multimedia_counts["image"] += 1

print("\n--- CONTAGEM POR FONTE ---")
for source, count in sorted(source_counts.items()):
    print(f"{source}: {count}")

print("\n--- MULTIMÍDIA ---")
print(f"Audio: {multimedia_counts['audio']}")
print(f"Image: {multimedia_counts['image']}")
