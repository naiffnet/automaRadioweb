"""
TagsWidget - Exibição de metadados com album art grande e responsivo
"""

import os

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget

from src.utils import extract_album_art, get_metadata


class TagsWidget(QWidget):
    """Widget de metadados com layout responsivo e album art destacado"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()

    def _setup_ui(self):
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMinimumHeight(120)
        self.setStyleSheet("background: #1a1a1a;")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Header
        header = QFrame()
        header.setStyleSheet("background: #252525; border-bottom: 1px solid #333;")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(12, 8, 12, 8)
        title = QLabel("🏷️ Tags / Metadados")
        title.setStyleSheet("color: #0af; font-size: 12px; font-weight: bold;")
        header_layout.addWidget(title)
        header_layout.addStretch()
        layout.addWidget(header)

        # Main Content
        content = QFrame()
        content.setStyleSheet("background: qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #1e1e1e,stop:1 #1a1a1a);")
        content_layout = QHBoxLayout(content)
        content_layout.setContentsMargins(16, 16, 16, 16)
        content_layout.setSpacing(20)

        # Album Art Container
        art_container = QFrame()
        art_container.setStyleSheet("background: transparent;")
        art_layout = QVBoxLayout(art_container)
        art_layout.setContentsMargins(0, 0, 0, 0)
        art_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        self.album_art = QLabel("🎵")
        self.album_art.setFixedSize(120, 120)
        self.album_art.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.album_art.setStyleSheet("""
            background: qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #2a2a2a,stop:1 #1a1a1a);
            border: 3px solid #333;
            border-radius: 10px;
            font-size: 50px;
        """)
        art_layout.addWidget(self.album_art)
        content_layout.addWidget(art_container)

        # Info Container
        info_container = QVBoxLayout()
        info_container.setSpacing(8)

        # Title Row
        self.title_label = QLabel("Nenhuma música selecionada")
        self.title_label.setStyleSheet("color: #ff8800; font-size: 18px; font-weight: bold;")
        self.title_label.setWordWrap(True)
        info_container.addWidget(self.title_label)

        # Artist Row
        self.artist_label = QLabel("Selecione uma música para ver os metadados")
        self.artist_label.setStyleSheet("color: #fff; font-size: 14px;")
        info_container.addWidget(self.artist_label)

        # Separator
        sep = QFrame()
        sep.setFixedHeight(1)
        sep.setStyleSheet("background: #333;")
        info_container.addWidget(sep)

        # Details Grid
        details_grid = QGridLayout()
        details_grid.setSpacing(16)
        details_grid.setContentsMargins(0, 8, 0, 0)

        self.detail_labels = {}
        details_data = [
            ("ÁLBUM", "album", 0, 0),
            ("ANO", "year", 0, 1),
            ("GÊNERO", "genre", 0, 2),
            ("DURAÇÃO", "duration", 0, 3),
        ]

        for label_text, obj_name, row, col in details_data:
            box = QVBoxLayout()
            box.setSpacing(2)

            lbl = QLabel(label_text)
            lbl.setStyleSheet("color: #666; font-size: 9px; font-weight: bold;")
            box.addWidget(lbl)

            if obj_name == "duration":
                style = "color: #00ccff; font-size: 14px; font-weight: bold;"
            elif obj_name == "album":
                style = "color: #ccc; font-size: 12px;"
            else:
                style = "color: #888; font-size: 12px;"

            val = QLabel("---")
            val.setStyleSheet(style)
            val.setObjectName(obj_name)
            self.detail_labels[obj_name] = val
            box.addWidget(val)

            details_grid.addLayout(box, row, col)

        details_grid.setColumnStretch(0, 2)  # Album gets more space
        details_grid.setColumnStretch(1, 1)
        details_grid.setColumnStretch(2, 1)
        details_grid.setColumnStretch(3, 1)

        info_container.addLayout(details_grid)
        info_container.addStretch()

        content_layout.addLayout(info_container, 1)
        layout.addWidget(content, 1)

        # Path Footer
        self.path_label = QLabel("Nenhum arquivo selecionado")
        self.path_label.setStyleSheet("""
            background: #202020;
            color: #0af;
            padding: 8px 16px;
            font-size: 10px;
            border-top: 1px solid #333;
        """)
        layout.addWidget(self.path_label)

    def load_file(self, path: str):
        """Carrega metadados e album art"""
        if not path or not os.path.exists(path):
            self.clear()
            return

        # Usar função centralizada de metadados
        meta = get_metadata(path)

        # Update UI
        self.title_label.setText(meta['title'])
        self.artist_label.setText(meta['artist'] or 'Artista Desconhecido')
        self.detail_labels["album"].setText(meta['album'] if meta['album'] else "Álbum Desconhecido")
        self.detail_labels["year"].setText(str(meta['year'])[:4] if meta['year'] else "----")
        self.detail_labels["genre"].setText(meta['genre'] if meta['genre'] else "---")
        self.detail_labels["duration"].setText(meta['duration_str'])
        self.path_label.setText(path)

        # Album art usando função centralizada
        pixmap = extract_album_art(path, 120)
        if pixmap:
            self.album_art.setPixmap(pixmap)
            self.album_art.setStyleSheet("""
                border: 3px solid #0af;
                border-radius: 10px;
            """)
        else:
            self.album_art.setText("🎵")
            self.album_art.setStyleSheet("""
                background: qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #2a2a2a,stop:1 #1a1a1a);
                border: 3px solid #333;
                border-radius: 10px;
                font-size: 50px;
            """)

    def clear(self):
        self.title_label.setText("Nenhuma música selecionada")
        self.artist_label.setText("Selecione uma música para ver os metadados")
        for key in self.detail_labels:
            self.detail_labels[key].setText("---")
        self.path_label.setText("Nenhum arquivo selecionado")
        self.album_art.setText("🎵")
        self.album_art.setStyleSheet("""
            background: qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #2a2a2a,stop:1 #1a1a1a);
            border: 3px solid #333;
            border-radius: 10px;
            font-size: 50px;
        """)
