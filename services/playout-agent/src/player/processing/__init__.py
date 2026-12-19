"""
═══════════════════════════════════════════════════════════════════════════════
                    Audio Processing Module
═══════════════════════════════════════════════════════════════════════════════

Módulo modular de processamento de áudio.
"""

from .compressor import Compressor, CompressorConfig
from .equalizer import Equalizer
from .spatial import SpatialConfig, SpatialProcessor

__all__ = [
    'Equalizer',
    'Compressor',
    'CompressorConfig',
    'SpatialProcessor',
    'SpatialConfig',
]
