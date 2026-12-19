"""
═══════════════════════════════════════════════════════════════════════════════
                    TESTS - StreamingService (Auth Logic)
═══════════════════════════════════════════════════════════════════════════════
Testes unitários para a lógica de autenticação e construção de comando FFmpeg.
"""

import pytest

from src.backend.services.streaming_service import StreamingService


class TestStreamingAuth:
    """Testes para lógica de autenticação do StreamingService"""

    @pytest.fixture(autouse=True)
    def setup(self):
        self.svc = StreamingService()
        self.base_config = {
            "servidor_endereco": "radio.example.com",
            "porta": 8000,
            "usuario": "",
            "senha_stream": "pass123",
            "mount_point": "/live",
            "bitrate": 128,
            "formato": "mp3",
            "servidor_tipo": "icecast",
        }

    def test_empty_user_defaults_to_source(self):
        """Icecast: Usuário vazio deve usar 'source' como padrão."""
        cmd = self.svc._build_ffmpeg_command(self.base_config)
        url = cmd[-1]
        assert "source:pass123@" in url

    def test_custom_user_respected(self):
        """Icecast: Usuário customizado deve ser respeitado."""
        config = {**self.base_config, "usuario": "admin"}
        cmd = self.svc._build_ffmpeg_command(config)
        url = cmd[-1]
        assert "admin:pass123@" in url

    def test_missing_user_key_defaults_to_source(self):
        """Icecast: Sem campo 'usuario' deve usar 'source'."""
        config = {**self.base_config}
        del config["usuario"]
        cmd = self.svc._build_ffmpeg_command(config)
        url = cmd[-1]
        assert "source:pass123@" in url

    def test_url_format_icecast(self):
        """Verifica formato completo da URL Icecast."""
        cmd = self.svc._build_ffmpeg_command(self.base_config)
        url = cmd[-1]
        assert url == "icecast://source:pass123@radio.example.com:8000/live"

    def test_port_in_url(self):
        """Verifica que a porta aparece na URL."""
        config = {**self.base_config, "porta": 9999}
        cmd = self.svc._build_ffmpeg_command(config)
        url = cmd[-1]
        assert ":9999/" in url

    def test_mount_point_in_url(self):
        """Verifica que o mount point aparece na URL."""
        config = {**self.base_config, "mount_point": "/stream"}
        cmd = self.svc._build_ffmpeg_command(config)
        url = cmd[-1]
        assert url.endswith("/stream")

    def test_command_is_list(self):
        """Verifica que o comando FFmpeg retornado é uma lista."""
        cmd = self.svc._build_ffmpeg_command(self.base_config)
        assert isinstance(cmd, list)
        assert len(cmd) > 0
