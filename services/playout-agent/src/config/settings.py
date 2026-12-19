"""
Settings - Configurações da aplicação
"""

import os

from PyQt6.QtCore import QSettings


class Settings:
    """Gerenciador de configurações da aplicação"""

    # Caminhos padrão
    DEFAULT_LIBRARY_PATH = "D:\\RME OK\\"

    # Extensões suportadas
    AUDIO_EXTENSIONS = {'.mp3', '.wav', '.ogg', '.flac', '.aac', '.wma', '.m4a'}
    VIDEO_EXTENSIONS = {'.mp4', '.avi', '.mkv', '.mov', '.wmv', '.flv'}

    # Cores do tema
    COLORS = {
        'background': '#1a1a1a',
        'surface': '#1e1e1e',
        'surface_light': '#252525',
        'border': '#333333',
        'text': '#cccccc',
        'text_dim': '#888888',
        'primary': '#0078d4',
        'accent': '#00aaff',
        'success': '#00aa00',
        'warning': '#ffc107',
        'danger': '#c42b1c',
        'orange': '#ff6b00',
    }

    _qsettings = None

    @classmethod
    def get_qsettings(cls):
        if cls._qsettings is None:
            cls._qsettings = QSettings("MediaPlayout", "MediaPlayout")
        return cls._qsettings

    @classmethod
    def get(cls, key, default=None):
        return cls.get_qsettings().value(key, default)

    @classmethod
    def set(cls, key, value):
        cls.get_qsettings().setValue(key, value)

    @classmethod
    def load_stylesheet(cls, app, theme: str = "dark"):
        """Carrega o stylesheet da aplicação (dark ou light)"""
        if theme == "light":
            style_file = "styles_light.qss"
        else:
            style_file = "styles.qss"

        style_path = os.path.join(os.path.dirname(__file__), "..", "ui", style_file)
        if os.path.exists(style_path):
            with open(style_path, "r", encoding="utf-8") as f:
                app.setStyleSheet(f.read())

    @classmethod
    def apply_theme(cls, app, theme_index: int):
        """Aplica tema pelo índice (0=escuro, 1=claro)"""
        theme = "light" if theme_index == 1 else "dark"
        cls.load_stylesheet(app, theme)

    @classmethod
    def is_audio_file(cls, path):
        """Verifica se o arquivo é de áudio"""
        ext = os.path.splitext(path)[1].lower()
        return ext in cls.AUDIO_EXTENSIONS

    @classmethod
    def is_video_file(cls, path):
        """Verifica se o arquivo é de vídeo"""
        ext = os.path.splitext(path)[1].lower()
        return ext in cls.VIDEO_EXTENSIONS

    @classmethod
    def is_media_file(cls, path):
        """Verifica se o arquivo é de mídia"""
        return cls.is_audio_file(path) or cls.is_video_file(path)
