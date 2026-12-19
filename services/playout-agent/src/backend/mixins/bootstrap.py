"""
=====================================================================
NOME DO MÓDULO : mixins/bootstrap.py
DESCRIÇÃO      : Mixin responsável pela inicialização de todos os
                 serviços e módulos do Backend.
                 Extrai o __init__ monolítico para manter backend.py
                 abaixo do limite de 600 linhas.
REGRA          : Este mixin NÃO deve emitir sinais. Apenas instanciar
                 e conectar serviços.
=====================================================================
"""

from __future__ import annotations

from PyQt6.QtCore import QTimer


class BackendBootstrapMixin:
    """
    Mixin de inicialização do Backend.

    Responsável por orquestrar a criação de todos os serviços,
    controladores e módulos de negócio em uma sequência segura.

    Ordem de boot:
        1. SettingsService (configurações, sem dependências)
        2. AppContext (barramento de serviços)
        3. _setup_modules() (módulos de negócio via AppContext)
        4. Serviços de áudio (AudioEngineer, PlayerController, PlaylistManager)
        5. Serviços de domínio (History, Ranking, Metadata, Explorer, etc.)
        6. Controladores especializados (Audio, Cartridge, Scheduler, News, AI)
        7. Estado interno e variáveis de controle
        8. Timers de monitoramento
        9. Conexões de sinais (via BackendLifecycleMixin._setup_connections)
       10. Configurações iniciais (via BackendLifecycleMixin._apply_initial_settings)
    """

    def _bootstrap(self) -> None:
        """
        Ponto de entrada do bootstrap. Chamado por Backend.__init__().
        Executa as 10 fases de inicialização em sequência segura.
        """
        self._bootstrap_settings()
        self._bootstrap_audio()
        self._bootstrap_domain_services()
        self._bootstrap_controllers()
        self._bootstrap_state()
        self._bootstrap_timers()
        # As fases 9 e 10 são chamadas pelo Backend.__init__ após _bootstrap()
        # para garantir que todas as dependências já existam.

    def _bootstrap_settings(self) -> None:
        """Fase 1: Serviços de configuração e contexto."""
        from src.backend.context import AppContext
        from src.backend.services.settings_service import SettingsService

        self.settings_service = SettingsService()
        self._settings = self.settings_service.all_settings
        self._context = AppContext(self)
        self._context.register_service("settings", self.settings_service)
        self._context.register_service("settings.get", self.settings_service.get)

        # Registra módulos de negócio no contexto
        self._setup_modules()

    def _bootstrap_audio(self) -> None:
        """Fase 2: Serviços de áudio (AudioEngineer, Player, Playlist)."""
        from src.audio.engineer import AudioEngineer
        from src.backend.controllers.player_controller import PlayerController
        from src.backend.controllers.playlist_manager import PlaylistManager
        from src.backend.models import PlaylistModel

        self.audio_engineer = AudioEngineer()
        self.player = PlayerController(engineer=self.audio_engineer)
        self.playlist = PlaylistManager()
        self.playlist_model = PlaylistModel()

    def _bootstrap_domain_services(self) -> None:
        """Fase 3: Serviços de domínio (History, Ranking, Metadata, etc.)."""
        from src.backend.services import (
            BedManagerService,
            CartridgeService,
            ExplorerService,
            HistoryService,
            MediaIndexService,
            MetadataService,
            RankingService,
            SyncService,
            UserService,
        )
        from src.modules.scheduler.module import SchedulerModule
        from src.backend.services.ai_service import AIService
        from src.backend.services.network_service import NetworkService
        from src.backend.services.streaming_service import StreamingService
        from src.backend.station import StationService
        from src.modules.ai_voice.services.voice_service import VoiceEngine

        self.history = HistoryService()

        self.ranking = RankingService()
        self.ranking.changed.connect(self.rankingChanged.emit)

        self.metadata_service = MetadataService()
        # Injeção para Ranking Slots (v38.0) e Rating (v42.0)
        self.playlist._ranking_service = self.ranking
        self.playlist._metadata_service = self.metadata_service

        self.explorer = ExplorerService()
        self.indexer = MediaIndexService()
        self.station_service = StationService()
        self.voice_engine = VoiceEngine()

        self.ai_service = AIService(
            self.player,
            self.playlist,
            self.settings_service,
            self.voice_engine,
            context=self._context
        )

        self.bed_manager = BedManagerService()
        self.user_service = UserService()
        self.cartridge = CartridgeService(parent=self)
        self.sync_service = SyncService(self)
        self.network_service = NetworkService()
        self.streaming_service = StreamingService()

        # Serviço de Cache Rotativo (RaaS Cloud)
        from src.backend.services.cache_service import CacheService
        self.cache_service = CacheService(self)

        # Registra serviços de metadata no contexto
        self._context.register_service("metadata", self.metadata_service.get_rating)
        self._context.register_service("set_rating", self.metadata_service.set_rating)

    def _bootstrap_controllers(self) -> None:
        """Fase 4: Controladores especializados (delegados do Backend)."""
        from src.backend.controllers import (
            AIController,
            AudioController,
            CartridgeController,
            NewsController,
            SchedulerController,
        )

        self._audio_ctrl = AudioController(
            self.player, self.playlist, self.audio_engineer,
            context=self._context
        )
        self._cartridge_ctrl = CartridgeController(
            self.player, self.cartridge, self.audio_engineer,
            context=self._context
        )
        self._scheduler_ctrl = SchedulerController(
            self.scheduler, context=self._context
        )

        news_module = self._context.get_module("news")
        self.news_module = news_module
        self.news_cache = news_module.cache_service if news_module else None

        self._news_ctrl = NewsController(
            self.news_cache,
            self.voice_engine,
            self.settings_service,
            context=self._context
        )
        self._ai_ctrl = AIController(
            self.voice_engine,
            self.player,
            self.ai_service,
            self.settings_service,
            context=self._context
        )

    def _bootstrap_state(self) -> None:
        """Fase 5: Estado interno e variáveis de controle."""
        self._init_progress = 0
        self._explorer_path = self.settings_service.get("masterFolder", "")

        # Fallback para pasta padrão se vazia (correção para configs legadas)
        if not self._explorer_path:
            self._explorer_path = "D:/RME OK"
            self.settings_service.save({"masterFolder": self._explorer_path})
            print(f"[Backend] MasterFolder inicializada automaticamente para: {self._explorer_path}")

        self._controls_locked = False
        self._current_track = ""
        self._current_artist = ""
        self._current_album = ""
        self._current_genre = ""
        self._current_year = ""
        self._news_updating = False
        self._is_locutor_mode = False

        # Variáveis de Sequenciamento (Mixers)
        self._current_outro_ms = 0
        self._segue_triggered = False
        self._last_dead_air_skip = 0
        self._is_news_active = False
        self._is_original_audio = False
        self._current_news_id = None
        self._overlay_ticks = 0

    def _bootstrap_timers(self) -> None:
        """Fase 6: Timers de monitoramento."""
        self._overlay_timer = QTimer(self)
        self._post_news_timer = QTimer(self)
        self._post_news_timer.setSingleShot(True)
        self._post_news_timer.timeout.connect(self._finalize_news_sequence)

    def _bootstrap_signal_connections(self) -> None:
        """
        Fase 7: Conexões de sinais entre serviços e o Backend.

        Chamado por Backend.__init__() APÓS _bootstrap() para garantir
        que todos os serviços já foram instanciados.
        """
        # Conecta troca de usuário
        self.user_service.userLoggedIn.connect(self._handle_user_login)

        # Conecta dispositivos de áudio para reatividade total
        self.player.inputDevicesChanged.connect(self.inputDevicesChanged.emit)
        self.player.outputDevicesChanged.connect(self.outputDevicesChanged.emit)

        # Conecta erros de streaming
        self.streaming_service.errorOccurred.connect(self.streamingErrorChanged.emit)
