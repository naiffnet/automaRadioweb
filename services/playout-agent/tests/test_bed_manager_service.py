"""
═══════════════════════════════════════════════════════════════════════════════
                    TESTS - BedManagerService
═══════════════════════════════════════════════════════════════════════════════
Testes unitários para o gerenciador de trilhas de fundo (beds).
"""

import os

import pytest

from src.backend.services.bed_manager_service import BedManagerService


class TestBedManagerService:
    """Testes para BedManagerService"""

    @pytest.fixture(autouse=True)
    def setup(self, tmp_path):
        """Cria instância com diretório temporário."""
        self.beds_dir = str(tmp_path / "beds")
        self.svc = BedManagerService(beds_dir=self.beds_dir)

    def test_init_creates_dir(self):
        """Verifica se o diretório de beds é criado automaticamente."""
        assert os.path.exists(self.svc.beds_dir)

    def test_list_beds_empty(self):
        """Verifica lista vazia quando não há arquivos."""
        beds = self.svc.list_beds()
        assert beds == []

    def test_list_beds_filters_extensions(self):
        """Verifica que list_beds retorna apenas arquivos de áudio."""
        # Cria arquivos de teste
        for name in ["track.mp3", "sound.wav", "bg.m4a", "readme.txt", "image.jpg"]:
            (open(os.path.join(self.svc.beds_dir, name), "w")).close()
        
        beds = self.svc.list_beds()
        names = [b["name"] for b in beds]
        assert "track.mp3" in names
        assert "sound.wav" in names
        assert "bg.m4a" in names
        assert "readme.txt" not in names
        assert "image.jpg" not in names

    def test_list_beds_has_size(self):
        """Verifica que cada bed retorna o tamanho formatado."""
        path = os.path.join(self.svc.beds_dir, "test.mp3")
        with open(path, "wb") as f:
            f.write(b"\x00" * 1024 * 1024)  # 1MB
        
        beds = self.svc.list_beds()
        assert len(beds) == 1
        assert "1.0 MB" in beds[0]["size"]

    def test_import_bed(self, tmp_path):
        """Verifica importação de arquivo externo."""
        source = tmp_path / "external" / "jingle.mp3"
        source.parent.mkdir()
        source.write_bytes(b"\x00" * 100)
        
        result = self.svc.import_bed(str(source))
        assert result is True
        assert os.path.exists(os.path.join(self.svc.beds_dir, "jingle.mp3"))

    def test_import_bed_strips_file_prefix(self, tmp_path):
        """Verifica que o prefixo file:/// é tratado."""
        source = tmp_path / "ext" / "test.mp3"
        source.parent.mkdir()
        source.write_bytes(b"\x00" * 50)
        
        result = self.svc.import_bed(f"file:///{source}")
        assert result is True

    def test_import_nonexistent_file(self):
        """Verifica que importar arquivo inexistente retorna False."""
        result = self.svc.import_bed("/caminho/fake/audio.mp3")
        assert result is False

    def test_get_random_bed_empty(self):
        """Verifica que retorna string vazia sem beds."""
        assert self.svc.get_random_bed() == ""

    def test_get_random_bed_with_files(self):
        """Verifica que retorna um caminho válido com beds disponíveis."""
        for name in ["a.mp3", "b.mp3", "c.wav"]:
            open(os.path.join(self.svc.beds_dir, name), "w").close()
        
        bed = self.svc.get_random_bed()
        assert bed != ""
        assert os.path.basename(bed) in ["a.mp3", "b.mp3", "c.wav"]

    def test_delete_bed(self):
        """Verifica exclusão de um arquivo de bed."""
        path = os.path.join(self.svc.beds_dir, "deleteme.mp3")
        open(path, "w").close()
        
        result = self.svc.delete_bed("deleteme.mp3")
        assert result is True
        assert not os.path.exists(path)

    def test_delete_nonexistent(self):
        """Verifica que deletar arquivo inexistente retorna False."""
        result = self.svc.delete_bed("naoexiste.mp3")
        assert result is False
