"""
═══════════════════════════════════════════════════════════════════════════════
                    TESTS - HistoryService
═══════════════════════════════════════════════════════════════════════════════
Testes unitários para o serviço de histórico de reprodução.
"""

import os
from unittest.mock import patch

import pytest

from src.backend.services.history_service import HistoryService


class TestHistoryService:
    """Testes para HistoryService"""

    @pytest.fixture(autouse=True)
    def setup(self, tmp_path):
        """Cria instância com diretório temporário."""
        self.tmp_dir = str(tmp_path)
        self.tmp_csv = os.path.join(self.tmp_dir, "playback_history.csv")
        with patch("src.backend.services.history_service.LOGS_DIR", self.tmp_dir):
            with patch("src.backend.services.history_service.HISTORY_FILE", self.tmp_csv):
                self.svc = HistoryService()

    def test_init_empty(self):
        """Verifica inicialização com histórico vazio."""
        assert self.svc.count == 0
        assert self.svc.items == []

    def test_add_entry(self):
        """Verifica adição de uma entrada."""
        with patch("src.backend.services.history_service.HISTORY_FILE", self.tmp_csv):
            self.svc.add_entry("Emoções", "Roberto Carlos", "/music/emocoes.mp3")
        
        assert self.svc.count == 1
        entry = self.svc.items[0]
        assert entry["title"] == "Emoções"
        assert entry["artist"] == "Roberto Carlos"
        assert entry["path"] == "/music/emocoes.mp3"

    def test_add_entry_without_artist(self):
        """Verifica que artista vazio recebe 'Desconhecido'."""
        with patch("src.backend.services.history_service.HISTORY_FILE", self.tmp_csv):
            self.svc.add_entry("Song", "", "/music/song.mp3")
        
        assert self.svc.items[0]["artist"] == "Desconhecido"

    def test_max_100_entries(self):
        """Verifica que a lista nunca excede 100 entradas na memória."""
        with patch("src.backend.services.history_service.HISTORY_FILE", self.tmp_csv):
            for i in range(105):
                self.svc.add_entry(f"Song {i}", "Artist", f"/music/song{i}.mp3")
        
        assert self.svc.count == 100

    def test_most_recent_first(self):
        """Verifica que a entrada mais recente aparece primeiro."""
        with patch("src.backend.services.history_service.HISTORY_FILE", self.tmp_csv):
            self.svc.add_entry("Primeira", "A", "/a.mp3")
            self.svc.add_entry("Segunda", "B", "/b.mp3")
        
        assert self.svc.items[0]["title"] == "Segunda"

    def test_clear(self):
        """Verifica se clear() limpa tudo."""
        with patch("src.backend.services.history_service.HISTORY_FILE", self.tmp_csv):
            self.svc.add_entry("Song", "Artist", "/music/song.mp3")
            self.svc.clear()
        
        assert self.svc.count == 0

    def test_csv_persistence(self):
        """Verifica se os dados são salvos no CSV."""
        with patch("src.backend.services.history_service.HISTORY_FILE", self.tmp_csv):
            self.svc.add_entry("Persistent", "Artist", "/music/p.mp3")
        
        assert os.path.exists(self.tmp_csv)
        with open(self.tmp_csv, "r", encoding="utf-8") as f:
            content = f.read()
        assert "Persistent" in content

    def test_entry_has_date_and_time(self):
        """Verifica se cada entrada possui date e time."""
        with patch("src.backend.services.history_service.HISTORY_FILE", self.tmp_csv):
            self.svc.add_entry("Song", "Artist", "/music/song.mp3")
        
        entry = self.svc.items[0]
        assert "date" in entry
        assert "time" in entry
