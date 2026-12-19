import os
import sys
import time

# Adiciona o diretório raiz ao path
sys.path.append(os.path.abspath("."))

from unittest.mock import MagicMock

from src.backend.controllers.playlist_manager import PlaylistManager
from src.backend.services.media_index_service import MediaIndexService


def test_playlist_perf():
    print("--- Teste de Performance da Playlist ---")
    pm = PlaylistManager()
    indexer = MediaIndexService(db_path="media_cache.db")
    
    # Mock do player
    player = MagicMock()
    player.is_playing = False
    player.duration = 0
    player.position = 0
    
    # Adiciona alguns arquivos (ajuste para caminhos reais se necessário)
    test_files = [
        "x:/Programas/PLAYOUT IA/tests/test_audio.mp3", # Caminho hipotético
    ]
    
    # Filtra apenas arquivos que existem para um teste real
    real_files = [f for f in test_files if os.path.exists(f)]
    if not real_files:
        print("Nenhum arquivo de teste real encontrado. Usando mocks para caminhos.")
        real_files = ["mock_song_1.mp3", "mock_song_2.mp3"]
    
    for f in real_files:
        pm.add(f)
        
    print(f"Playlist com {len(real_files)} itens.")
    
    start = time.time()
    formatted = pm.get_playlist_formatted(player, indexer=indexer)
    end = time.time()
    
    print(f"Tempo de get_playlist_formatted: {(end - start) * 1000:.2f}ms")
    
    if formatted:
        print(f"Exemplo de loudness: {formatted[0].get('loudness')}")
    
    if (end - start) < 0.1:
        print("✅ PERFORMANCE OK (< 100ms)")
    else:
        print("❌ PERFORMANCE FRACA (> 100ms)")

if __name__ == "__main__":
    test_playlist_perf()
