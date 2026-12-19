"""
═══════════════════════════════════════════════════════════════════════════════
                    TESTS - PlaylistManager
═══════════════════════════════════════════════════════════════════════════════

Testes unitários para o gerenciador de playlist.
"""

import os
import sys

import pytest

# Adiciona o diretório raiz ao path para imports
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT_DIR)

from src.backend.controllers.playlist_manager import PlaylistManager


class TestPlaylistManager:
    """Testes para PlaylistManager"""

    def test_init_empty(self):
        """Testa inicialização com playlist vazia"""
        pm = PlaylistManager()
        assert pm.count == 0
        assert pm.current_index == -1
        assert pm.items == []

    def test_add_single_item(self):
        """Testa adição de um único item"""
        pm = PlaylistManager()
        pm.add('/music/test.mp3', 'file', 'Test Song')

        assert pm.count == 1
        assert pm.current_index == 0
        assert pm.items[0]['title'] == 'Test Song'

    def test_add_multiple_items(self):
        """Testa adição de múltiplos itens"""
        pm = PlaylistManager()
        pm.add('/music/song1.mp3', 'file', 'Song 1')
        pm.add('/music/song2.mp3', 'file', 'Song 2')
        pm.add('/music/song3.mp3', 'file', 'Song 3')

        assert pm.count == 3
        assert pm.current_index == 0

    def test_get_next_index_sequential_from_start(self):
        """Testa get_next_index em modo sequencial a partir do início"""
        pm = PlaylistManager()
        pm.add('/music/song1.mp3', 'file', 'Song 1')
        pm.add('/music/song2.mp3', 'file', 'Song 2')
        pm.add('/music/song3.mp3', 'file', 'Song 3')

        # current_index = 0, next deve ser 1
        assert pm.get_next_index() == 1

    def test_get_next_index_sequential_wrap_around(self):
        """Testa get_next_index com wrap-around no final da lista"""
        pm = PlaylistManager()
        pm.add('/music/song1.mp3', 'file', 'Song 1')
        pm.add('/music/song2.mp3', 'file', 'Song 2')
        pm.add('/music/song3.mp3', 'file', 'Song 3')

        pm.current_index = 2  # Último item
        assert pm.get_next_index() == 0  # Volta ao início

    def test_get_next_index_with_minus_one(self):
        """Testa get_next_index quando current_index é -1 (nova playlist)"""
        pm = PlaylistManager()
        pm.add('/music/song1.mp3', 'file', 'Song 1')
        pm.add('/music/song2.mp3', 'file', 'Song 2')

        # Simula carregamento de nova playlist
        pm._current_index = -1

        # (-1 + 1) % 2 = 0, deve retornar o primeiro item
        assert pm.get_next_index() == 0

    def test_remove_item(self):
        """Testa remoção de item"""
        pm = PlaylistManager()
        pm.add('/music/song1.mp3', 'file', 'Song 1')
        pm.add('/music/song2.mp3', 'file', 'Song 2')

        pm.remove(0)

        assert pm.count == 1
        assert pm.items[0]['title'] == 'Song 2'

    def test_move_item(self):
        """Testa movimentação de item na playlist"""
        pm = PlaylistManager()
        pm.add('/music/song1.mp3', 'file', 'Song 1')
        pm.add('/music/song2.mp3', 'file', 'Song 2')
        pm.add('/music/song3.mp3', 'file', 'Song 3')

        pm.move(0, 2)  # Move Song 1 para o final

        assert pm.items[0]['title'] == 'Song 2'
        assert pm.items[2]['title'] == 'Song 1'

    def test_current_path_valid_index(self):
        """Testa current_path com índice válido"""
        pm = PlaylistManager()
        pm.add('/music/test.mp3', 'file', 'Test')

        path = pm.current_path
        assert path is not None
        assert path['path'] == '/music/test.mp3'

    def test_current_path_invalid_index(self):
        """Testa current_path com índice inválido"""
        pm = PlaylistManager()
        # Playlist vazia, current_index = -1
        assert pm.current_path is None

    def test_playback_mode_repeat(self):
        """Testa modo repeat (0) - sempre retorna o mesmo índice"""
        pm = PlaylistManager()
        pm.add('/music/song1.mp3', 'file', 'Song 1')
        pm.add('/music/song2.mp3', 'file', 'Song 2')

        pm.set_playback_mode(0)  # Repeat
        pm.current_index = 1

        assert pm.get_next_index() == 1  # Mesmo índice

    def test_empty_playlist_next_index(self):
        """Testa get_next_index com playlist vazia"""
        pm = PlaylistManager()
        assert pm.get_next_index() == -1


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
