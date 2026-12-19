"""Mede o volume (LUFS e pico real) das próximas músicas antes de tocarem.

A varredura da biblioteca mede tudo aos poucos, mas a fila não pode esperar
por ela. Aqui as próximas faixas da playlist são medidas em segundo plano:

- arquivo: mede se ainda não tiver medição;
- pasta aleatória: já sorteia a música da vez e mede (o Deck 2 passa a mostrar
  a música de verdade), e ``resolve_path`` usa esse sorteio na hora de tocar;
- faixa que entrou no ar sem medição (fila embaralhada, clique direto): mede
  com ela tocando e ajusta o volume aos poucos (rampa), sem degrau.

A medição é gravada no índice (``media_cache.db``) e vale para as próximas vezes.
"""

import os
import queue
import random
import threading

from PyQt6.QtCore import pyqtSlot

from src.utils.audio_utils import safe_log

PREP_AHEAD = 3                                    # quantos itens à frente medir
LATE_RAMP_MS = 3000                               # rampa quando a medição chega com a música no ar


def is_analyzable(path) -> bool:
    """O decodificador da análise abre este arquivo? (m4a/aac/wma só com FFmpeg instalado)"""
    from src.audio.analysis import analyzable_extensions
    p = str(path or "")
    return bool(p) and "://" not in p and p.lower().endswith(analyzable_extensions())


def loudness_gain_db(analysis, settings) -> float:
    """Ganho da faixa: leva ao alvo (LUFS) sem passar do teto de pico real."""
    from src.audio.analysis import playback_gain_db
    if not analysis or not settings.get("loudnessNormalization", True):
        return 0.0
    return playback_gain_db(analysis.get("lufs"), analysis.get("true_peak_dbtp") or float("-inf"),
                            float(settings.get("loudnessTarget", -14.0)),
                            float(settings.get("truePeakCeiling", -1.0)))


def upcoming_indices(current, count, ahead=PREP_AHEAD):
    """Próximos índices na ordem da playlist (sem o item atual)."""
    if count <= 0:
        return []
    start = current if current >= 0 else -1
    out = []
    for step in range(1, ahead + 1):
        idx = (start + step) % count
        if idx != current and idx not in out:
            out.append(idx)
    return out


class BackendLoudnessPrepMixin:
    """Fila de medição em segundo plano para as próximas faixas."""

    # ── Medição (roda na thread de medição) ─────────────────────────────────
    def _stored_analysis(self, path):
        memo = self.__dict__.setdefault("_loudness_memo", {})
        if path in memo:
            return memo[path]
        indexer = getattr(self, "indexer", None)
        if indexer is not None:
            try:
                found = indexer.get_track_analysis(path)
            except Exception:
                found = None
            if found:
                return found
        return None

    def _measure(self, path):
        """Medição guardada ou nova; None quando o arquivo não pode ser lido."""
        found = self._stored_analysis(path)
        if found:
            return found
        if not is_analyzable(path) or not os.path.isfile(path):
            return None
        from src.audio.analysis import analyze_file
        try:
            result = analyze_file(path)
        except Exception as exc:
            safe_log(f"[Loudness] Falha ao medir {os.path.basename(path)}: {exc}")
            result = None
        if not result:
            return None
        analysis = {"lufs": result["lufs"], "true_peak_dbtp": result["true_peak_dbtp"],
                    "cue_in_ms": result["cue_in_ms"], "segue_ms": result["segue_ms"],
                    "intro_ms": result["intro_ms"]}
        self.__dict__.setdefault("_loudness_memo", {})[path] = analysis
        indexer = getattr(self, "indexer", None)
        if indexer is not None and hasattr(indexer, "save_analysis"):
            indexer.save_analysis(path, result)
        safe_log(f"[Loudness] {os.path.basename(path)}: {result['lufs']} LUFS, pico {result['true_peak_dbtp']} dBTP")
        return analysis

    def _loudness_worker(self):
        jobs = self._loudness_jobs
        while True:
            job = jobs.get()
            if job is None:
                return
            key = job[1] if job[0] != "pick" else ("pick", id(job[1]))
            try:
                self._run_loudness_job(job)
            except Exception as exc:
                safe_log(f"[Loudness] Erro na medição: {exc}")
            finally:
                self._loudness_pending.discard(key)

    def _run_loudness_job(self, job):
        kind = job[0]
        if kind == "file":
            self._measure(job[1])
        elif kind == "late":
            path = job[1]
            analysis = self._measure(path)
            if analysis:
                self.run_on_gui_thread(lambda: self._apply_late_gain(path, analysis))
        elif kind == "pick":
            item, folder = job[1], job[2]
            files = [f for f in self.playlist._get_audio_files(folder) if is_analyzable(f)]
            random.shuffle(files)
            for chosen in files[:5]:
                if self._measure(chosen):
                    self.run_on_gui_thread(lambda c=chosen: self._store_prepick(item, c))
                    return

    # ── Fila (thread da tela) ────────────────────────────────────────────────
    def _queue_loudness(self, job):
        if not hasattr(self, "_loudness_jobs"):
            self._loudness_jobs = queue.Queue()
            self._loudness_pending = set()
            threading.Thread(target=self._loudness_worker, name="loudness-prep", daemon=True).start()
        key = job[1] if job[0] != "pick" else ("pick", id(job[1]))
        if key in self._loudness_pending:
            return False
        self._loudness_pending.add(key)
        self._loudness_jobs.put(job)
        return True

    @pyqtSlot()
    def prepare_upcoming_loudness(self):
        """Mede as próximas faixas da playlist (e sorteia as das pastas aleatórias)."""
        settings = getattr(self, "settings_service", None)
        if settings is not None and not settings.get("loudnessNormalization", True):
            return
        pl = getattr(self, "playlist", None)
        items = list(getattr(pl, "items", []) or [])
        for idx in upcoming_indices(getattr(pl, "current_index", -1), len(items)):
            item = items[idx]
            if not isinstance(item, dict):
                continue
            kind = item.get("type", "file")
            if kind == "file":
                path = str(item.get("path") or "")
                if is_analyzable(path) and self._stored_analysis(path) is None:
                    self._queue_loudness(("file", path))
            elif kind == "random_folder":
                pre = item.get("prepicked_path")
                if pre and os.path.isfile(pre):
                    if self._stored_analysis(pre) is None:
                        self._queue_loudness(("file", pre))
                elif item.get("path"):
                    self._queue_loudness(("pick", item, str(item["path"])))

    def _store_prepick(self, item, chosen):
        items = getattr(self.playlist, "items", [])
        if not any(it is item for it in items) or item.get("prepicked_path"):
            return
        item["prepicked_path"] = chosen
        safe_log(f"[Loudness] Próxima da pasta já sorteada e medida: {os.path.basename(chosen)}")
        if hasattr(self, "playlistChanged"):
            self.playlistChanged.emit()

    def _schedule_late_loudness(self, path):
        """Faixa entrou no ar sem medição: mede agora e ajusta o volume aos poucos."""
        if is_analyzable(path):
            self._queue_loudness(("late", path))

    def _apply_late_gain(self, path, analysis):
        if getattr(self, "_loudness_on_air", "") != path:
            return  # outra faixa já entrou no ar
        gain = loudness_gain_db(analysis, self.settings_service)
        if gain:
            safe_log(f"[Loudness] Ajustando no ar {os.path.basename(path)}: {gain:+.1f} dB")
            self.player.set_track_gain_db(gain, ramp_ms=LATE_RAMP_MS)
