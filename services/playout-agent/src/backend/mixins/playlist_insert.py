"""Inserções da barra "Inserir" da playlist (layout Pro 2, UI-3).

- arquivo numa posição, com categoria (música, comercial, vinheta...);
- texto falado: a voz é gerada fora da thread da tela e o item só entra na
  lista se a síntese der certo (nada falso no ar).
"""

import os
import threading

from PyQt6.QtCore import QTimer, pyqtSignal, pyqtSlot

from src.utils.audio_utils import safe_log

AUDIO_EXTENSIONS = (".mp3", ".wav", ".ogg", ".flac", ".m4a")
CATEGORIES = ("musica", "vinheta", "comercial", "noticias", "locucao", "carimbo")
MAX_SPOKEN_TEXT = 2000


def clamp_insert_index(index, length):
    """Posição válida para inserir: fora do intervalo vai para o fim."""
    try:
        index = int(index)
    except (TypeError, ValueError):
        return length
    return index if 0 <= index <= length else length


def spoken_title(text):
    clean = " ".join(str(text or "").split())
    return "Texto falado: " + (clean[:40] + "…" if len(clean) > 40 else clean)


class BackendPlaylistInsertMixin:
    spokenTextFinished = pyqtSignal(bool, str)   # ok, mensagem para o operador

    @pyqtSlot(str, str, int, result=bool)
    def insertFileAt(self, path, category, index):
        path = str(path or "")
        if not (os.path.isfile(path) and path.lower().endswith(AUDIO_EXTENSIONS)):
            return False
        category = category if category in CATEGORIES else "musica"
        pos = clamp_insert_index(index, len(self.playlist.items))
        self.playlist.add(path, category=category, index=pos)
        return True

    @pyqtSlot(str, bool, int, result=bool)
    def dropItemToPlaylist(self, path, is_folder, index=-1):
        """Insere item arrastado (Arquivos, Biblioteca ou Explorer): pasta→aleatória, áudio→música."""
        from urllib.parse import unquote

        raw = unquote(str(path or "").strip())
        if raw.startswith("file:///"):
            raw = raw[8:]
        elif raw.startswith("file://"):
            raw = raw[7:]
        if not raw:
            return False

        clean = os.path.normpath(raw).replace("\\", "/")
        pos = clamp_insert_index(index, len(self.playlist.items)) if index >= 0 else None

        if is_folder or os.path.isdir(clean):
            if not os.path.isdir(clean):
                return False
            self.playlist.add(clean, item_type="random_folder", category="musica", index=pos)
            return True

        if os.path.isfile(clean) and clean.lower().endswith(AUDIO_EXTENSIONS):
            self.playlist.add(clean, item_type="file", category="musica", index=pos)
            return True

        return False

    @pyqtSlot(str, int)
    def openInsertFileDialog(self, category, index):
        titles = {"comercial": "Inserir comercial", "vinheta": "Inserir vinheta", "musica": "Inserir música"}

        def _show():
            try:
                from PyQt6.QtWidgets import QFileDialog
                dlg = self._create_dialog(titles.get(category, "Inserir arquivo"))
                dlg.setFileMode(QFileDialog.FileMode.ExistingFiles)
                dlg.setNameFilter("Áudio (*.mp3 *.wav *.ogg *.flac *.m4a)")

                def _on_accept():
                    pos = index
                    for fp in dlg.selectedFiles():
                        if self.insertFileAt(fp, category, pos):
                            pos = clamp_insert_index(pos, len(self.playlist.items)) + 1

                dlg.accepted.connect(_on_accept)
                dlg.open()
                self._active_dialog = dlg
            except Exception as exc:
                safe_log(f"[Inserir] Erro ao abrir diálogo: {exc}")
        QTimer.singleShot(0, _show)

    @pyqtSlot(str, int, result=bool)
    def insertSpokenText(self, text, index):
        """Gera a voz do texto em segundo plano e insere o áudio na posição pedida."""
        text = str(text or "").strip()
        if not text:
            self.spokenTextFinished.emit(False, "Digite o texto a ser falado.")
            return False
        if len(text) > MAX_SPOKEN_TEXT:
            self.spokenTextFinished.emit(False, f"Texto longo demais (máximo {MAX_SPOKEN_TEXT} caracteres).")
            return False

        def work():
            path = ""
            try:
                path = self.voice_engine.synthesizeSync(text, "locutor1", "custom", False, 0.0, 0.0) or ""
            except Exception as exc:
                safe_log(f"[Inserir] Falha ao gerar voz: {exc}")
                path = ""

            def done():
                if path and os.path.isfile(path):
                    pos = clamp_insert_index(index, len(self.playlist.items))
                    self.playlist.add(path, title=spoken_title(text), category="locucao", index=pos)
                    self.spokenTextFinished.emit(True, "Texto falado inserido na playlist.")
                else:
                    self.spokenTextFinished.emit(False, "Não foi possível gerar a voz. Nada foi inserido.")
            self.run_on_gui_thread(done)

        threading.Thread(target=work, name="insert-spoken-text", daemon=True).start()
        return True
