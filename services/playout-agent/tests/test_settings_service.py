"""
═══════════════════════════════════════════════════════════════════════════════
                    TESTS - SettingsService
═══════════════════════════════════════════════════════════════════════════════
Testes unitários para gerenciamento de configurações.
"""

from unittest.mock import patch

import pytest


class TestSettingsService:
    """Testes para SettingsService"""

    @pytest.fixture(autouse=True)
    def setup(self):
        """Cria instância com mock de persistência para não tocar disco."""
        with patch("src.backend.services.settings_service.load_config", return_value={}):
            with patch("src.backend.services.settings_service.save_config"):
                from src.backend.services.settings_service import SettingsService
                self.svc = SettingsService()

    def test_defaults_loaded(self):
        """Verifica se os defaults são carregados corretamente."""
        assert self.svc.get("stationName") == "MediaPlayout"
        assert self.svc.get("themeName") == "obsidian"
        assert self.svc.get("aiEnabled") is True

    def test_get_missing_key_returns_default(self):
        """Verifica se get() retorna o default quando a chave não existe."""
        assert self.svc.get("chave_inexistente") is None
        assert self.svc.get("chave_inexistente", 42) == 42

    def test_eq_bands_validation_short(self):
        """Verifica se eqBands curtas são preenchidas até 16 elementos."""
        with patch("src.backend.services.settings_service.load_config", return_value={"eqBands": [1.0, 2.0]}):
            with patch("src.backend.services.settings_service.save_config"):
                from src.backend.services.settings_service import SettingsService
                svc = SettingsService()
                bands = svc.get("eqBands")
                assert len(bands) == 16
                assert bands[0] == 1.0
                assert bands[2] == 0.0  # Preenchido

    def test_eq_bands_validation_long(self):
        """Verifica se eqBands longas são truncadas para 16 elementos."""
        with patch("src.backend.services.settings_service.load_config", return_value={"eqBands": [1.0] * 20}):
            with patch("src.backend.services.settings_service.save_config"):
                from src.backend.services.settings_service import SettingsService
                svc = SettingsService()
                assert len(svc.get("eqBands")) == 16

    def test_save_updates_settings(self):
        """Verifica se save() mescla novas configurações."""
        with patch("src.backend.services.settings_service.save_config") as mock_save:
            self.svc.save({"stationName": "Radio Nova"})
            assert self.svc.get("stationName") == "Radio Nova"
            mock_save.assert_called_once()

    def test_all_settings_returns_dict(self):
        """Verifica se all_settings retorna um dicionário completo."""
        settings = self.svc.all_settings
        assert isinstance(settings, dict)
        assert "stationName" in settings
        assert "aiEnabled" in settings
        assert "startupMode" in settings

    def test_ai_defaults_present(self):
        """Verifica se todos os defaults de IA estão presentes."""
        assert self.svc.get("songAnnouncerEnabled") is True
        assert self.svc.get("newsHourEnabled") is True
        assert self.svc.get("weatherEnabled") is True
        assert self.svc.get("songAnnouncerFrequency") == 3

    def test_startup_defaults_present(self):
        """Verifica se todos os defaults de startup estão presentes."""
        assert self.svc.get("startupMode") == "resume"
        assert self.svc.get("startupDelay") == 2
        assert self.svc.get("lastTrackIndex") == 0
