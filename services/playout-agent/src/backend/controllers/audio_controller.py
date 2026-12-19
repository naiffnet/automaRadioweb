"""
═══════════════════════════════════════════════════════════════════════════════
                    AUDIO CONTROLLER - Controlador de Áudio
═══════════════════════════════════════════════════════════════════════════════

Centraliza toda a lógica de playback, volume, prelisten, e players auxiliares.
Extraído do monolítico backend.py na Fase 6 da refatoração modular.
"""
import os
from typing import TYPE_CHECKING, Any, Dict, List, Optional

from PyQt6.QtCore import QObject, pyqtSignal, pyqtSlot

from src.utils.audio_utils import safe_log

if TYPE_CHECKING:
    from src.audio.engineer import AudioEngineer
    from src.backend.context import AppContext
    from src.backend.services.player_service import PlayerService
    from src.backend.services.playlist_service import PlaylistService


class AudioController(QObject):
    """Controlador de áudio para playback, volume, prelisten e AUX."""

    # Signals (re-emitidos pelo Bridge)
    playerStateChanged = pyqtSignal()
    playPositionChanged = pyqtSignal()
    currentTrackChanged = pyqtSignal(str)  # path
    overlayProgress = pyqtSignal(float)
    overlayElapsed = pyqtSignal(int)
    overlayDuration = pyqtSignal(int)
    prelistenStarted = pyqtSignal(str)
    cartridgeProgressChanged = pyqtSignal(float)

    def __init__(
        self,
        player: "PlayerService",
        playlist: "PlaylistService",
        audio_engineer: "AudioEngineer",
        context: Optional["AppContext"] = None,
        parent: Optional[QObject] = None
    ):
        super().__init__(parent)
        self.player = player
        self.playlist = playlist
        self.audio_engineer = audio_engineer
        self._context = context

        # Estado interno
        self._segue_triggered = False

    # ═══════════════════════════════════════════════════════════════════════════
    # PLAYBACK PRINCIPAL
    # ═══════════════════════════════════════════════════════════════════════════

    @pyqtSlot()
    def play(self):
        self.audio_engineer.is_playback_expected = True
        if not self.player.is_playing and not self.player.is_paused:
            idx = self.playlist.current_index
            if idx < 0 and hasattr(self.playlist, 'items') and len(self.playlist.items) > 0:
                idx = 0
            if idx >= 0:
                self.play_index(idx)
                return
        self.player.play()

    @pyqtSlot()
    def pause(self):
        self.audio_engineer.is_playback_expected = False
        self.player.pause()

    @pyqtSlot()
    def stop(self):
        self.audio_engineer.is_playback_expected = False
        self.player.stop()

    @pyqtSlot()
    def next(self):
        """Avança para a próxima música ignorando intervenção de IA"""
        idx = self.playlist.get_next_index()
        if idx >= 0:
            self.play_index(idx)
        else:
            print("[AudioController] Fim da playlist ou erro ao obter próximo índice.")

    @pyqtSlot()
    def previous(self):
        idx = self.playlist.current_index - 1
        if idx >= 0:
            self.play_index(idx)

    @pyqtSlot(int, str)
    def play_index(self, index: int, path_override: str = ""):
        """Toca a faixa no índice especificado."""
        self.playlist.current_index = index
        path = path_override if path_override else self.playlist.resolve_path(index)
        safe_log(f"[AudioController] play_index({index}) -> Path: {path}")
        
        if not path:
            safe_log(f"[AudioController] AVISO: Falha ao resolver caminho para índice {index}. Pulando...")
            self.next()
            return

        # Proteção contra arquivos que sumiram do disco (v30.5)
        if not path.startswith("ai_task://") and not path.startswith("ranking://"):
             if not os.path.exists(path):
                 safe_log(f"[AudioController] ERRO: Arquivo não encontrado no disco: {path}")
                 self.next()
                 return

        # Se for uma tarefa de IA, delega ao AIService (via context)
        if path.startswith("ai_task://"):
            ai_svc = self._context.get_service("ai_service.process_manual_task") if self._context else None
            if ai_svc and ai_svc(path, index):
                return

        # Determine category to apply or bypass fade
        category = 'musica'
        if 0 <= index < len(self.playlist.items):
            item = self.playlist.items[index]
            if isinstance(item, dict):
                category = item.get('category', 'musica')
            elif hasattr(item, 'category'):
                category = item.category

        apply_fade = (category not in ['carimbo', 'vinheta'])

        # Reprodução normal de arquivo
        self.player.play(path, apply_fade=apply_fade)
        self._segue_triggered = False
        self.currentTrackChanged.emit(path)

    @pyqtSlot(int)
    def set_volume(self, v: int):
        safe_log(f"[AudioController] Delegating set_volume({v}) to player")
        self.player.set_volume(v)

    @pyqtSlot(int)
    def seek(self, p: int):
        self.player.seek(p)

    @pyqtSlot(str)
    def play_now(self, path: str):
        """Para tudo, limpa a playlist e toca o arquivo imediatamente."""
        self.player.stop()
        self.playlist.items.clear()
        self.playlist.add(path)
        self.playlist.current_index = 0
        self.play_index(0)

    # ═══════════════════════════════════════════════════════════════════════════
    # PRELISTEN (PÉ-ESCUTA)
    # ═══════════════════════════════════════════════════════════════════════════

    @pyqtSlot(str)
    def play_prelisten(self, path: str):
        """Inicia pré-escuta no dispositivo secundário."""
        from urllib.parse import unquote
        if path.startswith("file:///"):
            path = unquote(path[8:])
        elif not os.path.exists(path):  # caminho cru com "%" no nome (ex.: "100% Hits.mp3") não deve ser decodificado
            path = unquote(path)

        if self.player.play_prelisten(path):
            self.prelistenStarted.emit(path)

    @pyqtSlot()
    def stop_prelisten(self):
        safe_log("[AudioController] stopPrelisten")
        self.player.stop_prelisten()

    @pyqtSlot()
    def pause_prelisten(self):
        self.player.pause_prelisten()

    @pyqtSlot()
    def resume_prelisten(self):
        self.player.resume_prelisten()

    @pyqtSlot(result=int)
    def get_prelisten_position(self) -> int:
        return self.player.get_prelisten_position()

    @pyqtSlot(result=int)
    def get_prelisten_duration(self) -> int:
        return self.player.get_prelisten_duration()

    @pyqtSlot(result=bool)
    def is_prelisten_playing(self) -> bool:
        return self.player.is_prelisten_playing()

    @pyqtSlot(int)
    def seek_prelisten(self, pos: int):
        self.player.seek_prelisten(pos)

    @pyqtSlot(result=str)
    def get_prelisten_file(self) -> str:
        return self.player.get_prelisten_file()

    # ═══════════════════════════════════════════════════════════════════════════
    # AUX PLAYER (MINIAUDIO)
    # ═══════════════════════════════════════════════════════════════════════════

    @pyqtSlot(str)
    def play_aux(self, path: str):
        """Toca áudio no player auxiliar via Miniaudio."""
        self.player.play_aux(path)

    @pyqtSlot()
    def stop_aux(self):
        """Para áudio no player auxiliar."""
        self.player.stop_aux()

    @pyqtSlot(int)
    def set_aux_device(self, device_id: int):
        """Define dispositivo de saída auxiliar."""
        self.player.set_aux_device(device_id)

    @pyqtSlot(result=list)
    def get_aux_devices(self) -> List[Dict[str, Any]]:
        """Retorna dispositivos de saída Miniaudio."""
        return self.player.get_aux_devices()

    # ═══════════════════════════════════════════════════════════════════════════
    # PROPRIEDADES DE ESTADO
    # ═══════════════════════════════════════════════════════════════════════════

    def get_is_playing(self) -> bool:
        return self.player.is_playing()

    def get_is_paused(self) -> bool:
        return self.player.is_paused()

    def get_play_position(self) -> int:
        return self.player.position

    def get_duration(self) -> int:
        return self.player.duration

    def get_volume(self) -> int:
        return self.player.volume

    @pyqtSlot(result=list)
    def get_live_levels(self) -> List[float]:
        """Retorna níveis de áudio para VU Meter (L, R) - 0.0 a 1.0"""
        return self.player.get_live_levels()
