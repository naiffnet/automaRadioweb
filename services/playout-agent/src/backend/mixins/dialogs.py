import traceback

from PyQt6.QtCore import QTimer, pyqtSlot
from PyQt6.QtWidgets import QFileDialog


# Mesmas cores "desk" do Theme.qml (base, painel, botão, hover, borda, texto, texto fraco); destaque = azul nextUp
_DESK = {
    "obsidian": ("#15181C", "#1E2228", "#22272E", "#252A31", "#2E343D", "#E3E6EA", "#AEB5BF"),
    "cyber":    ("#121007", "#1A1808", "#201D0B", "#2A2610", "#3A3412", "#FFC966", "#C9A15A"),
    "nuclear":  ("#0A140C", "#102014", "#132617", "#1E3C23", "#1F3F26", "#DDF5DF", "#8FBF95"),
    "arctic":   ("#F8F9FA", "#FFFFFF", "#F1F3F5", "#E2E7EC", "#CED4DA", "#1C2128", "#5A6470"),
}


def file_dialog_style(theme: str = "obsidian") -> str:
    """Folha de estilo do seletor de arquivos/pastas no padrão visual do app."""
    base, panel, button, hover, border, text, dim = _DESK.get(theme, _DESK["obsidian"])
    accent = "#1F4E8C"
    return f"""
    QFileDialog {{ background: {panel}; color: {text}; font-size: 12px; }}
    QLabel {{ color: {dim}; }}
    QListView, QTreeView, QSidebar {{
        background: {base}; color: {text}; border: 1px solid {border}; border-radius: 4px;
        selection-background-color: {accent}; selection-color: #FFFFFF; outline: 0;
    }}
    QTreeView::item, QListView::item {{ padding: 3px 2px; }}
    QTreeView::item:hover, QListView::item:hover {{ background: {hover}; }}
    QTreeView::item:selected, QListView::item:selected {{ background: {accent}; color: #FFFFFF; }}
    QHeaderView {{ background: {button}; border: none; }}
    QHeaderView::section {{
        background: {button}; color: {dim}; border: none; border-right: 1px solid {border};
        border-bottom: 1px solid {border}; padding: 5px 8px; font-weight: bold;
    }}
    QLineEdit, QComboBox {{
        background: {base}; color: {text}; border: 1px solid {border}; border-radius: 3px;
        padding: 4px 8px; min-height: 20px; selection-background-color: {accent};
    }}
    QLineEdit:focus, QComboBox:focus {{ border-color: {accent}; }}
    QComboBox QAbstractItemView {{ background: {panel}; color: {text}; border: 1px solid {border};
        selection-background-color: {accent}; selection-color: #FFFFFF; }}
    QPushButton {{
        background: {button}; color: {text}; border: 1px solid {border}; border-radius: 3px;
        padding: 6px 18px; min-width: 70px;
    }}
    QPushButton:hover {{ background: {hover}; }}
    QPushButton:default {{ background: {accent}; border-color: {accent}; color: #FFFFFF; font-weight: bold; }}
    QPushButton:disabled {{ color: {dim}; }}
    QToolButton {{ background: {button}; border: 1px solid {border}; border-radius: 3px; padding: 3px; }}
    QToolButton:hover {{ background: {hover}; }}
    QScrollBar:vertical, QScrollBar:horizontal {{ background: {base}; border: none; width: 10px; height: 10px; }}
    QScrollBar::handle {{ background: {border}; border-radius: 4px; min-height: 24px; min-width: 24px; }}
    QScrollBar::handle:hover {{ background: {dim}; }}
    QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
    QSplitter::handle {{ background: {panel}; }}
    """


