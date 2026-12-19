"""
ThemeManager - Sistema centralizado de temas para o MediaPlayout
"""

import os

# Temas disponíveis
DARK_THEME = {
    'name': 'dark',
    'background': '#1a1a1a',
    'surface': '#1e1e1e',
    'surface_light': '#252525',
    'surface_hover': '#2a2a2a',
    'border': '#333333',
    'border_light': '#444444',
    'text': '#cccccc',
    'text_secondary': '#888888',
    'text_dim': '#666666',
    'text_bright': '#ffffff',
    'primary': '#0078d4',
    'accent': '#00aaff',
    'success': '#00aa00',
    'warning': '#ffc107',
    'danger': '#c42b1c',
    'orange': '#ff6b00',
}

LIGHT_THEME = {
    'name': 'light',
    'background': '#F3F3F3',
    'surface': '#FFFFFF',
    'surface_light': '#F8F8F8',
    'surface_hover': '#F0F0F0',
    'border': '#E5E5E5',
    'border_light': '#D0D0D0',
    'text': '#1A1A1A',
    'text_secondary': '#666666',
    'text_dim': '#999999',
    'text_bright': '#000000',
    'primary': '#0078d4',
    'accent': '#0078d4',
    'success': '#107C10',
    'warning': '#CA5010',
    'danger': '#D13438',
    'orange': '#FF6B00',
}


class ThemeManager:
    """Gerenciador de temas da aplicação (singleton simples)"""

    _current_theme = DARK_THEME

    @classmethod
    def get(cls, key: str) -> str:
        """Obtém cor do tema atual"""
        return cls._current_theme.get(key, '#ff00ff')

    @classmethod
    def is_dark(cls) -> bool:
        """Verifica se tema atual é escuro"""
        return cls._current_theme['name'] == 'dark'

    @classmethod
    def set_theme(cls, theme_name: str):
        """Define o tema (dark ou light)"""
        if theme_name == 'light':
            cls._current_theme = LIGHT_THEME
        else:
            cls._current_theme = DARK_THEME

        cls._apply_stylesheet()

    @classmethod
    def set_theme_index(cls, index: int):
        """Define tema pelo índice (0=escuro, 1=claro)"""
        cls.set_theme('light' if index == 1 else 'dark')

    @classmethod
    def _apply_stylesheet(cls):
        """Aplica stylesheet global baseado no tema"""
        try:
            from PyQt6.QtWidgets import QApplication
            app = QApplication.instance()
            if not app:
                return

            style_file = "styles_light.qss" if cls._current_theme['name'] == 'light' else "styles.qss"
            style_path = os.path.join(os.path.dirname(__file__), "..", "ui", style_file)

            if os.path.exists(style_path):
                with open(style_path, "r", encoding="utf-8") as f:
                    app.setStyleSheet(f.read())
        except ImportError:
            pass


# Alias para uso simplificado
theme = ThemeManager
