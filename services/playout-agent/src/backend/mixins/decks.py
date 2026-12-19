"""Dados dos decks da tela de operação (layout Pro 2, UI-2).

Deck 1 = item no ar, Deck 2 = próximo item, Sobreposição = arquivo tocado por
cima da música pelo player de overlay. A tela só mostra o que o sistema sabe:
duração, intro e ponto de mix ficam 0 quando não houver análise (a tela mostra "—").
"""

import os

from PyQt6.QtCore import QTimer, pyqtProperty, pyqtSignal, pyqtSlot

from src.utils.audio_utils import safe_log

TYPE_LABELS = {
    "musica": "Música",
    "vinheta": "Vinheta",
    "vinhetas": "Vinheta",
    "carimbo": "Vinheta",
    "comercial": "Comercial",
    "noticias": "Notícia",
    "noticia": "Notícia",
    "locucao": "Locução",
}

AI_TITLES = {
    "weather": "Previsão do tempo",
    "news": "Giro de notícias",
    "history": "Fato histórico",
    "whatsapp": "Mensagem do ouvinte",
}

AUDIO_EXTENSIONS = (".mp3", ".wav", ".ogg", ".flac", ".m4a")


def empty_deck_info(index=-1):
    return {"valid": False, "index": index, "title": "", "artist": "", "type": "", "typeLabel": "",
            "path": "", "durationMs": 0, "cueInMs": 0, "introMs": 0, "segueMs": 0, "lufs": None,
            "rating": 0, "fixedTime": "", "timingMode": "", "canEditCues": False, "canPrelisten": False,
            "coverUrl": "", "sourceFolder": "", "startMs": 0, "preparing": False}


def valid_start_ms(ms, duration_ms):
    """Início escolhido na onda: 0 limpa; precisa ficar antes do fim (com 1 s de folga)."""
    try:
        ms = int(ms)
    except (TypeError, ValueError):
        return None
    if ms < 0:
        return None
    if ms == 0:
        return 0
    if duration_ms and ms > int(duration_ms) - 1000:
        return None
    return ms


def carimbo_title(path):
    return os.path.splitext(os.path.basename(str(path or "")))[0] or "Carimbo"


PREPARING_TEXT = "Gerando a voz… a faixa anterior segue tocando"


def build_deck_info(index, item, meta=None, analysis=None, rating=0, fixed=None, cover_url="", resolved_path="",
                    preparing=False):
    """Monta o que um deck mostra a partir de um item da playlist.

    ``meta``: tags do arquivo (title/artist/duration em segundos);
    ``analysis``: cues do índice (cue_in_ms/intro_ms/segue_ms/lufs) ou None;
    ``fixed``: (modo, "HH:MM:SS") quando o item tem horário fixo;
    ``cover_url``: URL ``file:///...`` da capa extraída da faixa (ou vazio);
    ``resolved_path``: caminho da música sorteada quando o item é pasta aleatória/ranking;
    ``preparing``: a voz deste item de IA ainda está sendo gerada (o que toca é a faixa anterior).
    """
    if not item:
        return empty_deck_info(index)
    info = empty_deck_info(index)
    meta = meta or {}
    kind = item.get("type", "file")
    path = item.get("path", "") or ""
    category = str(item.get("category", "musica") or "musica").lower()
    info.update(valid=True, path=path, type=category,
                typeLabel=TYPE_LABELS.get(category, category.capitalize()))

    if kind == "ai_task":
        task = path.split("://", 1)[1] if "://" in path else ""
        info.update(title=item.get("title") or AI_TITLES.get(task, "Tarefa de IA"),
                    artist=PREPARING_TEXT if preparing else "Voz gerada",
                    type="locucao", typeLabel="Locução IA", preparing=bool(preparing))
    elif kind in ("random_folder", "ranking_slot"):
        effective = resolved_path or item.get("resolved_path") or ""
        if effective:
            info.update(
                path=effective,
                title=meta.get("title") or os.path.splitext(os.path.basename(effective))[0],
                artist=meta.get("artist") or "",
                sourceFolder=item.get("title") or "",
                durationMs=max(0, int(float(meta.get("duration") or 0) * 1000)),
                rating=int(rating or 0),
                coverUrl=cover_url or "",
                canEditCues=True,
                canPrelisten=True,
            )
            if analysis:
                info.update(cueInMs=int(analysis.get("cue_in_ms") or 0),
                            introMs=int(analysis.get("intro_ms") or 0),
                            segueMs=int(analysis.get("segue_ms") or 0),
                            lufs=analysis.get("lufs"))
        else:
            info.update(title=item.get("title") or "", artist="Escolhido na hora de tocar")
    else:
        info.update(title=meta.get("title") or item.get("title") or os.path.splitext(os.path.basename(path))[0],
                    artist=meta.get("artist") or "",
                    durationMs=max(0, int(float(meta.get("duration") or 0) * 1000)),
                    rating=int(rating or 0),
                    coverUrl=cover_url or "",
                    canEditCues=bool(path), canPrelisten=bool(path))
        if analysis:
            info.update(cueInMs=int(analysis.get("cue_in_ms") or 0),
                        introMs=int(analysis.get("intro_ms") or 0),
                        segueMs=int(analysis.get("segue_ms") or 0),
                        lufs=analysis.get("lufs"))
    if fixed:
        info.update(timingMode=fixed[0], fixedTime=fixed[1])
    try:
        info["startMs"] = max(0, int(item.get("startOffsetMs") or 0))
    except (TypeError, ValueError):
        info["startMs"] = 0
    return info


