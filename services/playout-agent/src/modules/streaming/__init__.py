"""
Módulo: Streaming
Versão: 1.0.0
Descrição: Gerenciamento de streaming de rádio ao vivo (Icecast + SRT).

Expõe StreamingModule como interface pública do módulo.
O StreamingService legado em src/backend/services/streaming_service.py
é acessado via este módulo e será progressivamente migrado para cá.
"""

from .module import StreamingModule

__all__ = ["StreamingModule"]
__version__ = "1.0.0"
