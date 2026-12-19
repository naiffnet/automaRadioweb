import sys

# Adiciona o caminho do projeto para importar o serviço
sys.path.append(r"x:\Programas\PLAYOUT IA")
sys.path.append(r"x:\Programas\PLAYOUT IA\src")

from ai.services.news_cache_service import NewsCacheService

service = NewsCacheService()

test_cases = [
    "O STF decidiu sobre o MEC.",
    "O dólar subiu R$ 5,25 hoje.",
    "A reunião será em 07/02 às 14:30.",
    "O carro estava a 100 km/h.",
    "Isso representa 10% de aumento.",
    "A 1ª vez foi melhor que a 2ª.",
    "O Dr. Silva e a Dra. Maria foram à Av. Brasil.",
    "O PIB cresceu 2% no trimestre."
]

print("--- TESTE DE NORMALIZAÇÃO TTS ---")
for original in test_cases:
    normalized = service._normalize_for_tts(original)
    print(f"Original:   {original}")
    print(f"Normalizado: {normalized}")
    print("-" * 30)
