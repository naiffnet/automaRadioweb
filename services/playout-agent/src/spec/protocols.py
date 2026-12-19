"""
=====================================================================
NOME DO MÓDULO : spec/protocols.py
DESCRIÇÃO      : Contratos formais (Protocols) de todos os módulos
                 de negócio do MediaPlayout.
REGRA          : Nenhum módulo deve importar outro diretamente.
                 A comunicação ocorre via AppContext ou sinais Qt.
=====================================================================

Uso:
    from src.spec.protocols import ModuleProtocol, AudioProvider

    class MinhaClasse:
        def satisfaz_contrato(self, obj) -> bool:
            return isinstance(obj, ModuleProtocol)
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Callable, Dict, List, Protocol, runtime_checkable

if TYPE_CHECKING:
    pass


# ──────────────────────────────────────────────────────────────────────────────
# PROTOCOL BASE — Todo módulo de negócio DEVE implementar.
# ──────────────────────────────────────────────────────────────────────────────

@runtime_checkable
class ModuleProtocol(Protocol):
    """
    Contrato base para todos os módulos de negócio do MediaPlayout.

    Um "módulo de negócio" representa uma funcionalidade completa e
    plugável (Core, News, AIVoice, Scheduler, Streaming, Station).

    Invariantes:
        - `name` deve ser único em todo o sistema.
        - `initialize()` deve ser idempotente (pode ser chamado uma vez).
        - `shutdown()` deve liberar todos os recursos (threads, sockets, etc.).
        - `get_services()` retorna apenas callables públicos e estáveis.
    """

    @property
    def name(self) -> str:
        """Identificador único do módulo (ex: 'core', 'news', 'ai_voice')."""
        ...

    @property
    def version(self) -> str:
        """Versão semântica do módulo (ex: '1.0.0')."""
        ...

    def initialize(self, context: Any) -> None:
        """
        Inicializa o módulo com o contexto da aplicação.

        Args:
            context: AppContext compartilhado da aplicação.

        Deve ser chamado UMA VEZ após o registro no AppContext.
        """
        ...

    def shutdown(self) -> None:
        """
        Encerra o módulo liberando todos os recursos.

        Chamado durante o encerramento do aplicativo ou ao desregistrar
        o módulo do AppContext. Deve ser seguro para chamar múltiplas vezes.
        """
        ...

    def get_services(self) -> Dict[str, Callable]:
        """
        Retorna os serviços públicos que este módulo expõe.

        Returns:
            Dict onde a chave é o nome do serviço (str) e o valor é o callable.
            Exemplo: {'get_news': self._get_news, 'update_cache': self._update}

        Os serviços são registrados automaticamente no AppContext
        com o prefixo '{module.name}.{service_name}'.
        """
        ...


# ──────────────────────────────────────────────────────────────────────────────
# PROTOCOLS DE DOMÍNIO — Contratos específicos por área funcional.
# ──────────────────────────────────────────────────────────────────────────────

@runtime_checkable
class AudioProvider(Protocol):
    """
    Contrato para qualquer componente que forneça áudio para reprodução.

    Implementado por: itens de playlist, notícias com TTS, vinhetas.
    """

    def get_audio_path(self) -> str:
        """Retorna o caminho absoluto do arquivo de áudio."""
        ...

    def get_duration_ms(self) -> int:
        """Retorna a duração do áudio em milissegundos. -1 se desconhecida."""
        ...


@runtime_checkable
class ContentProvider(Protocol):
    """
    Contrato para módulos que fornecem conteúdo textual (para TTS ou exibição).

    Implementado por: NewsModule, WeatherForecast, HistoryNarrator.
    """

    def get_content(self) -> str:
        """Retorna o texto principal do conteúdo."""
        ...

    def get_title(self) -> str:
        """Retorna o título/manchete do conteúdo."""
        ...


@runtime_checkable
class TTSEngine(Protocol):
    """
    Contrato para backends de síntese de voz (Text-to-Speech).

    Implementado por: PiperBackend, KokoroBackend, EdgeTTSBackend.
    """

    def synthesize(self, text: str, output_path: str, **kwargs) -> bool:
        """
        Sintetiza o texto e salva o áudio no caminho especificado.

        Args:
            text: Texto a ser sintetizado.
            output_path: Caminho de destino do arquivo .wav/.mp3.
            **kwargs: Parâmetros opcionais (speed, pitch, voice_id, etc.).

        Returns:
            True se a síntese foi bem-sucedida, False caso contrário.
        """
        ...

    def get_available_voices(self) -> List[Dict[str, str]]:
        """
        Retorna lista de vozes disponíveis neste backend.

        Returns:
            Lista de dicts com chaves: 'id', 'name', 'language', 'gender'.
        """
        ...


@runtime_checkable
class PlayerInterface(Protocol):
    """
    Contrato para controladores de reprodução de áudio.

    Implementado por: PlayerController, AudioEngine.
    """

    def play(self) -> None:
        """Inicia ou retoma a reprodução."""
        ...

    def pause(self) -> None:
        """Pausa a reprodução sem descarregar o arquivo."""
        ...

    def stop(self) -> None:
        """Para a reprodução e descarrega o arquivo."""
        ...

    def load(self, path: str) -> bool:
        """
        Carrega um arquivo de áudio para reprodução.

        Args:
            path: Caminho absoluto do arquivo de áudio.

        Returns:
            True se o arquivo foi carregado com sucesso.
        """
        ...

    def seek(self, position_ms: int) -> None:
        """
        Salta para uma posição no áudio.

        Args:
            position_ms: Posição em milissegundos.
        """
        ...

    def get_position(self) -> int:
        """Retorna a posição atual em milissegundos."""
        ...

    def get_duration(self) -> int:
        """Retorna a duração total em milissegundos. -1 se desconhecida."""
        ...


@runtime_checkable
class StreamingProvider(Protocol):
    """
    Contrato para serviços de streaming de rádio ao vivo.

    Implementado por: IcecastService, StreamingModule.
    """

    def connect(self, host: str, port: int, password: str) -> bool:
        """
        Conecta ao servidor de streaming.

        Returns:
            True se a conexão foi estabelecida com sucesso.
        """
        ...

    def disconnect(self) -> None:
        """Encerra a conexão de streaming."""
        ...

    def is_connected(self) -> bool:
        """Retorna True se há uma conexão ativa com o servidor."""
        ...

    def send_metadata(self, title: str, artist: str = "") -> None:
        """
        Envia metadados da faixa atual para o servidor de streaming.

        Args:
            title: Título da faixa atual.
            artist: Nome do artista (opcional).
        """
        ...


@runtime_checkable
class SchedulerEventProtocol(Protocol):
    """
    Contrato para eventos agendados do Scheduler.

    Cada evento do agendador deve implementar este protocolo.
    """

    @property
    def event_id(self) -> str:
        """Identificador único do evento (UUID)."""
        ...

    @property
    def trigger_time(self) -> str:
        """Horário de disparo no formato HH:MM (ex: '08:00')."""
        ...

    @property
    def event_type(self) -> str:
        """Tipo do evento: 'news', 'ai_voice', 'file', 'command'."""
        ...

    def execute(self) -> None:
        """Executa a ação do evento."""
        ...
