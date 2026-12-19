from dataclasses import dataclass
from typing import Optional


@dataclass
class VoiceConfig:
    """Configuração de uma voz"""
    id: str
    name: str
    description: str
    model_file: str
    config_file: str
    gender: str
    engine: str = "piper" # piper ou kokoro
    sample_rate: int = 22050
    speaker_id: Optional[int] = None
