"""
=====================================================================
NOME DO MÓDULO : spec/events.py
DESCRIÇÃO      : Catálogo centralizado de todos os sinais (eventos)
                 do sistema MediaPlayout.
REGRA          : Todo novo sinal criado no sistema deve ser registrado
                 aqui com nome, módulo de origem e assinatura.
=====================================================================

Este arquivo é DOCUMENTAÇÃO — não é importado em runtime.
Serve como referência única para:
  - Desenvolvedores Python
  - Desenvolvedores QML (lado cliente)
  - Desenvolvedores do App Cliente WebSocket (remoto)
  - IAs que precisam entender o sistema de comunicação
"""

from __future__ import annotations

# ──────────────────────────────────────────────────────────────────────────────
# CATÁLOGO DE EVENTOS — Organizado por módulo de origem.
# ──────────────────────────────────────────────────────────────────────────────

EVENTS_CATALOG = {

    # ─────────────────────────────────────────────────────────────────────────
    # MÓDULO: BACKEND (sinais globais expostos para QML)
    # Arquivo: src/backend/backend.py
    # ─────────────────────────────────────────────────────────────────────────
    "backend": {
        "playlistChanged": {
            "signature": "() -> void",
            "description": "Emitido quando itens da playlist são adicionados, removidos ou reordenados.",
            "consumers": ["PlaylistView.qml", "MainContent.qml"],
        },
        "playerStateChanged": {
            "signature": "() -> void",
            "description": "Emitido quando o estado do player muda (play/pause/stop).",
            "consumers": ["Controls.qml", "Header.qml"],
        },
        "currentTrackChanged": {
            "signature": "() -> void",
            "description": "Emitido quando a faixa ativa muda.",
            "consumers": ["NowPlaying.qml"],
        },
        "playPositionChanged": {
            "signature": "() -> void",
            "description": "Emitido periodicamente com a posição de reprodução atual.",
            "consumers": ["ProgressBar.qml"],
        },
        "historyChanged": {
            "signature": "() -> void",
            "description": "Emitido quando uma nova faixa é adicionada ao histórico de reprodução.",
            "consumers": ["HistoryTab.qml"],
        },
        "cartridgeChanged": {
            "signature": "() -> void",
            "description": "Emitido quando a cartucheira é modificada.",
            "consumers": ["CartridgePanel.qml"],
        },
        "settingsChanged": {
            "signature": "() -> void",
            "description": "Emitido quando qualquer configuração é salva.",
            "consumers": ["SettingsDialog.qml", "VolumeControl.qml"],
        },
        "rankingChanged": {
            "signature": "() -> void",
            "description": "Emitido quando a lista de ranking de músicas é atualizada.",
            "consumers": ["RankingTab.qml"],
        },
        "explorerPathChanged": {
            "signature": "() -> void",
            "description": "Emitido quando o diretório do explorador de arquivos muda.",
            "consumers": ["FileExplorer.qml"],
        },
        "prelistenStarted": {
            "signature": "(path: str) -> void",
            "description": "Emitido quando a pré-escuta de um arquivo começa. Carrega o caminho.",
            "consumers": ["FileExplorer.qml"],
        },
        "prelistenEnded": {
            "signature": "() -> void",
            "description": "Emitido quando a pré-escuta termina.",
            "consumers": ["FileExplorer.qml"],
        },
        "eventsChanged": {
            "signature": "() -> void",
            "description": "Emitido quando o agendador tem seus eventos alterados.",
            "consumers": ["SchedulerTab.qml"],
        },
        "controlsLockedChanged": {
            "signature": "(locked: bool) -> void",
            "description": "Emitido quando os controles são bloqueados/desbloqueados (modo locutor).",
            "consumers": ["Controls.qml"],
        },
        "newsUpdatingChanged": {
            "signature": "(is_updating: bool) -> void",
            "description": "Emitido quando o status de atualização de notícias muda.",
            "consumers": ["NewsTab.qml"],
        },
        "initProgressChanged": {
            "signature": "() -> void",
            "description": "Emitido durante a inicialização do backend para mostrar progresso.",
            "consumers": ["SplashScreen.qml"],
        },
        "aiSpeechSpeedChanged": {
            "signature": "(speed: float) -> void",
            "description": "Emitido quando a velocidade de fala da IA é alterada.",
            "consumers": ["AISettings.qml"],
        },
        "aiSpeechPitchChanged": {
            "signature": "(pitch: float) -> void",
            "description": "Emitido quando o pitch de fala da IA é alterado.",
            "consumers": ["AISettings.qml"],
        },
        "locutorModeChanged": {
            "signature": "(active: bool) -> void",
            "description": "Emitido quando o modo locutor (ao vivo) é ativado/desativado.",
            "consumers": ["Header.qml", "Controls.qml"],
        },
        "weatherCityChanged": {
            "signature": "(city: str) -> void",
            "description": "Emitido quando a cidade de previsão do tempo é alterada.",
            "consumers": ["WeatherWidget.qml"],
        },
        "overlayTrackFinished": {
            "signature": "() -> void",
            "description": "Emitido quando o overlay (locução/notícia) termina de tocar.",
            "consumers": ["Backend (interno) → retoma música principal"],
        },
        "overlayProgress": {
            "signature": "(progress: float) -> void",
            "description": "Emitido com o progresso de reprodução do overlay (0.0 a 1.0).",
            "consumers": ["NewsOverlayBar.qml"],
        },
        "overlayDuration": {
            "signature": "(duration_ms: int) -> void",
            "description": "Emitido com a duração total do overlay em ms.",
            "consumers": ["NewsOverlayBar.qml"],
        },
        "overlayElapsed": {
            "signature": "(elapsed_ms: int) -> void",
            "description": "Emitido com o tempo decorrido do overlay em ms.",
            "consumers": ["NewsOverlayBar.qml"],
        },
        "overlayTTSReady": {
            "signature": "(path: str, category: str) -> void",
            "description": "Emitido quando o arquivo TTS está pronto para reprodução. category: 'news_manual'|'announcement'.",
            "consumers": ["Backend (interno) → roteia para player correto"],
        },
        "overlayRequested": {
            "signature": "(text: str, news_items: list, category: str) -> void",
            "description": "Emitido para solicitar síntese TTS de um bloco de conteúdo.",
            "consumers": ["AIController (interno)"],
        },
        "bedsChanged": {
            "signature": "() -> void",
            "description": "Emitido quando a lista de News Beds (músicas de fundo para notícias) muda.",
            "consumers": ["BedSettings.qml"],
        },
        "newsUpdated": {
            "signature": "() -> void",
            "description": "Emitido quando o cache de notícias é atualizado com novos dados.",
            "consumers": ["NewsTab.qml"],
        },
        "cartridgeActiveIndexChanged": {
            "signature": "(index: int) -> void",
            "description": "Emitido quando um slot da cartucheira começa a tocar.",
            "consumers": ["CartridgePanel.qml"],
        },
        "cartridgeProgressChanged": {
            "signature": "(progress: float) -> void",
            "description": "Emitido com o progresso do slot ativo da cartucheira (0.0 a 1.0).",
            "consumers": ["CartridgePanel.qml"],
        },
        "inputDevicesChanged": {
            "signature": "() -> void",
            "description": "Emitido quando a lista de dispositivos de entrada de áudio muda.",
            "consumers": ["AudioSettings.qml"],
        },
        "outputDevicesChanged": {
            "signature": "() -> void",
            "description": "Emitido quando a lista de dispositivos de saída de áudio muda.",
            "consumers": ["AudioSettings.qml"],
        },
        "streamingErrorChanged": {
            "signature": "(error_msg: str) -> void",
            "description": "Emitido quando ocorre um erro no streaming Icecast.",
            "consumers": ["StreamingStatus.qml"],
        },
        "eventFileSelected": {
            "signature": "(path: str) -> void",
            "description": "Emitido quando o usuário seleciona um arquivo para um evento agendado.",
            "consumers": ["SchedulerTab.qml"],
        },
        "logoFileSelected": {
            "signature": "(path: str) -> void",
            "description": "Emitido quando o usuário seleciona uma logo para a estação.",
            "consumers": ["StationSettings.qml"],
        },
        "masterFolderSelected": {
            "signature": "(path: str) -> void",
            "description": "Emitido quando o usuário seleciona a pasta principal de músicas.",
            "consumers": ["FileExplorer.qml", "Backend (interno)"],
        },
    },

    # ─────────────────────────────────────────────────────────────────────────
    # MÓDULO: NEWS
    # Arquivo: src/modules/news/module.py
    # ─────────────────────────────────────────────────────────────────────────
    "news": {
        "newsUpdated": {
            "signature": "() -> void",
            "description": "Emitido quando o cache de notícias é atualizado.",
            "propagation": "→ Backend.newsUpdated → QML",
        },
        "updateStarted": {
            "signature": "() -> void",
            "description": "Emitido quando o scraping de notícias começa.",
            "propagation": "→ Backend.newsUpdatingChanged(True) → QML",
        },
        "updateFinished": {
            "signature": "() -> void",
            "description": "Emitido quando o scraping de notícias termina.",
            "propagation": "→ Backend.newsUpdatingChanged(False) → QML",
        },
    },

    # ─────────────────────────────────────────────────────────────────────────
    # MÓDULO: CORE
    # Arquivo: src/modules/core/module.py
    # ─────────────────────────────────────────────────────────────────────────
    "core": {
        "trackStarted": {
            "signature": "(path: str) -> void",
            "description": "Emitido quando uma nova faixa começa a tocar no player principal.",
        },
        "trackEnded": {
            "signature": "() -> void",
            "description": "Emitido quando a faixa atual termina. O Backend avança a playlist.",
        },
        "positionChanged": {
            "signature": "(position_ms: int) -> void",
            "description": "Emitido periodicamente com a posição de reprodução.",
        },
        "overlayStarted": {
            "signature": "(path: str) -> void",
            "description": "Emitido quando o player de overlay começa a tocar.",
        },
        "overlayEnded": {
            "signature": "() -> void",
            "description": "Emitido quando o overlay termina.",
        },
        "bedStarted": {
            "signature": "() -> void",
            "description": "Emitido quando a music bed (fundo) começa.",
        },
        "bedEnded": {
            "signature": "() -> void",
            "description": "Emitido quando a music bed para.",
        },
    },

    # ─────────────────────────────────────────────────────────────────────────
    # MÓDULO: AI VOICE
    # Arquivo: src/modules/ai_voice/module.py
    # ─────────────────────────────────────────────────────────────────────────
    "ai_voice": {
        "speechReady": {
            "signature": "(path: str, category: str) -> void",
            "description": "Emitido quando o arquivo de voz TTS está gerado e pronto.",
        },
        "speechFailed": {
            "signature": "(error: str) -> void",
            "description": "Emitido quando a síntese falha.",
        },
    },

    # ─────────────────────────────────────────────────────────────────────────
    # MÓDULO: SCHEDULER
    # Arquivo: src/modules/scheduler/module.py
    # ─────────────────────────────────────────────────────────────────────────
    "scheduler": {
        "eventTriggered": {
            "signature": "(event_data: dict) -> void",
            "description": "Emitido quando um evento agendado é disparado pelo horário.",
        },
        "eventsUpdated": {
            "signature": "() -> void",
            "description": "Emitido quando a lista de eventos agendados é modificada.",
        },
    },

    # ─────────────────────────────────────────────────────────────────────────
    # MÓDULO: STREAMING (futuro)
    # Arquivo: src/modules/streaming/module.py
    # ─────────────────────────────────────────────────────────────────────────
    "streaming": {
        "connectionStateChanged": {
            "signature": "(connected: bool) -> void",
            "description": "Emitido quando o estado de conexão com o Icecast muda.",
        },
        "errorOccurred": {
            "signature": "(error_msg: str) -> void",
            "description": "Emitido quando ocorre um erro de streaming.",
        },
        "listenerCountChanged": {
            "signature": "(count: int) -> void",
            "description": "Emitido quando o número de ouvintes conectados muda.",
        },
    },
}


# ──────────────────────────────────────────────────────────────────────────────
# WEBSOCKET EVENT MAP — Para o App Cliente Remoto
# Cada sinal Qt tem um equivalente WebSocket para o App de controle remoto.
# ──────────────────────────────────────────────────────────────────────────────

WEBSOCKET_EVENT_MAP = {
    # Qt Signal               → WebSocket event name
    "backend.playerStateChanged":   "player:state_changed",
    "backend.currentTrackChanged":  "player:track_changed",
    "backend.playPositionChanged":  "player:position_changed",
    "backend.playlistChanged":      "playlist:changed",
    "backend.newsUpdated":          "news:updated",
    "backend.streamingErrorChanged": "streaming:error",
    "core.trackEnded":              "player:track_ended",
    "core.overlayEnded":            "player:overlay_ended",
    "streaming.connectionStateChanged": "streaming:connection_changed",
    "streaming.listenerCountChanged":   "streaming:listeners_changed",
}