class BackendDecksMixin:
    """Slots que a tela de decks usa (próximo índice, dados do deck e sobreposição)."""

    overlayDeckChanged = pyqtSignal()
    deckWaveformReady = pyqtSignal(str, list)   # caminho, picos 0..1
    carimboStarted = pyqtSignal(str)            # título do carimbo que entrou no ar

    WAVE_POINTS = 160
    WAVE_CACHE_SIZE = 24

    # ── Onda dos decks: calculada fora da thread da tela e guardada em cache ──
    @pyqtSlot(str)
    def requestDeckWaveform(self, path):
        import threading
        path = str(path or "")
        if not path or not os.path.isfile(path):
            return
        cache = self.__dict__.setdefault("_deck_wave_cache", {})
        if path in cache:
            peaks = cache[path]
            QTimer.singleShot(0, lambda: self.deckWaveformReady.emit(path, peaks))
            return
        pending = self.__dict__.setdefault("_deck_wave_pending", set())
        if path in pending:
            return
        pending.add(path)

        def work():
            try:
                from src.audio.analysis import waveform_peaks
                peaks = waveform_peaks(path, self.WAVE_POINTS) or []
            except Exception as exc:
                safe_log(f"[Decks] Sem onda de {path}: {exc}")
                peaks = []

            def done():
                pending.discard(path)
                if peaks:
                    if len(cache) >= self.WAVE_CACHE_SIZE:
                        cache.pop(next(iter(cache)))
                    cache[path] = peaks
                self.deckWaveformReady.emit(path, peaks)
            self.run_on_gui_thread(done)

        threading.Thread(target=work, name="deck-waveform", daemon=True).start()

    # ── Início escolhido pelo operador na onda do próximo item ──
    @pyqtSlot(int, int, result=bool)
    def setItemStartMs(self, index, ms):
        items = getattr(self.playlist, "items", [])
        if not (0 <= index < len(items)) or not isinstance(items[index], dict):
            return False
        item = items[index]
        if item.get("type", "file") == "ai_task":
            return False
        duration = 0
        path = item.get("resolved_path") or item.get("path") or ""
        if path and os.path.isfile(path):
            try:
                from src.utils import get_metadata
                duration = int(float((get_metadata(path) or {}).get("duration") or 0) * 1000)
            except Exception:
                duration = 0
        ms = valid_start_ms(ms, duration)
        if ms is None:
            return False
        if ms == 0:
            item.pop("startOffsetMs", None)
        else:
            item["startOffsetMs"] = ms
        return True

    @pyqtSlot(result=int)
    def getNextIndex(self):
        try:
            return int(self.playlist.get_next_index())
        except Exception:
            return -1

    @pyqtSlot(int, result="QVariant")
    def getDeckInfo(self, index):
        items = getattr(self.playlist, "items", [])
        if not (0 <= index < len(items)):
            return empty_deck_info(index)
        item = items[index]
        kind = item.get("type", "file")
        effective_path = ""
        if kind == "file" and item.get("path"):
            effective_path = item["path"]
        elif kind in ("random_folder", "ranking_slot"):
            is_current = index == getattr(self.playlist, "current_index", -1)
            # Próxima da pasta já sorteada (e medida) pela preparação de volume
            pre = "" if is_current else (item.get("prepicked_path") or "")
            effective_path = pre if pre and os.path.isfile(pre) else (item.get("resolved_path", "") or "")
            if not effective_path and is_current:
                cur_p = getattr(self, "currentTrackPath", "") or ""
                if cur_p and os.path.isfile(cur_p):
                    effective_path = cur_p

        meta, analysis, rating, cover_url = {}, None, 0, ""
        if effective_path:
            try:
                from src.utils import get_metadata
                meta = get_metadata(effective_path) or {}
            except Exception as exc:
                safe_log(f"[Decks] Sem metadados de {effective_path}: {exc}")
            indexer = getattr(self, "indexer", None)
            if indexer is not None:
                try:
                    analysis = indexer.get_track_analysis(effective_path)
                except Exception:
                    analysis = None
            try:
                rating = self.getRating(effective_path)
            except Exception:
                rating = 0
            try:
                cover_path = self.playlist.get_cover_path(effective_path) if hasattr(self.playlist, "get_cover_path") else ""
                if cover_path and os.path.isfile(cover_path):
                    from PyQt6.QtCore import QUrl
                    cover_url = QUrl.fromLocalFile(cover_path).toString()
            except Exception:
                cover_url = ""
        fixed = None
        try:
            from src.agent.fixed_time import fixed_time_of, format_hhmmss
            ft = fixed_time_of(item)
            if ft:
                fixed = (ft[0], format_hhmmss(ft[1]))
        except Exception:
            fixed = None
        preparing = False
        if kind == "ai_task":
            ai = getattr(self, "ai_service", None)
            try:
                preparing = ai is not None and ai.preparing_index() == index
            except Exception:
                preparing = False
        return build_deck_info(
            index, item, meta, analysis, rating, fixed,
            cover_url=cover_url,
            resolved_path=effective_path if kind in ("random_folder", "ranking_slot") else "",
            preparing=preparing,
        )

    # ── Sobreposição: arquivo escolhido pelo operador, tocado por cima da música ──
    @pyqtProperty(str, notify=overlayDeckChanged)
    def overlayDeckPath(self):
        return getattr(self, "_overlay_deck_path", "")

    @pyqtSlot(str, result=bool)
    def setOverlayDeckPath(self, path):
        path = str(path or "")
        if path and not (os.path.isfile(path) and path.lower().endswith(AUDIO_EXTENSIONS)):
            return False
        self._overlay_deck_path = path
        self.overlayDeckChanged.emit()
        return True

    @pyqtSlot(result=bool)
    def playOverlayDeck(self):
        path = getattr(self, "_overlay_deck_path", "")
        if not path or not os.path.isfile(path):
            return False
        self.playOverlayFile(path)
        return True

    @pyqtSlot()
    def openOverlayDeckDialog(self):
        def _show():
            try:
                from PyQt6.QtWidgets import QFileDialog
                dlg = self._create_dialog("Arquivo para tocar por cima da música")
                dlg.setFileMode(QFileDialog.FileMode.ExistingFile)
                dlg.setNameFilter("Áudio (*.mp3 *.wav *.ogg *.flac *.m4a)")

                def _on_accept():
                    files = dlg.selectedFiles()
                    if files:
                        self.setOverlayDeckPath(files[0])

                dlg.accepted.connect(_on_accept)
                dlg.open()
                self._active_dialog = dlg
            except Exception as exc:
                safe_log(f"[Decks] Erro ao abrir diálogo da sobreposição: {exc}")
        QTimer.singleShot(0, _show)
