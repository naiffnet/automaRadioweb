"""
═══════════════════════════════════════════════════════════════════════════════
                    TESTS - CartridgeService
═══════════════════════════════════════════════════════════════════════════════
Testes unitários para os slots da cartucheira (F1-F12).
"""

import pytest

from src.backend.services.cartridge_service import CartridgeService


class TestCartridgeService:
    """Testes para CartridgeService"""

    @pytest.fixture(autouse=True)
    def setup(self):
        self.svc = CartridgeService()

    def test_init_12_slots(self):
        """Verifica que são criados 12 slots vazios."""
        assert len(self.svc._slots) == 12
        assert len(self.svc._names) == 12
        assert len(self.svc._colors) == 12

    def test_all_slots_empty_on_init(self):
        """Verifica que todos os slots iniciam vazios."""
        for i in range(12):
            assert self.svc.get_path(i) == ""

    def test_default_color(self):
        """Verifica cor padrão dos slots."""
        for i in range(12):
            assert self.svc.get_color(i) == "#cc0000"

    def test_load_slot(self):
        """Verifica carregamento de arquivo em um slot."""
        self.svc.load(0, "/music/jingle.mp3")
        assert self.svc.get_path(0) == "/music/jingle.mp3"
        assert self.svc.names[0] == "jingle.mp3"

    def test_load_slot_strips_file_prefix(self):
        """Verifica que o prefixo file:/// é removido."""
        self.svc.load(5, "file:///D:/audio/jingle.mp3")
        assert self.svc.get_path(5) == "D:/audio/jingle.mp3"

    def test_load_out_of_bounds(self):
        """Verifica que carregar fora dos limites não causa erro."""
        self.svc.load(-1, "/nope.mp3")
        self.svc.load(12, "/nope.mp3")
        self.svc.load(99, "/nope.mp3")
        # Nenhum slot deve ter sido afetado
        for i in range(12):
            assert self.svc.get_path(i) == ""

    def test_clear_slot(self):
        """Verifica limpeza de um slot."""
        self.svc.load(3, "/music/test.mp3")
        self.svc.clear(3)
        assert self.svc.get_path(3) == ""
        assert self.svc.names[3] == ""
        assert self.svc.get_color(3) == "#cc0000"

    def test_set_color(self):
        """Verifica alteração de cor de um slot."""
        self.svc.set_color(7, "#00ff00")
        assert self.svc.get_color(7) == "#00ff00"

    def test_get_color_out_of_bounds(self):
        """Verifica que get_color fora dos limites retorna cor padrão."""
        assert self.svc.get_color(-1) == "#cc0000"
        assert self.svc.get_color(99) == "#cc0000"

    def test_get_slots_info(self):
        """Verifica retorno completo de informações dos slots."""
        self.svc.load(0, "/music/test.mp3")
        self.svc.set_color(0, "#0000ff")
        info = self.svc.get_slots_info()
        assert len(info) == 12
        assert info[0]["slotName"] == "test.mp3"
        assert info[0]["slotColor"] == "#0000ff"
        assert info[0]["slotIndex"] == 0
