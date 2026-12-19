"""
═══════════════════════════════════════════════════════════════════════════════
                    MUSIC BLOCK - Bloco Musical
═══════════════════════════════════════════════════════════════════════════════

Módulo que identifica blocos de músicas e gera introduções ("Vem aí...").
"""

import random
from typing import Dict, List, Optional

from PyQt6.QtCore import QObject, pyqtProperty, pyqtSignal, pyqtSlot


class MusicBlock(QObject):
    """
    Controla a identificação de blocos e gera roteiros de transição.
    """

    scriptReady = pyqtSignal(str)

    INTRO_TEMPLATES = [
        "No próximo bloco musical, teremos {artists}. Continue ligado!",
        "Vem aí uma sequência com {artists}. Só as melhores!",
        "A seguir, {artists} e muito mais na sua rádio favorita.",
        "Não sai daí, o próximo bloco traz {artists} pra você.",
        "Aumenta o volume! No próximo bloco: {artists}.",
    ]

    def __init__(self, settings_svc=None, parent: Optional[QObject] = None):
        super().__init__(parent)
        self.settings = settings_svc
        self._enabled = self.settings.get("musicBlockEnabled", True) if self.settings else True
        self._threshold = self.settings.get("musicBlockThreshold", 3) if self.settings else 3
        self._songs_played = 0

        station_name = self.settings.get("stationName", "MediaPlayout") if self.settings else "MediaPlayout"

        self.INTRO_TEMPLATES = [
            "No próximo bloco musical, teremos {artists}. Continue ligado!",
            "Vem aí uma sequência com {artists}. Só as melhores!",
            f"A seguir, {{artists}} e muito mais na sua rádio {station_name}.",
            "Não sai daí, o próximo bloco traz {artists} pra você.",
            "Aumenta o volume! No próximo bloco: {artists}.",
        ]
        print("[MusicBlock] Inicializado")

    @pyqtProperty(bool)
    def enabled(self) -> bool: return self._enabled

    @enabled.setter
    def enabled(self, v: bool): self._enabled = v

    @pyqtSlot(list, result=str)
    def generateBlockIntro(self, upcoming_tracks: List[Dict]) -> str:
        """
        Recebe uma lista de dicionários com 'artist' e gera uma frase de intro.
        upcoming_tracks: [{'artist': '...', 'title': '...'}, ...]
        """
        if not upcoming_tracks:
            return ""

        # Extrai artistas únicos (limita a 3)
        artists = []
        for t in upcoming_tracks:
            artist = t.get('artist') or "vários artistas"
            if artist not in artists:
                artists.append(artist)
            if len(artists) >= 3:
                break

        if not artists:
            return ""

        # Formata lista de artistas: "A, B e C"
        if len(artists) == 1:
            artists_str = artists[0]
        else:
            artists_str = ", ".join(artists[:-1]) + " e " + artists[-1]

        script = random.choice(self.INTRO_TEMPLATES).format(artists=artists_str)
        self.scriptReady.emit(script)
        return script

    @pyqtSlot(int, list, result=bool)
    def shouldAnnounceBlock(self, songs_played: int, upcoming_count: int) -> bool:
        """
        Determina se deve anunciar o próximo bloco.
        """
        if not self._enabled:
            return False

        # Se tocou X músicas e tem pelo menos 2 vindo aí
        return songs_played >= self._threshold and upcoming_count >= 2
