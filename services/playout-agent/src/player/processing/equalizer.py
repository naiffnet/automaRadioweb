"""
═══════════════════════════════════════════════════════════════════════════════
                    Audio Processing - Equalizer Module
═══════════════════════════════════════════════════════════════════════════════

Módulo de equalização isolado com suporte a presets JSON.
"""

import json
import os
from typing import Dict, List, Optional

try:
    import vlc
    VLC_AVAILABLE = True
except ImportError:
    VLC_AVAILABLE = False


class Equalizer:
    """
    Gerenciador de equalização com suporte a presets externos.
    
    Carrega presets de JSON e aplica ao player VLC.
    """

    # Presets padrão inline (fallback)
    DEFAULT_PRESETS = {
        'flat': [0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        'rock': [5, 4, 3, 1, -1, -1, 0, 2, 3, 4],
        'pop': [1, 3, 5, 4, 1, -1, -1, 1, 2, 3],
        'jazz': [3, 2, 1, 2, -2, -2, 0, 1, 2, 3],
        'classical': [4, 3, 2, 1, -1, -1, 0, 2, 3, 4],
        'bass_boost': [6, 5, 4, 2, 0, 0, 0, 0, 0, 0],
        'treble_boost': [0, 0, 0, 0, 0, 0, 2, 4, 5, 6],
        'vocal': [-2, -1, 0, 3, 5, 5, 3, 0, -1, -2],
        'loudness': [5, 4, 0, 0, -2, -2, 0, 0, 4, 5],
    }

    # Frequências das 10 bandas do VLC
    BAND_FREQUENCIES = [60, 170, 310, 600, 1000, 3000, 6000, 12000, 14000, 16000]

    def __init__(self, presets_path: str = None):
        """
        Inicializa o equalizador.
        
        Args:
            presets_path: Caminho para arquivo JSON de presets (opcional)
        """
        self._presets: Dict[str, List[float]] = self.DEFAULT_PRESETS.copy()
        self._current_preset: str = 'flat'
        self._manual_bands: List[float] = [0.0] * 16  # 16 bandas para modo manual
        self._preamp: float = 0.0
        self._vlc_eq: Optional[object] = None

        # Carrega presets externos se disponível
        if presets_path:
            self._load_presets(presets_path)
        else:
            self._try_load_default_presets()

        # Cria equalizador VLC
        if VLC_AVAILABLE:
            try:
                self._vlc_eq = vlc.AudioEqualizer()
            except Exception as e:
                print(f"[Equalizer] Erro ao criar VLC EQ: {e}")

    def _try_load_default_presets(self) -> None:
        """Tenta carregar presets do caminho padrão"""
        current_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.dirname(os.path.dirname(os.path.dirname(current_dir)))
        default_path = os.path.join(project_root, "data", "templates", "audio", "eq_presets.json")

        if os.path.exists(default_path):
            self._load_presets(default_path)

    def _load_presets(self, path: str) -> None:
        """Carrega presets de arquivo JSON"""
        try:
            with open(path, 'r', encoding='utf-8') as f:
                loaded = json.load(f)
                self._presets.update(loaded)
                print(f"[Equalizer] Presets carregados: {list(loaded.keys())}")
        except FileNotFoundError:
            print(f"[Equalizer] Arquivo não encontrado: {path}")
        except json.JSONDecodeError as e:
            print(f"[Equalizer] Erro JSON: {e}")

    @property
    def presets(self) -> List[str]:
        """Retorna nomes dos presets disponíveis"""
        return list(self._presets.keys())

    @property
    def current_preset(self) -> str:
        """Retorna preset atual"""
        return self._current_preset

    @property
    def preamp(self) -> float:
        """Retorna preamp atual"""
        return self._preamp

    @property
    def vlc_equalizer(self) -> Optional[object]:
        """Retorna objeto VLC Equalizer para aplicar ao player"""
        return self._vlc_eq

    def set_preamp(self, value: float) -> None:
        """Define preamp (-20 a 20 dB)"""
        self._preamp = max(-20.0, min(20.0, float(value)))
        if self._vlc_eq:
            self._vlc_eq.set_preamp(self._preamp)

    def apply_preset(self, preset_name: str) -> bool:
        """
        Aplica um preset de equalização.
        
        Args:
            preset_name: Nome do preset
            
        Returns:
            True se aplicado com sucesso
        """
        if preset_name not in self._presets:
            print(f"[Equalizer] Preset não encontrado: {preset_name}")
            return False

        self._current_preset = preset_name
        bands = self._presets[preset_name]

        if self._vlc_eq:
            self._vlc_eq.set_preamp(0.0)
            for i, value in enumerate(bands):
                self._vlc_eq.set_amp_at_index(float(value), i)

        return True

    def set_band(self, band_index: int, value: float) -> None:
        """
        Define valor de uma banda específica.
        
        Args:
            band_index: Índice da banda (0-9 para VLC, 0-15 para manual)
            value: Valor em dB (-20 a 20)
        """
        value = max(-20.0, min(20.0, float(value)))

        if 0 <= band_index < 10 and self._vlc_eq:
            self._vlc_eq.set_amp_at_index(value, band_index)

    def set_manual_bands(self, bands: List[float]) -> None:
        """
        Define bandas no modo manual (16 bandas).
        
        Args:
            bands: Lista de 16 valores
        """
        if len(bands) == 16:
            self._manual_bands = [float(v) for v in bands]

    def apply_manual_bands(self, enhancer: float = 0, desser: float = 0, lowcut: bool = False) -> None:
        """
        Aplica bandas manuais com macros de broadcast.
        
        Args:
            enhancer: Nível de enhancer (0-15)
            desser: Nível de de-esser (0-15)
            lowcut: Ativar low-cut filter
        """
        if not self._vlc_eq:
            return

        final_bands = self._manual_bands.copy()

        # Aplica Macros
        if lowcut:
            final_bands[0] = -20.0  # 25Hz
            final_bands[1] = -20.0  # 40Hz
            final_bands[2] = -15.0  # 63Hz
            final_bands[3] = -5.0   # 100Hz

        if enhancer > 0:
            final_bands[14] += enhancer * 0.8
            final_bands[15] += enhancer * 1.0

        if desser > 0:
            final_bands[11] -= desser * 0.4
            final_bands[12] -= desser * 0.7
            final_bands[13] -= desser * 0.9

        # Interpola 16 -> 10 bandas para VLC
        vlc_bands = [0.0] * 10
        for i in range(10):
            idx = (i * 15) / 9
            idx_low = int(idx)
            idx_high = min(15, idx_low + 1)
            frac = idx - idx_low
            vlc_bands[i] = (1.0 - frac) * final_bands[idx_low] + frac * final_bands[idx_high]

        for i, value in enumerate(vlc_bands):
            val = max(-20.0, min(20.0, float(value)))
            self._vlc_eq.set_amp_at_index(val, i)

    def reset(self) -> None:
        """Reseta equalizador para flat"""
        self.apply_preset('flat')
        self.set_preamp(0.0)
        self._manual_bands = [0.0] * 16
