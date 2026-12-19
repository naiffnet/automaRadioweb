import sys

# Adiciona o caminho do projeto para importar o serviço
sys.path.append(r"x:\Programas\PLAYOUT IA")
sys.path.append(r"x:\Programas\PLAYOUT IA\src")

from ai.services.news_cache_service import NewsCacheService

service = NewsCacheService()

test_cases = [
    "O dólar subiu para U$ 5,25 vs o Euro que fechou a € 1,12.",
    "A reunião do Copom no BC decidiu manter a Selic.",
    "O evento será em 15/03/2026 às 14h30.",
    "São Paulo vs Palmeiras jogam hoje às 20:00.",
    "A Opep e o Brics discutiram o preço do barril a $ 80,00.",
    "O Dr. Silva viajou 100km/h na Rod. Castello Branco.",
    "A inflação medida pelo IPCA subiu 0,5% no mês.",
    "O Gov. do estado sancionou a pág. 12 do cap. 3.",
    "A taxa de 10% é menor que a de 20%.",
    "Entre em contato via WhatsApp p/ mais informações vc mesmo.",
    "O PIB cresceu 2% vs a queda de 1% no trimestre anterior."
]

print("--- TESTE DE FILTRO LITERÁRIO TTS V2.5 ---")
for original in test_cases:
    normalized = service._normalize_for_tts(original)
    print(f"Original:   {original}")
    print(f"Normalizado: {normalized}")
    print("-" * 30)
