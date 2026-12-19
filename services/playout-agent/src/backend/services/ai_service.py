"""
=====================================================================
NOME DO MÓDULO: AIService
DESCRIÇÃO: Orquestrador da lógica de IA (Anúncios, Notícias, Voz).
RESPONSABILIDADE: Decidir quando intervir e como gerar falas.
=====================================================================
"""

import os
import time

from PyQt6.QtCore import QObject, pyqtSignal

from src.modules.ai_voice.modules import (
    HistoryNarrator,
    MusicBlock,
    NewsHour,
    SongAnnouncer,
    WeatherForecast,
    WhatsAppReader,
)
from src.utils import get_metadata


class AIService(QObject):
    announcementReady = pyqtSignal(str, str) # Path, Categoria
    preparingChanged = pyqtSignal()          # começou/terminou a geração da voz de um item manual
    _composed = pyqtSignal(str, str)         # composição (vinhetas + fundo) pronta, volta à thread da tela
    COMPOSABLE = ("weather", "timecheck")

    def __init__(self, player, playlist, settings_svc, voice_engine, context=None):
        super().__init__()
        self.player = player
        self.playlist = playlist
        self.settings = settings_svc
        self.voice_engine = voice_engine
        self._context = context

        # Pega o serviço de notícias do contexto se disponível
        if self._context:
            self.news_module = self._context.get_module("news")
            self.news_cache = self.news_module.cache_service if hasattr(self.news_module, 'cache_service') else None
        else:
            self.news_cache = None

        # Instancia módulos de IA
        self.song_announcer = SongAnnouncer(self.settings)
        self.news_hour = NewsHour(self.settings, news_cache=self.news_cache)
        self.weather = WeatherForecast(self.settings)
        self.music_block = MusicBlock(self.settings)
        self.history = HistoryNarrator(self.settings)
        self.whatsapp = WhatsAppReader(self.settings)

        self._pending_idx = -1
        self._current_category = ""
        # Item manual cuja voz está sendo gerada: (tipo, índice, categoria) ou None
        self._preparing = None
        # Pré-geração: a voz do item de IA que virou o PRÓXIMO é feita enquanto a música toca
        self._prepared = {}             # tipo -> (caminho do áudio, hora em que ficou pronto)
        self._prepare_inflight = None   # tipo sendo pré-gerado agora
        self._waiting = None            # (tipo, índice, categoria) que chegou ao ar antes da pré-geração acabar
        from PyQt6.QtCore import QTimer
        self._prepare_timer = QTimer(self); self._prepare_timer.setSingleShot(True); self._prepare_timer.setInterval(800)
        self._prepare_timer.timeout.connect(self.prepare_upcoming)
        if hasattr(self.playlist, "changed"):
            self.playlist.changed.connect(self._prepare_timer.start)
        self._composed.connect(self._handle_ready)
        self._compose_on = True
        self._setup_connections()

    def _setup_connections(self):
        self.voice_engine.synthesisComplete.connect(self._on_synthesis_complete)
        if hasattr(self.voice_engine, "synthesisError"):
            self.voice_engine.synthesisError.connect(self._on_synthesis_error)

    def preparing_index(self) -> int:
        """Índice da playlist cuja voz ainda está sendo gerada (-1 se nenhum)."""
        return self._preparing[1] if self._preparing else -1

    def _set_preparing(self, value):
        if value != self._preparing:
            self._preparing = value
            self.preparingChanged.emit()

    def start(self):
        """Inicia serviços de IA em background"""
        if self.settings.get("weatherEnabled", True):
            self.weather.startAutoUpdate()

    def handle_track_ended(self) -> bool:
        """
        Decide o que fazer após o fim de uma música.
        Retorna True se uma intervenção de IA foi iniciada.
        """
        if not self.settings.get("aiEnabled", True): 
            print("[AIService] IA Geral está desativada. Pulando intervenção.")
            return False

        next_idx = self.playlist.get_next_index()
        if next_idx < 0: return False

        # Verifica se o próximo item pertence à categoria música
        # Se for vinheta, carimbo, etc., a IA não deve fazer o anúncio
        next_item = self.playlist.items[next_idx]
        category_of_item = next_item.get('category', 'musica')
        if category_of_item != 'musica':
            print(f"[AIService] Próxima faixa não é música (categoria: {category_of_item}). Silenciando locução da IA.")
            return False

        # RESOLVE O CAMINHO REAL ANTES DE QUALQUER COISA 🎯
        # Isso garante que a IA saiba exatamente o que virá a seguir, mesmo em pastas aleatórias
        resolved_path = self.playlist.resolve_path(next_idx)
        if not resolved_path: return False

        # Pega metadados reais do arquivo sorteado
        meta = get_metadata(resolved_path)
        artist = meta.get('artist', 'Desconhecido')
        title = meta.get('title', os.path.basename(resolved_path))

        announcement_text = ""
        category = "songs"

        # 1. Bloco Musical
        upcoming = self.playlist.items[next_idx : next_idx + 3]
        if self.music_block.shouldAnnounceBlock(self.playlist.songs_played_in_block, len(upcoming)):
            announcement_text = self.music_block.generateBlockIntro(upcoming)
            category = "music_block"

        # 2. História (Chance)
        elif self.settings.get("historyNarratorEnabled", True):
            import random
            if random.randint(1, 100) <= self.settings.get("historyNarratorChance", 20):
                announcement_text = self.history.getFact(artist) or self.history.getGenericFact()
                category = "history"

        # 3. WhatsApp
        elif self.settings.get("whatsappAutoRead", True) and self.whatsapp.queueCount > 0:
            announcement_text = self.whatsapp.getNextScript()
            category = "whatsapp"

        # 4. Anúncio Padrão
        if not announcement_text:
            announcement_text = self.song_announcer.generate(artist, title)

        if announcement_text:
            self._pending_idx = next_idx
            self._pending_path = resolved_path # GUARDA O CAMINHO REAL 📍
            self._current_category = category

            # Busca configurações específicas por categoria (voz e velocidade), com fallback para o global
            lookup_cat = "songs" if category == "music_block" else category

            voice = self.settings.get(f"{lookup_cat}Voice", self.song_announcer.voiceId)
            speed = self.settings.get(f"{lookup_cat}Speed", 0.0)

            print(f"[AIService] Gerando anúncio ({category}) para: {artist} - {title}")
            self.voice_engine.synthesize(announcement_text, voice, category, speed_override=speed)
            return True

        return False

    PREPARABLE = ("weather", "news", "noticias", "history")
    _prepare_inflight = None   # padrões de classe: objetos criados sem __init__ (testes) continuam válidos
    _waiting = None

    def _prepared_map(self) -> dict:
        return self.__dict__.setdefault("_prepared", {})
    PREPARED_MAX_AGE_S = 20 * 60   # previsão pronta há mais de 20 min é refeita (temperatura velha)

    def _task_script(self, task_type: str, index: int):
        """(texto, categoria, voz, velocidade) de um item de IA da playlist."""
        text, category = "", task_type
        if task_type == "weather":
            text = self.weather.getManualWeatherScript()
        elif task_type in ("noticias", "news"):
            text = self.news_hour.generateScript()
            category = "noticias"
        elif task_type == "timecheck":
            from datetime import datetime
            now, d = datetime.now(), getattr(self.weather, "_weather_cache", None)
            if now.hour % 12 == 1:   # "São 1 horas" -> "É uma hora"
                text = "É uma hora" + (f" e {now.minute} minutos." if now.minute else " em ponto.")
            else:
                text = f"São {self.weather._format_hour_natural(now.hour, now.minute)}."
            if d and self.settings.get("timecheckTemp", True):
                text += f" {d.temp} graus em {d.city}."
        elif task_type == "history":
            artist = ""
            if index + 1 < len(self.playlist.items):
                artist = self.playlist.items[index + 1].get('artist', '')
            text = self.history.getFact(artist) or self.history.getGenericFact()
        lookup_cat = "songs" if category in ["music_block", "songs"] else category
        voice = self.settings.get(f"{lookup_cat}Voice", self.song_announcer.voiceId)
        speed = self.settings.get(f"{lookup_cat}Speed", 0.0)
        return text, category, voice, speed

    def prepare_upcoming(self):
        """Gera já a voz do próximo item, se ele for previsão/notícias/curiosidade."""
        try:
            idx = self.playlist.peek_next_index() if hasattr(self.playlist, "peek_next_index") else -1
            if idx < 0 or idx >= len(self.playlist.items): return
            item = self.playlist.items[idx]
            if not isinstance(item, dict) or item.get("type") != "ai_task": return
            task = str(item.get("path", "")).split("://")[-1]
            if task not in self.PREPARABLE or task in self._prepared_map() or self._prepare_inflight == task: return
            if self._preparing and self._preparing[0] == task: return
            text, category, voice, speed = self._task_script(task, idx)
            if not text: return
            self._prepare_inflight = task
            print(f"[AIService] Pré-gerando voz do próximo item ({task}) com {voice}")
            self.voice_engine.synthesize(text, voice, f"pre_{task}", speed_override=speed)
        except Exception as e:
            print(f"[AIService] Pré-geração falhou: {e}")
            self._prepare_inflight = None

    def process_manual_task(self, uri: str, index: int) -> bool:
        """Processa uma tarefa de IA disparada manualmente pela playlist"""
        if not uri.startswith("ai_task://"): return False

        task_type = uri.split("://")[1] if "://" in uri else ""

        # A voz deste item já está sendo gerada: um segundo clique não pode
        # gerar (e tocar) a mesma locução duas vezes.
        if self._preparing and self._preparing[0] == task_type:
            print(f"[AIService] Voz de '{task_type}' já está sendo gerada; pedido repetido ignorado.")
            return True

        next_idx = index + 1 if index + 1 < len(self.playlist.items) else -1
        category = "noticias" if task_type in ("noticias", "news") else task_type

        # 1. Voz já pré-gerada enquanto a música anterior tocava: entra na hora
        prep = self._prepared_map().pop(task_type, None)
        if prep and time.time() - prep[1] < self.PREPARED_MAX_AGE_S and os.path.exists(prep[0]):
            self._pending_idx, self._current_category = next_idx, category
            print(f"[AIService] Usando voz pré-gerada de '{task_type}' (sem espera)")
            from PyQt6.QtCore import QTimer
            QTimer.singleShot(0, lambda p=prep[0], c=category: self.announcementReady.emit(p, c))
            return True

        # 2. Pré-geração ainda em andamento: espera ela terminar em vez de gerar de novo
        if self._prepare_inflight == task_type:
            self._pending_idx, self._current_category = next_idx, category
            self._waiting = (task_type, index, category)
            self._set_preparing((task_type, index, category))
            print(f"[AIService] Aguardando a pré-geração de '{task_type}' terminar")
            return True

        # 3. Sem pré-geração: gera agora (como antes)
        text, category, voice, speed = self._task_script(task_type, index)
        if text:
            self._pending_idx = next_idx
            self._current_category = category
            print(f"[AIService] Sintetizando manual ({category}) com voz: {voice}, velocidade: {speed}")
            self._set_preparing((task_type, index, category))
            self.voice_engine.synthesize(text, voice, category, speed_override=speed)
            return True

        return False

    _preview_busy = False   # Ouvir da janela de composição em andamento (spinner)

    def preview_composition(self, prefix: str):
        """Botão Ouvir da janela de composição: gera e toca na pré-escuta (não vai ao ar)."""
        text, _, voice, speed = self._task_script(prefix, -1)
        if text:
            self._preview_busy = True
            self.voice_engine.synthesize(text, voice, f"preview_{prefix}", speed_override=speed)

    def preview_voice(self, voice: str, speed: float):
        """▶ ao lado da voz: texto padrão, sem vinhetas nem fundo."""
        self._preview_busy = True
        self.voice_engine.synthesize("Olá! Esta é a voz que vai falar na sua rádio. Boa programação, e fique com a gente!",
                                     voice, "preview_voice", speed_override=speed)

    def _on_synthesis_complete(self, audio_path, category):
        cat = category or ""
        base = cat.split("_", 1)[1] if cat.startswith(("pre_", "preview_")) else cat
        if self.__dict__.get("_compose_on") and base in self.COMPOSABLE:
            from src.audio.composer import has_composition
            if has_composition(self.settings.get, base):
                import threading
                threading.Thread(target=self._compose_bg, args=(audio_path, category, base), name="voice-compose", daemon=True).start()
                return
        self._handle_ready(audio_path, category)

    def _compose_bg(self, path, category, base):
        try:
            from src.audio.composer import compose
            path = compose(path, self.settings.get, base)
        except Exception as e:
            print(f"[AIService] Composição de '{base}' falhou, vai só a voz: {e}")
        self._composed.emit(path, category)

    def _handle_ready(self, audio_path, category):
        if category and category.startswith("preview_"):
            self._preview_busy = False
            self.player.play_prelisten(audio_path)
            return
        # Pré-geração: guarda o áudio; só toca se o item já chegou ao ar esperando por ele
        if category and category.startswith("pre_"):
            task = category[4:]
            self._prepare_inflight = None
            if self._waiting and self._waiting[0] == task:
                cat = self._waiting[2]
                self._waiting = None
                self._set_preparing(None)
                self.announcementReady.emit(audio_path, cat)
            else:
                self._prepared_map()[task] = (audio_path, time.time())
                print(f"[AIService] Voz de '{task}' pronta antes de ir ao ar")
            return
        # Ignora categorias manuais ou de teste que são tratadas pelo Backend em overlay
        if category in ["news_manual", "preview_test", "custom"]:
            return

        if self._preparing and self._preparing[2] == category:
            self._set_preparing(None)
        self.announcementReady.emit(audio_path, category or self._current_category)

    def _on_synthesis_error(self, msg):
        self._preview_busy = False
        if self._prepare_inflight:
            task = self._prepare_inflight
            self._prepare_inflight = None
            if self._waiting and self._waiting[0] == task:   # item no ar esperando: gera do jeito normal
                _, index, _ = self._waiting
                self._waiting = None
                self._set_preparing(None)
                self.process_manual_task(f"ai_task://{task}", index)
            return
        if self._preparing:
            print(f"[AIService] Voz de '{self._preparing[0]}' não foi gerada: {msg}")
        self._set_preparing(None)

    def get_pending_data(self):
        """Retorna o índice e o caminho real da música anunciada"""
        idx = self._pending_idx
        path = getattr(self, '_pending_path', None)
        self._pending_idx = -1
        self._pending_path = None
        return idx, path

    def play_news_block_now(self):
        """Sintetiza e toca o bloco de notícias imediatamente"""
        text = self.news_hour.generateScript()
        if text:
            self._current_category = "noticias"
            voice = self.settings.get("noticiasVoice", self.song_announcer.voiceId)
            speed = self.settings.get("noticiasSpeed", 0.0)

            print(f"[AIService] Disparando bloco de notícias agora. Voz: {voice}")
            self.voice_engine.synthesize(text, voice, "noticias", speed_override=speed)
            return True
        return False

    def update_runtime_settings(self, data: dict):
        """Atualiza os estados dos sub-módulos em tempo real"""
        if "aiEnabled" in data:
            # Se a IA geral for desligada, paramos tudo por segurança
            if not data["aiEnabled"]:
                print("[AIService] IA Geral desativada. Silenciando sub-módulos.")
                self.song_announcer.enabled = False
                self.news_hour.enabled = False
                self.weather.enabled = False
                self.history.enabled = False
                self.music_block.enabled = False
            else:
                # Se for ligada, deixamos os sub-módulos voltarem aos seus estados individuais
                self.song_announcer.enabled = self.settings.get("songAnnouncerEnabled", True)
                self.news_hour.enabled = self.settings.get("newsHourEnabled", True)
                self.weather.enabled = self.settings.get("weatherEnabled", True)
                self.history.enabled = self.settings.get("historyNarratorEnabled", True)
                self.music_block.enabled = self.settings.get("musicBlockEnabled", True)

        if "songAnnouncerEnabled" in data:
            self.song_announcer.enabled = data["songAnnouncerEnabled"]
        if "songAnnouncerFrequency" in data:
            self.song_announcer.frequency = data["songAnnouncerFrequency"]
            
        if "newsHourEnabled" in data:
            self.news_hour.enabled = data["newsHourEnabled"]
        if "newsHourMaxNews" in data:
            self.news_hour.setConfig({"max_news": data["newsHourMaxNews"]})
            
        if "weatherEnabled" in data:
            self.weather.enabled = data["weatherEnabled"]
            
        if "historyNarratorEnabled" in data:
            self.history.enabled = data["historyNarratorEnabled"]
            
        if "musicBlockEnabled" in data:
            self.music_block.enabled = data["musicBlockEnabled"]
        if "musicBlockThreshold" in data:
            self.music_block._threshold = data["musicBlockThreshold"]