class BackendDialogsMixin:
    """Mixin para gerenciar diálogos de arquivos nativos via Python.
    
    IMPORTANTE: Usa DontUseNativeDialog porque em apps QML (QQuickWindow),
    o diálogo nativo do Windows não consegue obter o window handle.
    O diálogo Qt embutido funciona sem problemas.
    """

    def _create_dialog(self, title):
        """Cria QFileDialog com configuração padrão para apps QML, no visual do app (tema atual)."""
        dlg = QFileDialog(None, title)
        dlg.setOption(QFileDialog.Option.DontUseNativeDialog, True)
        dlg.setLabelText(QFileDialog.DialogLabel.LookIn, "Local:")
        dlg.setLabelText(QFileDialog.DialogLabel.FileType, "Tipo:")
        dlg.setLabelText(QFileDialog.DialogLabel.Reject, "Cancelar")
        dlg.resize(860, 540)
        theme = self.settings_service.get("themeName", "obsidian") if hasattr(self, "settings_service") else "obsidian"
        dlg.setStyleSheet(file_dialog_style(theme))
        return dlg

    # ─────────────────────────────────────────────────────────────────
    # PLAYLIST
    # ─────────────────────────────────────────────────────────────────

    @pyqtSlot()
    def openAddFilesDialog(self):
        """Abre selecionar múltiplos arquivos."""
        def _show():
            try:
                dlg = self._create_dialog("Adicionar Músicas")
                dlg.setFileMode(QFileDialog.FileMode.ExistingFiles)
                dlg.setNameFilter("Áudio (*.mp3 *.wav *.ogg *.flac *.m4a);;Todos os arquivos (*)")

                def _on_accept():
                    files = dlg.selectedFiles()
                    if files:
                        print(f"[Backend] Arquivos selecionados: {len(files)}")
                        for fp in files:
                            self.addToPlaylist(fp)
                        if hasattr(self, 'playlistChanged'):
                            self.playlistChanged.emit()

                dlg.accepted.connect(_on_accept)
                dlg.open()
                self._active_dialog = dlg
            except Exception as e:
                print(f"[Backend] ERRO ao abrir diálogo de arquivos: {e}")
                traceback.print_exc()
        QTimer.singleShot(0, _show)

    @pyqtSlot()
    def openFolderDialog(self):
        """Abre selecionar pasta."""
        def _show():
            try:
                dlg = self._create_dialog("Selecionar Pasta")
                dlg.setFileMode(QFileDialog.FileMode.Directory)
                dlg.setOption(QFileDialog.Option.ShowDirsOnly, True)

                def _on_accept():
                    dirs = dlg.selectedFiles()
                    if dirs:
                        folder = dirs[0]
                        print(f"[Backend] Pasta selecionada: {folder}")
                        self.addFolderToPlaylist(folder, "random")
                        if hasattr(self, 'playlistChanged'):
                            self.playlistChanged.emit()

                dlg.accepted.connect(_on_accept)
                dlg.open()
                self._active_dialog = dlg
            except Exception as e:
                print(f"[Backend] ERRO ao abrir diálogo de pasta: {e}")
                traceback.print_exc()
        QTimer.singleShot(0, _show)

    @pyqtSlot()
    def openLoadPlaylistDialog(self):
        """Abre carregar playlist."""
        def _show():
            try:
                dlg = self._create_dialog("Carregar Playlist")
                dlg.setFileMode(QFileDialog.FileMode.ExistingFile)
                dlg.setNameFilter("Playlist MediaPlayout (*.mpl);;Todos os arquivos (*)")

                def _on_accept():
                    files = dlg.selectedFiles()
                    if files:
                        fp = files[0]
                        print(f"[Backend] Carregando playlist: {fp}")
                        self.loadPlaylistFromFile(fp)
                        if hasattr(self, 'playlistChanged'):
                            self.playlistChanged.emit()

                dlg.accepted.connect(_on_accept)
                dlg.open()
                self._active_dialog = dlg
            except Exception as e:
                print(f"[Backend] ERRO ao abrir diálogo de carregar playlist: {e}")
                traceback.print_exc()
        QTimer.singleShot(0, _show)

    @pyqtSlot()
    def openSavePlaylistDialog(self):
        """Abre salvar playlist."""
        def _show():
            try:
                dlg = self._create_dialog("Salvar Playlist")
                dlg.setAcceptMode(QFileDialog.AcceptMode.AcceptSave)
                dlg.setNameFilter("Playlist MediaPlayout (*.mpl)")
                dlg.setDefaultSuffix("mpl")

                def _on_accept():
                    files = dlg.selectedFiles()
                    if files:
                        fp = files[0]
                        if not fp.endswith(".mpl"):
                            fp += ".mpl"
                        print(f"[Backend] Salvando playlist em: {fp}")
                        self.savePlaylistToFile(fp)

                dlg.accepted.connect(_on_accept)
                dlg.open()
                self._active_dialog = dlg
            except Exception as e:
                print(f"[Backend] ERRO ao abrir diálogo de salvar playlist: {e}")
                traceback.print_exc()
        QTimer.singleShot(0, _show)

    # ─────────────────────────────────────────────────────────────────
    # SLOTS / CARTUCHEIRA
    # ─────────────────────────────────────────────────────────────────

    @pyqtSlot(int)
    def openSlotFileDialog(self, slot_index):
        """Abre selecionar arquivo para slot específico."""
        def _show():
            try:
                dlg = self._create_dialog(f"Selecionar Arquivo para Slot {slot_index + 1}")
                dlg.setFileMode(QFileDialog.FileMode.ExistingFile)
                dlg.setNameFilter("Áudio (*.mp3 *.wav *.ogg *.flac *.m4a);;Todos os arquivos (*)")

                def _on_accept():
                    files = dlg.selectedFiles()
                    if files:
                        fp = files[0]
                        print(f"[Backend] Slot {slot_index} selecionado: {fp}")
                        self.loadSlot(slot_index, fp)
                        if hasattr(self, 'cartridgeChanged'):
                            self.cartridgeChanged.emit()

                dlg.accepted.connect(_on_accept)
                dlg.open()
                self._active_dialog = dlg
            except Exception as e:
                print(f"[Backend] ERRO ao abrir diálogo de slot: {e}")
                traceback.print_exc()
        QTimer.singleShot(0, _show)

    # ─────────────────────────────────────────────────────────────────
    # EVENTOS / CONFIGURAÇÕES
    # ─────────────────────────────────────────────────────────────────

    @pyqtSlot()
    def openEventFileDialog(self):
        """Abre selecionar arquivo para evento agendado."""
        def _show():
            try:
                dlg = self._create_dialog("Selecionar Arquivo")
                dlg.setFileMode(QFileDialog.FileMode.ExistingFile)
                dlg.setNameFilter("Áudio (*.mp3 *.wav *.ogg *.flac *.m4a);;Todos os arquivos (*)")

                def _on_accept():
                    files = dlg.selectedFiles()
                    if files:
                        fp = files[0]
                        print(f"[Backend] Arquivo de evento selecionado: {fp}")
                        if hasattr(self, 'eventFileSelected'):
                            self.eventFileSelected.emit(fp)

                dlg.accepted.connect(_on_accept)
                dlg.open()
                self._active_dialog = dlg
            except Exception as e:
                print(f"[Backend] ERRO ao abrir diálogo de evento: {e}")
                traceback.print_exc()
        QTimer.singleShot(0, _show)

    @pyqtSlot()
    def openLogoDialog(self):
        """Abre selecionar imagem de logo da estação."""
        def _show():
            try:
                dlg = self._create_dialog("Selecionar Logo")
                dlg.setFileMode(QFileDialog.FileMode.ExistingFile)
                dlg.setNameFilter("Imagens (*.png *.jpg *.jpeg *.svg);;Todos os arquivos (*)")

                def _on_accept():
                    files = dlg.selectedFiles()
                    if files:
                        fp = files[0]
                        print(f"[Backend] Logo selecionado: {fp}")
                        if hasattr(self, 'logoFileSelected'):
                            self.logoFileSelected.emit(fp)

                dlg.accepted.connect(_on_accept)
                dlg.open()
                self._active_dialog = dlg
            except Exception as e:
                print(f"[Backend] ERRO ao abrir diálogo de logo: {e}")
                traceback.print_exc()
        QTimer.singleShot(0, _show)

    @pyqtSlot()
    def openMasterFolderDialog(self):
        """Abre selecionar pasta mestra do explorador."""
        def _show():
            try:
                dlg = self._create_dialog("Selecionar Pasta Mestra")
                dlg.setFileMode(QFileDialog.FileMode.Directory)
                dlg.setOption(QFileDialog.Option.ShowDirsOnly, True)

                def _on_accept():
                    dirs = dlg.selectedFiles()
                    if dirs:
                        folder = dirs[0]
                        print(f"[Backend] Pasta mestra selecionada: {folder}")
                        if hasattr(self, 'updateSettings'):
                            self.updateSettings({"masterFolder": folder})
                        if hasattr(self, 'masterFolderSelected'):
                            self.masterFolderSelected.emit(folder)

                dlg.accepted.connect(_on_accept)
                dlg.open()
                self._active_dialog = dlg
            except Exception as e:
                print(f"[Backend] ERRO ao abrir diálogo de pasta mestra: {e}")
                traceback.print_exc()
        QTimer.singleShot(0, _show)

    @pyqtSlot()
    def openVinhetaFileDialog(self):
        """Abre selecionar arquivo para vinheta."""
        def _show():
            try:
                dlg = self._create_dialog("Selecionar Arquivo de Vinheta")
                dlg.setFileMode(QFileDialog.FileMode.ExistingFile)
                dlg.setNameFilter("Áudio (*.mp3 *.wav *.ogg *.flac *.m4a);;Todos os arquivos (*)")

                def _on_accept():
                    files = dlg.selectedFiles()
                    if files:
                        fp = files[0]
                        print(f"[Backend] Vinheta selecionada: {fp}")
                        self.updateSettings({"vinhetasPath": fp})

                dlg.accepted.connect(_on_accept)
                dlg.open()
                self._active_dialog = dlg
            except Exception as e:
                print(f"[Backend] ERRO ao selecionar arquivo de vinheta: {e}")
        QTimer.singleShot(0, _show)

    @pyqtSlot()
    def openVinhetaFolderDialog(self):
        """Abre selecionar pasta para vinheta."""
        def _show():
            try:
                dlg = self._create_dialog("Selecionar Pasta de Vinhetas")
                dlg.setFileMode(QFileDialog.FileMode.Directory)
                dlg.setOption(QFileDialog.Option.ShowDirsOnly, True)

                def _on_accept():
                    dirs = dlg.selectedFiles()
                    if dirs:
                        folder = dirs[0]
                        print(f"[Backend] Pasta de vinhetas selecionada: {folder}")
                        self.updateSettings({"vinhetasPath": folder})

                dlg.accepted.connect(_on_accept)
                dlg.open()
                self._active_dialog = dlg
            except Exception as e:
                print(f"[Backend] ERRO ao selecionar pasta de vinhetas: {e}")
        QTimer.singleShot(0, _show)

    @pyqtSlot(str, bool)
    def pickSettingPath(self, key, folder):
        """Janela de composição: escolhe arquivo (ou pasta) de áudio e grava na chave dada."""
        def _show():
            try:
                dlg = self._create_dialog("Selecionar pasta" if folder else "Selecionar áudio")
                if folder:
                    dlg.setFileMode(QFileDialog.FileMode.Directory)
                    dlg.setOption(QFileDialog.Option.ShowDirsOnly, True)
                else:
                    dlg.setFileMode(QFileDialog.FileMode.ExistingFile)
                    dlg.setNameFilter("Áudio (*.mp3 *.wav *.ogg *.flac *.m4a);;Todos os arquivos (*)")
                dlg.accepted.connect(lambda: dlg.selectedFiles() and self.updateSettings({key: dlg.selectedFiles()[0]}))
                # Ouvir antes de escolher: toca o arquivo marcado (ou um sorteado da pasta) na pré-escuta
                from PyQt6.QtWidgets import QPushButton
                btn = QPushButton("▶  Ouvir o selecionado", dlg)
                btn.clicked.connect(lambda: dlg.selectedFiles() and self.previewPath(dlg.selectedFiles()[0]))
                lay = dlg.layout()
                if lay is not None:
                    lay.addWidget(btn, lay.rowCount(), 0, 1, -1)
                dlg.finished.connect(lambda _r: self.stopPrelisten())
                dlg.open()
                self._active_dialog = dlg
            except Exception as e:
                print(f"[Backend] ERRO ao escolher caminho para {key}: {e}")
        QTimer.singleShot(0, _show)

    @pyqtSlot(str)
    def previewComposition(self, prefix):
        """Ouvir a locução composta na pré-escuta."""
        self.ai_service.preview_composition(prefix)

    @pyqtSlot(str, float)
    def previewVoice(self, voice, speed):
        self.ai_service.preview_voice(voice, speed)

    @pyqtSlot(result=bool)
    def isPreviewBusy(self):
        return bool(self.ai_service._preview_busy)

    @pyqtSlot(str)
    def previewPath(self, path):
        """Pré-escuta de um arquivo, ou de um sorteado da pasta (vinhetas/fundos)."""
        from src.audio.composer import _pick
        f = _pick(path)
        if f:
            self.playPrelisten(f)

    @pyqtSlot()
    def openCarimboFileDialog(self):
        """Abre selecionar arquivo para carimbo."""
        def _show():
            try:
                dlg = self._create_dialog("Selecionar Arquivo de Carimbo")
                dlg.setFileMode(QFileDialog.FileMode.ExistingFile)
                dlg.setNameFilter("Áudio (*.mp3 *.wav *.ogg *.flac *.m4a);;Todos os arquivos (*)")

                def _on_accept():
                    files = dlg.selectedFiles()
                    if files:
                        fp = files[0]
                        print(f"[Backend] Carimbo selecionado: {fp}")
                        self.updateSettings({"carimbosPath": fp})

                dlg.accepted.connect(_on_accept)
                dlg.open()
                self._active_dialog = dlg
            except Exception as e:
                print(f"[Backend] ERRO ao selecionar arquivo de carimbo: {e}")
        QTimer.singleShot(0, _show)

    @pyqtSlot()
    def openCarimboFolderDialog(self):
        """Abre selecionar pasta para carimbo."""
        def _show():
            try:
                dlg = self._create_dialog("Selecionar Pasta de Carimbos")
                dlg.setFileMode(QFileDialog.FileMode.Directory)
                dlg.setOption(QFileDialog.Option.ShowDirsOnly, True)

                def _on_accept():
                    dirs = dlg.selectedFiles()
                    if dirs:
                        folder = dirs[0]
                        print(f"[Backend] Pasta de carimbos selecionada: {folder}")
                        self.updateSettings({"carimbosPath": folder})

                dlg.accepted.connect(_on_accept)
                dlg.open()
                self._active_dialog = dlg
            except Exception as e:
                print(f"[Backend] ERRO ao selecionar pasta de carimbos: {e}")
        QTimer.singleShot(0, _show)
