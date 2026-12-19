"""
═══════════════════════════════════════════════════════════════════════════════
                    Audio Processing - Compressor/Dynamics Module
═══════════════════════════════════════════════════════════════════════════════

Módulo de processamento de dinâmica (compressor, limiter).
"""

from dataclasses import dataclass
from typing import List


@dataclass
class CompressorConfig:
    """Configuração do compressor"""
    threshold: float = -20.0   # dB (-50 a 0)
    ratio: float = 4.0         # Ratio (1:1 a 20:1)
    attack: float = 25.0       # ms (1 - 500)
    release: float = 150.0     # ms (10 - 2000)
    makeup_gain: float = 0.0   # dB (-20 a +20)
    knee: float = 5.0          # dB (0 - 10)
    rms_peak: float = 0.2      # 0.0 = peak, 1.0 = RMS


class Compressor:
    """
    Compressor de dinâmica para broadcast.
    
    Configura parâmetros que serão aplicados ao VLC instance.
    """

    # Presets de compressão
    PRESETS = {
        'off': CompressorConfig(threshold=0, ratio=1, makeup_gain=0),
        'gentle': CompressorConfig(threshold=-15, ratio=2, attack=30, release=200, makeup_gain=2),
        'broadcast': CompressorConfig(threshold=-20, ratio=4, attack=25, release=150, makeup_gain=4),
        'aggressive': CompressorConfig(threshold=-25, ratio=8, attack=10, release=100, makeup_gain=8),
        'limiter': CompressorConfig(threshold=-3, ratio=20, attack=1, release=50, makeup_gain=0),
    }

    def __init__(self):
        self._config = CompressorConfig()
        self._enabled = True
        self._current_preset = 'broadcast'

    @property
    def config(self) -> CompressorConfig:
        """Retorna configuração atual"""
        return self._config

    @property
    def enabled(self) -> bool:
        """Se o compressor está ativo"""
        return self._enabled

    @enabled.setter
    def enabled(self, value: bool) -> None:
        self._enabled = value

    @property
    def current_preset(self) -> str:
        """Preset atual"""
        return self._current_preset

    @property
    def presets(self) -> List[str]:
        """Lista de presets disponíveis"""
        return list(self.PRESETS.keys())

    def apply_preset(self, preset_name: str) -> bool:
        """Aplica um preset de compressão"""
        if preset_name not in self.PRESETS:
            return False

        self._current_preset = preset_name
        preset = self.PRESETS[preset_name]
        self._config = CompressorConfig(
            threshold=preset.threshold,
            ratio=preset.ratio,
            attack=preset.attack,
            release=preset.release,
            makeup_gain=preset.makeup_gain,
            knee=preset.knee,
            rms_peak=preset.rms_peak,
        )
        return True

    def set_threshold(self, value: float) -> None:
        """Define threshold (-50 a 0 dB)"""
        self._config.threshold = max(-50.0, min(0.0, float(value)))

    def set_ratio(self, value: float) -> None:
        """Define ratio (1:1 a 20:1)"""
        self._config.ratio = max(1.0, min(20.0, float(value)))

    def set_attack(self, value: float) -> None:
        """Define attack em ms (1 - 500)"""
        self._config.attack = max(1.0, min(500.0, float(value)))

    def set_release(self, value: float) -> None:
        """Define release em ms (10 - 2000)"""
        self._config.release = max(10.0, min(2000.0, float(value)))

    def set_makeup_gain(self, value: float) -> None:
        """Define makeup gain (-20 a +20 dB)"""
        self._config.makeup_gain = max(-20.0, min(20.0, float(value)))

    def set_knee(self, value: float) -> None:
        """Define knee (0 - 10 dB)"""
        self._config.knee = max(0.0, min(10.0, float(value)))

    def get_vlc_args(self) -> List[str]:
        """
        Retorna argumentos VLC para configurar o compressor.
        
        Returns:
            Lista de strings para passar ao VLC instance
        """
        if not self._enabled:
            return [
                '--compressor-threshold=0',
                '--compressor-ratio=1',
                '--compressor-makeup-gain=0',
            ]

        return [
            f'--compressor-rms-peak={self._config.rms_peak}',
            f'--compressor-attack={self._config.attack}',
            f'--compressor-release={self._config.release}',
            f'--compressor-threshold={self._config.threshold}',
            f'--compressor-ratio={self._config.ratio}',
            f'--compressor-knee={self._config.knee}',
            f'--compressor-makeup-gain={self._config.makeup_gain}',
        ]

    def reset(self) -> None:
        """Reseta para configuração padrão (broadcast)"""
        self.apply_preset('broadcast')
