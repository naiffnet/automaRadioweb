import sys

# Adiciona o caminho do projeto para importar o serviço
sys.path.append(r"x:\Programas\PLAYOUT IA")
sys.path.append(r"x:\Programas\PLAYOUT IA\src")

from ai.services.news_cache_service import NewsCacheService

service = NewsCacheService()

test_cases = [
    "Futebol ⚽: Gol de placa! 🏟️",
    "Economia 💰 subiu! 📈",
    "Previsão do tempo: 🌦️ Sol com chuva.",
    "Bandeira do Brasil 🇧🇷 no topo.",
    "Relógio 🕰️ marca 18h.",
    "Título com símbolos: 🏛️ Governo anuncia novas medidas.",
    "Esportes: 👟 tênis e 🏀 basquete.",
    "Breaking News 🚨: Urgente!",
    "Emoji estranho 🫥 e 🫠",
    "Símbolo técnico ⛑️ e 🧪"
]

print("--- TESTE DE REMOÇÃO DE EMOJIS V2.7 ---")
for original in test_cases:
    clean = service._remove_emojis(original)
    norm = service._normalize_for_tts(original)
    print(f"Original:   {original}")
    print(f"Limpo:      {clean}")
    print(f"Normalizado TTS: {norm}")
    print("-" * 30)
