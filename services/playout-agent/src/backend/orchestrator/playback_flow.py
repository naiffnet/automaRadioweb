"""
═══════════════════════════════════════════════════════════════════════════════
                    Playback Flow - Fluxo de Reprodução
═══════════════════════════════════════════════════════════════════════════════

Gerencia o fluxo de reprodução: ordem, transições, modos de exibição.
"""

from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, List, Optional

from PyQt6.QtCore import QObject, pyqtSignal


class PlaybackMode(Enum):
    """Modos de reprodução"""
    SEQUENTIAL = "sequential"
    SHUFFLE = "shuffle"
    REPEAT_ONE = "repeat_one"
    REPEAT_ALL = "repeat_all"


class TransitionMode(Enum):
    """Modos de transição entre faixas"""
    CUT = "cut"           # Corte direto
    FADE = "fade"         # Fade in/out
    CROSSFADE = "crossfade"  # Crossfade


@dataclass
class PlaybackConfig:
    """Configuração do fluxo de reprodução"""
    mode: PlaybackMode = PlaybackMode.SEQUENTIAL
    transition: TransitionMode = TransitionMode.CUT
    fade_in_ms: int = 0
    fade_out_ms: int = 0
    crossfade_ms: int = 2000  # 2s de crossfade broadcast
    auto_advance: bool = True
    gap_between_tracks_ms: int = 0


class PlaybackFlow(QObject):
    """
    Gerenciador do fluxo de reprodução.
    
    Responsabilidades:
    - Definir ordem de reprodução
    - Gerenciar transições entre faixas
    - Controlar modos (shuffle, repeat)
    - Integrar com o motor de áudio
    """

    # Signals
    trackRequested = pyqtSignal(str)    # path
    modeChanged = pyqtSignal(str)       # mode name
    configChanged = pyqtSignal()

    def __init__(self, parent: Optional[QObject] = None):
        super().__init__(parent)

        self._config = PlaybackConfig()
        self._playlist: List[str] = []
        self._current_index: int = -1
        self._shuffle_order: List[int] = []

        # Referência ao engine (injetado)
        self._engine = None

        print("[PlaybackFlow] Inicializado")

    def set_engine(self, engine) -> None:
        """Injeta AudioEngine"""
        self._engine = engine

    # ══════════════════════════════════════════════════════════════════════════
    # PLAYLIST MANAGEMENT
    # ══════════════════════════════════════════════════════════════════════════

    def set_playlist(self, paths: List[str]) -> None:
        """Define a playlist"""
        self._playlist = paths.copy()
        self._current_index = -1
        self._generate_shuffle_order()

    def add_to_playlist(self, path: str) -> None:
        """Adiciona item à playlist"""
        self._playlist.append(path)
        if self._config.mode == PlaybackMode.SHUFFLE:
            self._shuffle_order.append(len(self._playlist) - 1)

    def clear_playlist(self) -> None:
        """Limpa a playlist"""
        self._playlist.clear()
        self._shuffle_order.clear()
        self._current_index = -1

    @property
    def playlist_size(self) -> int:
        """Tamanho da playlist"""
        return len(self._playlist)

    @property
    def current_index(self) -> int:
        """Índice atual"""
        return self._current_index

    # ══════════════════════════════════════════════════════════════════════════
    # NAVIGATION
    # ══════════════════════════════════════════════════════════════════════════

    def play_index(self, index: int) -> Optional[str]:
        """
        Reproduz faixa por índice.
        
        Returns:
            Path da faixa ou None
        """
        if 0 <= index < len(self._playlist):
            self._current_index = index
            path = self._playlist[index]
            self.trackRequested.emit(path)
            return path
        return None

    def next(self) -> Optional[str]:
        """
        Avança para próxima faixa.
        
        Returns:
            Path da próxima faixa ou None
        """
        if not self._playlist:
            return None

        if self._config.mode == PlaybackMode.REPEAT_ONE:
            # Repete a mesma
            return self._get_current_path()

        elif self._config.mode == PlaybackMode.SHUFFLE:
            # Próximo na ordem embaralhada
            shuffle_idx = self._shuffle_order.index(self._current_index) if self._current_index >= 0 else -1
            next_shuffle = shuffle_idx + 1

            if next_shuffle >= len(self._shuffle_order):
                if self._config.mode == PlaybackMode.REPEAT_ALL:
                    self._generate_shuffle_order()
                    next_shuffle = 0
                else:
                    return None

            self._current_index = self._shuffle_order[next_shuffle]

        else:
            # Sequential ou Repeat All
            self._current_index += 1
            if self._current_index >= len(self._playlist):
                if self._config.mode == PlaybackMode.REPEAT_ALL:
                    self._current_index = 0
                else:
                    self._current_index = len(self._playlist) - 1
                    return None

        return self._get_current_path()

    def previous(self) -> Optional[str]:
        """
        Volta para faixa anterior.
        
        Returns:
            Path da faixa anterior ou None
        """
        if not self._playlist:
            return None

        self._current_index = max(0, self._current_index - 1)
        return self._get_current_path()

    def _get_current_path(self) -> Optional[str]:
        """Retorna path atual e emite signal"""
        if 0 <= self._current_index < len(self._playlist):
            path = self._playlist[self._current_index]
            self.trackRequested.emit(path)
            return path
        return None

    def _generate_shuffle_order(self) -> None:
        """Gera ordem aleatória para shuffle"""
        import random
        self._shuffle_order = list(range(len(self._playlist)))
        random.shuffle(self._shuffle_order)

    # ══════════════════════════════════════════════════════════════════════════
    # MODE CONFIGURATION
    # ══════════════════════════════════════════════════════════════════════════

    def set_mode(self, mode: PlaybackMode) -> None:
        """Define modo de reprodução"""
        self._config.mode = mode
        if mode == PlaybackMode.SHUFFLE:
            self._generate_shuffle_order()
        self.modeChanged.emit(mode.value)

    def set_transition(self, transition: TransitionMode) -> None:
        """Define modo de transição"""
        self._config.transition = transition
        self.configChanged.emit()

    def set_fade_in(self, ms: int) -> None:
        """Define fade in em ms"""
        self._config.fade_in_ms = max(0, ms)
        if self._engine:
            self._engine.set_fade_in_duration(self._config.fade_in_ms)

    def set_fade_out(self, ms: int) -> None:
        """Define fade out em ms"""
        self._config.fade_out_ms = max(0, ms)
        if self._engine:
            self._engine.set_fade_out_duration(self._config.fade_out_ms)

    def get_config(self) -> Dict[str, Any]:
        """Retorna configuração atual"""
        return {
            "mode": self._config.mode.value,
            "transition": self._config.transition.value,
            "fade_in_ms": self._config.fade_in_ms,
            "fade_out_ms": self._config.fade_out_ms,
            "crossfade_ms": self._config.crossfade_ms,
            "auto_advance": self._config.auto_advance,
        }
