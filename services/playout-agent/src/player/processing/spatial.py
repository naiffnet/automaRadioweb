"""
═══════════════════════════════════════════════════════════════════════════════
                    Audio Processing - Spatial/Reverb Module
═══════════════════════════════════════════════════════════════════════════════

Módulo de processamento espacial (widening, reverb).
"""

from dataclasses import dataclass


@dataclass
class SpatialConfig:
    """Configuração de processamento espacial"""
    width: float = 1.0      # Largura estéreo (0.0 = mono, 1.0 = normal, 2.0 = expandido)
    room_size: float = 0.0  # Tamanho da sala para reverb (0.0 - 1.0)
    wet_mix: float = 0.0    # Mix do reverb (0.0 = dry, 1.0 = wet)
    dry_mix: float = 1.0    # Mix original
    damping: float = 0.5    # Amortecimento de altas frequências


class SpatialProcessor:
    """
    Processador de efeitos espaciais (stereo width, reverb).
    
    Configura parâmetros que serão aplicados ao VLC instance.
    """

    def __init__(self):
        self._config = SpatialConfig()
        self._enabled = False

    @property
    def config(self) -> SpatialConfig:
        """Retorna configuração atual"""
        return self._config

    @property
    def enabled(self) -> bool:
        """Se o processamento está ativo"""
        return self._enabled

    @enabled.setter
    def enabled(self, value: bool) -> None:
        self._enabled = value

    def set_width(self, value: float) -> None:
        """Define largura estéreo (0.0 - 2.0)"""
        self._config.width = max(0.0, min(2.0, float(value)))

    def set_room_size(self, value: float) -> None:
        """Define tamanho da sala para reverb (0.0 - 1.0)"""
        self._config.room_size = max(0.0, min(1.0, float(value)))

    def set_wet_mix(self, value: float) -> None:
        """Define mix do reverb (0.0 - 1.0)"""
        self._config.wet_mix = max(0.0, min(1.0, float(value)))

    def set_dry_mix(self, value: float) -> None:
        """Define mix original (0.0 - 1.0)"""
        self._config.dry_mix = max(0.0, min(1.0, float(value)))

    def set_damping(self, value: float) -> None:
        """Define amortecimento (0.0 - 1.0)"""
        self._config.damping = max(0.0, min(1.0, float(value)))

    def get_vlc_args(self) -> list:
        """
        Retorna argumentos VLC para configurar o spatializer.
        
        Returns:
            Lista de strings para passar ao VLC instance
        """
        if not self._enabled:
            return [
                '--spatializer-roomsize=0.0',
                '--spatializer-width=1.0',
                '--spatializer-wet=0.0',
                '--spatializer-dry=1.0',
                '--spatializer-damp=0.5',
            ]

        return [
            f'--spatializer-roomsize={self._config.room_size}',
            f'--spatializer-width={self._config.width}',
            f'--spatializer-wet={self._config.wet_mix}',
            f'--spatializer-dry={self._config.dry_mix}',
            f'--spatializer-damp={self._config.damping}',
        ]

    def reset(self) -> None:
        """Reseta para configuração neutra"""
        self._config = SpatialConfig()
        self._enabled = False
