"""
═══════════════════════════════════════════════════════════════════════════════
                CARTRIDGE CONTROLLER - Vinhetas Rápidas (P2-7)
═══════════════════════════════════════════════════════════════════════════════

Centraliza toda a lógica de cartucheira:
- Múltiplas páginas (5 × 12 slots)
- Até 4 cartuchos tocando simultaneamente
- Pré-cálculo de ganho LUFS em segundo plano (clique < 100 ms)
- Modo Hook (toca trecho curto/refrão configurável)
"""

from typing import TYPE_CHECKING, Any, Dict, List, Optional

from PyQt6.QtCore import QObject, pyqtSignal, pyqtSlot

if TYPE_CHECKING:
    from src.audio.engineer import AudioEngineer
    from src.backend.context import AppContext
    from src.backend.services.cartridge_service import CartridgeService
    from src.backend.services.player_service import PlayerService

MAX_SIMULTANEOUS_CARTRIDGES = 4
DEFAULT_HOOK_DURATION_MS = 10_000


class CartridgeController(QObject):
    """Controlador de vinhetas rápidas (Cartucheira)."""

    # Signals
    cartridgeActiveIndexChanged = pyqtSignal(int)
    cartridgeProgressChanged = pyqtSignal(float)
    cartridgePageChanged = pyqtSignal(int)
    cartridgeHookModeChanged = pyqtSignal(bool)
    activeSlotsChanged = pyqtSignal(list)

    def __init__(
        self,
        player: "PlayerService",
        cartridge: "CartridgeService",
        audio_engineer: "AudioEngineer",
        context: Optional["AppContext"] = None,
        parent: Optional[QObject] = None,
    ):
        super().__init__(parent)
        self.player = player
        self.cartridge = cartridge
        self.audio_engineer = audio_engineer
        self._context = context

        # Estado interno
        self._active_index = -1
        self._active_slots: List[int] = []  # até MAX_SIMULTANEOUS_CARTRIDGES
        self._progress = 0.0
        self._hook_mode = False
        self._hook_duration_ms = DEFAULT_HOOK_DURATION_MS

        # P2-7: loudness gain per file, computed in the background when a slot is
        # loaded, so a click only starts playback (no decoding on the click).
        self._volume_cache: Dict[str, int] = {}
        self._pending: set = set()
        self.target_lufs = -16.0
        self.warm_up()

    def warm_up(self):
        """Pre-computes the gain of every loaded slot across all pages."""
        paths: List[str] = []
        if hasattr(self.cartridge, "get_all_paths"):
            try:
                paths = self.cartridge.get_all_paths() or []
            except Exception:
                paths = []
        if not paths:
            try:
                slots = self.cartridge.get_slots_info() or []
                paths = [s.get("path") for s in slots if isinstance(s, dict) and s.get("path")]
            except Exception:
                paths = []
        for path in paths:
            if path:
                self._prepare(path)

    def _prepare(self, path: str, background: bool = True):
        if not path or path in self._volume_cache or path in self._pending:
            return
        self._pending.add(path)
        if background:
            import threading
            threading.Thread(target=self._analyse, args=(path,), daemon=True).start()
        else:
            self._analyse(path)

    def _analyse(self, path: str):
        from src.audio.analysis import analyze_file, playback_gain_db
        try:
            result = analyze_file(path)
            if result and result.get("lufs") is not None:
                gain = playback_gain_db(result["lufs"], result["true_peak_dbtp"], self.target_lufs)
                self._volume_cache[path] = int(max(25, min(100, round(100 * 10 ** (gain / 20)))))
        except Exception as e:
            print(f"[CartridgeController] Análise de {path}: {e}")
        finally:
            self._pending.discard(path)

    def volume_for(self, path: str) -> int:
        """Cached normalisation volume; 100 (unchanged) until the analysis is ready."""
        if path not in self._volume_cache:
            self._prepare(path)
        return self._volume_cache.get(path, 100)

    # ═══════════════════════════════════════════════════════════════════════════
    # PROPRIEDADES
    # ═══════════════════════════════════════════════════════════════════════════

    @property
    def active_index(self) -> int:
        return self._active_index

    @property
    def active_slots(self) -> List[int]:
        return list(self._active_slots)

    @property
    def progress(self) -> float:
        return self._progress

    @property
    def current_page(self) -> int:
        return getattr(self.cartridge, "current_page", 0)

    @property
    def page_count(self) -> int:
        return getattr(self.cartridge, "page_count", 1)

    @property
    def hook_mode(self) -> bool:
        return self._hook_mode

    def set_progress(self, value: float):
        self._progress = value
        self.cartridgeProgressChanged.emit(value)

    # ═══════════════════════════════════════════════════════════════════════════
    # SLOTS
    # ═══════════════════════════════════════════════════════════════════════════

    @pyqtSlot(int)
    def set_page(self, page: int):
        if hasattr(self.cartridge, "set_page") and self.cartridge.set_page(int(page)):
            self.cartridgePageChanged.emit(self.current_page)

    @pyqtSlot(bool)
    def set_hook_mode(self, enabled: bool):
        enabled = bool(enabled)
        if self._hook_mode != enabled:
            self._hook_mode = enabled
            self.cartridgeHookModeChanged.emit(enabled)

    @pyqtSlot(int, str)
    def load_slot(self, index: int, path: str):
        """Carrega um arquivo em um slot da cartucheira."""
        self.cartridge.load(index, path)
        self._prepare(self.cartridge.get_path(index))

    @pyqtSlot(int, str)
    def set_slot_color(self, index: int, color: str):
        """Define a cor de um slot."""
        self.cartridge.set_color(index, color)

    @pyqtSlot(int)
    def clear_slot(self, index: int):
        """Limpa um slot e, se ativo, para o som."""
        self.cartridge.clear(index)
        if index in self._active_slots or index == self._active_index:
            self.stop_slot(index)

    def _hook_window_ms(self, path: str) -> tuple:
        """Retorna (hook_start_ms, hook_end_ms) quando o modo hook está ativo."""
        if not getattr(self, "_hook_mode", False):
            return 0, 0
        # Tenta usar hook/intro do índice se disponível no contexto
        indexer = getattr(getattr(self, "_context", None), "indexer", None)
        if indexer and hasattr(indexer, "get_track_analysis"):
            try:
                info = indexer.get_track_analysis(path) or {}
                cue_in = int(info.get("cue_in_ms") or 0)
                intro = int(info.get("intro_ms") or 0)
                start = intro if intro > cue_in else cue_in
                return start, start + getattr(self, "_hook_duration_ms", DEFAULT_HOOK_DURATION_MS)
            except Exception:
                pass
        return 0, getattr(self, "_hook_duration_ms", DEFAULT_HOOK_DURATION_MS)

    @pyqtSlot(int)
    def play_slot(self, index: int):
        """Toca o áudio de um slot (até 4 simultâneos) com normalização automática."""
        path = self.cartridge.get_path(index)
        if not path:
            print(f"[CartridgeController] Slot {index} vazio.")
            return

        volume = self.volume_for(path)
        hook_start, hook_end = self._hook_window_ms(path)

        # Compatibilidade com mocks/engines legados que aceitam só (path, volume=...)
        try:
            started = self.player.play_cartridge(
                path,
                volume=volume,
                slot_index=index,
                hook_start_ms=hook_start,
                hook_end_ms=hook_end,
            )
        except TypeError:
            started = self.player.play_cartridge(path, volume=volume)

        if started:
            if not hasattr(self, "_active_slots"):
                self._active_slots = []
            if index in self._active_slots:
                self._active_slots.remove(index)
            self._active_slots.append(index)
            while len(self._active_slots) > MAX_SIMULTANEOUS_CARTRIDGES:
                self._active_slots.pop(0)
            self._active_index = index
            self.cartridgeActiveIndexChanged.emit(index)
            if hasattr(self, "activeSlotsChanged"):
                self.activeSlotsChanged.emit(list(self._active_slots))

    @pyqtSlot(int)
    def stop_slot(self, index: int):
        """Para um slot específico (ou todos se o player não suportar por slot)."""
        if hasattr(self.player, "stop_cartridge_slot"):
            self.player.stop_cartridge_slot(index)
        else:
            self.player.stop_cartridge()
        if index in self._active_slots:
            self._active_slots.remove(index)
        self._active_index = self._active_slots[-1] if self._active_slots else -1
        self.cartridgeActiveIndexChanged.emit(self._active_index)
        self.activeSlotsChanged.emit(list(self._active_slots))

    @pyqtSlot()
    def stop_active(self):
        """Para todos os cartuchos ativos."""
        if self._active_slots or self._active_index != -1:
            self.player.stop_cartridge()
            self._active_slots.clear()
            self._active_index = -1
            self.cartridgeActiveIndexChanged.emit(-1)
            self.activeSlotsChanged.emit([])

    @pyqtSlot(result=list)
    def get_slots_info(self) -> List[Dict[str, Any]]:
        """Retorna informações de todos os slots da página atual."""
        return self.cartridge.get_slots_info()
