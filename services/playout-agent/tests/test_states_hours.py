import sys

# Adiciona o caminho do projeto para importar o serviço
sys.path.append(r"x:\Programas\PLAYOUT IA")
sys.path.append(r"x:\Programas\PLAYOUT IA\src")

from ai.services.news_cache_service import NewsCacheService

service = NewsCacheService()

test_cases = [
    "O evento no RJ começa às 18 h.",
    "Temporal em SP causa alagamentos.",
    "A reunião será em MG as 14h30.",
    "Em RS o clima está frio.",
    "Acidente na BR no DF agora às 9 h.",
    "A partida entre times de SC e PR será amanhã.",
    "O voo sai de AL para TO às 15:00.",
    "Ele disse que se encontrariam às 10h.",
    "Isso se refere ao estado de SE.",
]

print("--- TESTE DE ESTADOS E HORAS TTS V2.6 ---")
for original in test_cases:
    normalized = service._normalize_for_tts(original)
    print(f"Original:   {original}")
    print(f"Normalizado: {normalized}")
    print("-" * 30)
