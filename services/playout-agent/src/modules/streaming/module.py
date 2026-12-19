"""
=====================================================================
NOME DO MÓDULO : modules/streaming/module.py
DESCRIÇÃO      : Módulo de streaming — encapsula a lógica de conexão
                 Icecast, protocolo SRT e autenticação.
VERSÃO         : 1.0.0
=====================================================================

Este módulo é a interface pública do streaming no sistema modular.
O StreamingService legado (src/backend/services/streaming_service.py)
é injetado via AppContext para compatibilidade durante a migração.

Roadmap de migração:
    Fase atual (1.0): Fachada sobre o StreamingService legado.
    Fase 2.0:         Código migrado para services/ deste módulo.
    Fase 3.0:         StreamingService legado removido.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Callable, Dict

from PyQt6.QtCore import QObject, pyqtSignal

if TYPE_CHECKING:
    from src.backend.context import AppContext


class StreamingModule(QObject):
    """
    Módulo de Streaming de Rádio.

    Responsabilidades:
        - Gerenciar conexão com servidor Icecast-KH
        - Receber áudio de locutores remotos via protocolo SRT
        - Expor status de conexão e métricas para a UI

    Implementa ModuleProtocol (src/spec/protocols.py).
    """

    # Sinais públicos do módulo
    connectionStateChanged = pyqtSignal(bool)   # (connected: bool)
    errorOccurred = pyqtSignal(str)             # (error_message: str)
    listenerCountChanged = pyqtSignal(int)      # (count: int)
    statsUpdated = pyqtSignal(float, float)     # (bitrate, volume_level)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._context: AppContext | None = None
        self._streaming_service = None  # Injetado via AppContext

    # ── ModuleProtocol ────────────────────────────────────────────────────────

    @property
    def name(self) -> str:
        return "streaming"

    @property
    def version(self) -> str:
        return "1.0.0"

    def initialize(self, context: "AppContext") -> None:
        """
        Inicializa o módulo obtendo o StreamingService do contexto.

        Durante a fase 1.0, o StreamingService ainda vive em
        src/backend/services/streaming_service.py e é passado pelo
        Backend via AppContext.
        """
        self._context = context

        # Obtém o serviço legado via Backend (fachada)
        backend = getattr(context, "backend", None)
        if backend and hasattr(backend, "streaming_service"):
            self._streaming_service = backend.streaming_service

            # Propaga sinais do serviço legado para os sinais deste módulo
            self._streaming_service.statusChanged.connect(
                self.connectionStateChanged.emit
            )
            self._streaming_service.errorOccurred.connect(
                self.errorOccurred.emit
            )
            self._streaming_service.statsUpdated.connect(
                self.statsUpdated.emit
            )

        print(f"[StreamingModule v{self.version}] Inicializado.")

    def shutdown(self) -> None:
        """Encerra o módulo — o StreamingService é encerrado pelo Backend."""
        self._streaming_service = None

    def get_services(self) -> Dict[str, Callable]:
        """Serviços expostos ao AppContext."""
        return {
            "connect": self.connect,
            "disconnect": self.disconnect,
            "is_connected": self.is_connected,
            "send_metadata": self.send_metadata,
            "get_status": self.get_status,
        }

    # ── Interface Pública ─────────────────────────────────────────────────────

    def connect(self, config: Dict[str, Any]) -> bool:
        """
        Inicia a conexão de streaming com o servidor Icecast.

        Args:
            config: Dicionário com configurações de conexão:
                - host (str): Endereço do servidor Icecast
                - port (int): Porta (padrão: 8000)
                - password (str): Senha de autenticação
                - mount (str): Ponto de montagem (ex: '/radio')
                - dispositivo_audio (str): Dispositivo de captura de áudio
                - bitrate (int): Taxa de bits do encoder (padrão: 128)

        Returns:
            True se a conexão foi iniciada com sucesso.
        """
        if not self._streaming_service:
            return False
        try:
            self._streaming_service.connect_stream(config)
            return True
        except Exception as e:
            self.errorOccurred.emit(str(e))
            return False

    def disconnect(self) -> None:
        """Encerra a conexão de streaming."""
        if self._streaming_service:
            self._streaming_service.disconnect_stream()

    def is_connected(self) -> bool:
        """Retorna True se há uma conexão ativa com o servidor."""
        if self._streaming_service:
            return self._streaming_service.isConnected
        return False

    def send_metadata(self, title: str, artist: str = "") -> None:
        """
        Envia metadados da faixa atual para o servidor de streaming.

        Args:
            title: Título da faixa atual.
            artist: Nome do artista (opcional).
        """
        if self._streaming_service and hasattr(self._streaming_service, "update_metadata"):
            self._streaming_service.update_metadata(title, artist)

    def get_status(self) -> Dict[str, Any]:
        """
        Retorna o status atual do streaming.

        Returns:
            Dict com:
                - connected (bool): Estado da conexão
                - last_error (str): Último erro ocorrido (ou '')
                - devices (list): Dispositivos de áudio disponíveis
        """
        if not self._streaming_service:
            return {"connected": False, "last_error": "", "devices": []}
        return {
            "connected": self._streaming_service.isConnected,
            "last_error": getattr(self._streaming_service, "lastError", ""),
            "devices": getattr(self._streaming_service, "availableDevices", []),
        }
