"""
═══════════════════════════════════════════════════════════════════════════════
                    HISTORY NARRATOR - Histórias da Música
═══════════════════════════════════════════════════════════════════════════════

Módulo que narra curiosidades e fatos históricos sobre artistas e músicas.
"""

import random
from typing import Optional

from PyQt6.QtCore import QObject, pyqtProperty, pyqtSignal, pyqtSlot


class HistoryNarrator(QObject):
    """
    Conta curiosidades sobre o artista ou música atual.
    """

    scriptReady = pyqtSignal(str)

    def __init__(self, settings_svc=None, parent: Optional[QObject] = None):
        super().__init__(parent)
        self.settings = settings_svc
        self._enabled = self.settings.get("historyNarratorEnabled", True) if self.settings else True

        # P5-7 (D23): Removidos fatos fixos inventados para 7 artistas.
        # Curiosidades só são narradas quando alimentadas por fonte externa real.
        self._facts = {}

        station_name = self.settings.get("stationName", "MediaPlayout") if self.settings else "MediaPlayout"

        self.INTRO_TEMPLATES = [
            "Hora da curiosidade! {fact}",
            "Você sabia? {fact}",
            f"Um pouco de história na sua rádio {station_name}: {{fact}}",
            "Fique por dentro: {fact}",
            "Momento cultura musical. {fact}",
            "Curiosidade musical: {fact}"
        ]

        print("[HistoryNarrator] Inicializado")
        self.warmup()

    @pyqtProperty(bool)
    def enabled(self) -> bool:
        return self._enabled

    @enabled.setter
    def enabled(self, value: bool):
        self._enabled = value

    # Fonte real e gratuita: Wikipédia em português. A busca roda em segundo plano;
    # getFact/getGenericFact só leem o que já chegou (nunca travam a tela).
    _UA = {"User-Agent": "MediaPlayout/1.0 (radio playout)"}
    _SKIP = ("mort", "morre", "massacre", "ataque", "incêndio", "atentado", "assassin", "genocíd", "guerra", "bomba", "acidente", "naufrág")

    def _bg(self, fn, *a):
        import threading
        threading.Thread(target=fn, args=a, daemon=True).start()

    def _fetch_today(self):
        import datetime, requests
        d = datetime.date.today()
        try:
            r = requests.get(f"https://api.wikimedia.org/feed/v1/wikipedia/pt/onthisday/all/{d.month:02d}/{d.day:02d}", headers=self._UA, timeout=15)
            data = r.json() if r.ok else {}
            evs = data.get("selected", []) + data.get("events", [])
            facts = [f"Neste dia, em {e['year']}: {e['text'].strip()}" for e in evs
                     if e.get("text") and e.get("year") and not any(w in e["text"].lower() for w in self._SKIP)]
            if facts:
                self._today = (d, facts)
                print(f"[HistoryNarrator] {len(facts)} fatos históricos de hoje (Wikipédia)")
        except Exception as e:
            print(f"[HistoryNarrator] Sem fatos de hoje: {e}")

    def _fetch_artist(self, artist):
        import re, requests
        try:
            r = requests.get("https://pt.wikipedia.org/api/rest_v1/page/summary/" + artist.strip().replace(" ", "_"), headers=self._UA, timeout=10)
            j = r.json() if r.ok else {}
            text = j.get("extract", "") if j.get("type") == "standard" else ""
            sentences = re.split(r"(?<=[.!?])\s+", text)
            self._facts[artist.lower().strip()] = [" ".join(sentences[:2])] if text else []
        except Exception:
            pass

    def warmup(self):
        self._bg(self._fetch_today)

    @pyqtSlot(str, result=str)
    def getFact(self, artist_name: str) -> str:
        """Curiosidade sobre o artista (resumo da Wikipédia); busca em segundo plano na 1ª vez."""
        if not self._enabled or not artist_name:
            return ""
        key = artist_name.lower().strip()
        if key not in self._facts:
            self._facts[key] = []
            self._bg(self._fetch_artist, artist_name)
            return ""
        if self._facts[key]:
            script = random.choice(self.INTRO_TEMPLATES).format(fact=self._facts[key][0])
            self.scriptReady.emit(script)
            return script
        return ""

    @pyqtSlot(result=str)
    def getGenericFact(self) -> str:
        """Fato histórico do dia (Wikipédia, 'Neste dia')."""
        import datetime
        if not self._enabled:
            return ""
        today = getattr(self, "_today", None)
        if not today or today[0] != datetime.date.today():
            self.warmup()
            return ""
        script = random.choice(["Momento história! ", "Você sabia? ", "Um pouco de história: ", ""]) + random.choice(today[1])
        self.scriptReady.emit(script)
        return script