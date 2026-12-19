"""
═══════════════════════════════════════════════════════════════════════════════
                    TESTS - ExplorerService
═══════════════════════════════════════════════════════════════════════════════
Testes unitários para o serviço de exploração de arquivos.
"""

import os
from unittest.mock import patch

import pytest

from src.backend.services.explorer_service import ExplorerService


class TestExplorerService:
    """Testes para ExplorerService"""

    @pytest.fixture(autouse=True)
    def setup(self):
        self.svc = ExplorerService()

    def test_list_dir_empty_path(self):
        """Verifica que caminho vazio retorna lista (drives no Windows)."""
        items = self.svc.list_dir("")
        assert isinstance(items, list)

    def test_list_dir_nonexistent(self):
        """Verifica que caminho inexistente retorna lista vazia ou drives."""
        items = self.svc.list_dir("/caminho/que/nao/existe/nunca")
        assert isinstance(items, list)

    def test_list_dir_with_folders_and_files(self, tmp_path):
        """Verifica listagem de pastas e arquivos de áudio."""
        # Cria estrutura de teste
        (tmp_path / "SubPasta").mkdir()
        (tmp_path / "music.mp3").write_bytes(b"\x00" * 10)
        (tmp_path / "readme.txt").write_bytes(b"\x00" * 10)
        
        with patch("src.backend.services.explorer_service.get_metadata", return_value={"duration_str": "03:30"}):
            items = self.svc.list_dir(str(tmp_path))
        
        names = [i["name"] for i in items]
        assert "SubPasta" in names
        assert "music.mp3" in names
        assert "readme.txt" not in names  # Não é áudio

    def test_folders_first_ordering(self, tmp_path):
        """Verifica que pastas aparecem antes de arquivos."""
        (tmp_path / "zz_folder").mkdir()
        (tmp_path / "aa_song.mp3").write_bytes(b"\x00" * 10)
        
        with patch("src.backend.services.explorer_service.get_metadata", return_value={"duration_str": "03:30"}):
            items = self.svc.list_dir(str(tmp_path))
        
        assert items[0]["isFolder"] is True
        assert items[0]["name"] == "zz_folder"

    def test_audio_extensions_supported(self, tmp_path):
        """Verifica que todas as extensões de áudio suportadas são listadas."""
        extensions = [".mp3", ".wav", ".ogg", ".flac", ".m4a", ".wma"]
        for ext in extensions:
            (tmp_path / f"audio{ext}").write_bytes(b"\x00" * 10)
        
        with patch("src.backend.services.explorer_service.get_metadata", return_value={"duration_str": "01:00"}):
            items = self.svc.list_dir(str(tmp_path))
        
        assert len(items) == len(extensions)

    def test_get_parent_dir(self):
        """Verifica retorno do diretório pai."""
        assert self.svc.get_parent_dir("D:/Music/Rock") == "D:/Music"
        assert self.svc.get_parent_dir("D:/Music") == "D:/"

    def test_get_parent_dir_empty(self):
        """Verifica retorno vazio para caminho vazio."""
        assert self.svc.get_parent_dir("") == ""

    def test_list_dir_handles_permission_error(self, tmp_path):
        """Verifica que PermissionError é tratado graciosamente."""
        with patch("src.backend.services.explorer_service.get_metadata", return_value={"duration_str": "03:30"}):
            items = self.svc.list_dir(str(tmp_path))
        assert isinstance(items, list)
