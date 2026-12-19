"""
=====================================================================
NOME DO MÓDULO : scheduler/services/dispatcher.py
DESCRIÇÃO      : Execução de ações de eventos de agendamento.
                 Traduz um dict de evento em chamadas ao AppContext,
                 eliminando o acoplamento com self.backend direto.
VERSÃO         : 1.0.0
=====================================================================

Mapeamento de categorias / actions:

    Categoria "playlist":
        action "play" / "play_file" → core.load + core.play (playlist .mpl ou arquivo)
        action "tts"                → ai_voice.synthesize_and_play
        action "command"            → context.call_service(cmd)

    Categoria "comercial" / "vinhetas":
        → core.play_overlay (arquivo ou playlist de vinhetas)

    Categoria "noticias":
        action "radio_ia"           → news.trigger_hour
        outros                      → ai_voice.synthesize_and_play(text)

Compatibilidade Retroativa (transição):
    Se um serviço não estiver registrado no AppContext,
    o Dispatcher faz fallback para o backend_ref legado (se disponível).
    Isso garante que o app não quebre durante a migração incremental.
"""

from __future__ import annotations

import os
import threading
import time
from typing import TYPE_CHECKING, Any, Dict, Optional
from urllib.parse import unquote

from src.utils.audio_utils import safe_log

if TYPE_CHECKING:
    from src.backend.context import AppContext


# Seconds a scheduler worker waits for the Qt thread to run a call.
GUI_CALL_TIMEOUT_SEC = 10.0


class EventDispatcher:
    """
    Executor de ações de eventos agendados.

    Recebe um evento (dict) e executa a ação correspondente
    via AppContext. Suporta:
        - Soft Start (aguarda faixa atual terminar)
        - Hard Start (interrompe imediatamente)
        - Max Wait (timeout configurável para Soft Start)
        - Lock de controles durante execução

    NÃO sabe nada sobre horários ou persistência.
    """

    # Calls that block (speech synthesis) and marshal their own playback to the
    # Qt thread; running them on the GUI thread would freeze the interface.
    WORKER_SAFE_CALLS = frozenset({"ai_voice.synthesize_and_play"})

    def __init__(self, context: "AppContext", backend_ref=None):
        """
        Args:
            context:     AppContext do sistema — canal principal de execução.
            backend_ref: Referência ao Backend legado (fallback durante migração).
                         Pode ser None em testes unitários.
        """
        self._context = context
        self._backend = backend_ref

    def dispatch(self, event: Dict[str, Any]) -> None:
        """
        Ponto de entrada principal. Recebe um evento e dispara a execução
        em uma thread daemon separada para não travar o monitor.

        Args:
            event: Dict com os campos do evento:
                - name (str): Nome descritivo
                - category (str): "playlist" | "comercial" | "vinhetas" | "noticias"
                - action (str): "play" | "tts" | "command" | "radio_ia"
                - params (dict): Parâmetros da ação (path, text, etc.)
                - priority (str): "high" (Hard Start) | "low" (Soft Start)
                - lock_controls (bool): Bloquear controles durante execução
                - use_max_wait (bool): Usar timeout para Soft Start
                - max_wait_time (str): "HH:MM:SS" — timeout do Soft Start
                - action_after_wait (str): "discard" | "execute"
        """
        threading.Thread(
            target=self._run,
            args=(event,),
            daemon=True,
            name=f"dispatcher-{event.get('name', 'event')}"
        ).start()

    def _run(self, event: Dict[str, Any]) -> None:
        """Execução real do evento (roda em thread separada)."""
        name = event.get("name", "Evento")
        category = event.get("category", "playlist")
        action = event.get("action", "play")
        params = event.get("params", {})
        priority = event.get("priority", "low")
        is_hard = priority == "high" or event.get("is_immediate", False)
        lock_controls = event.get("lock_controls", False)
        use_max_wait = event.get("use_max_wait", False)
        max_wait_str = event.get("max_wait_time", "00:05:00")
        action_after_wait = event.get("action_after_wait", "discard")

        safe_log(f"[EventDispatcher] Executando: '{name}' | cat={category} | action={action} | prio={priority}")

        # ── Aguardar Soft Start ───────────────────────────────────────────────
        if not is_hard:
            completed = self._wait_for_track_end(name, max_wait_str if use_max_wait else None, action_after_wait)
            if not completed:
                return  # Evento descartado por timeout

        # ── Bloquear controles (opcional) ─────────────────────────────────────
        if lock_controls:
            self._call("backend.set_controls_lock", True)

        # ── Roteamento por categoria ──────────────────────────────────────────
        try:
            if category in ("comercial", "vinhetas"):
                self._dispatch_overlay(name, params, category)

            elif category == "noticias":
                self._dispatch_news(name, action, params)

            else:  # category == "playlist" (default)
                self._dispatch_playlist(name, action, params, is_hard)

        except Exception as e:
            safe_log(f"[EventDispatcher] Erro ao executar '{name}': {e}")

    # ── Despacho por categoria ────────────────────────────────────────────────

    def _dispatch_overlay(self, name: str, params: Dict, category: str = "comercial") -> None:
        """
        Categoria 'comercial' / 'vinhetas':
        Toca um arquivo ou playlist em overlay (não interrompe a playlist principal).
        """
        path = self._sanitize_path(params.get("path", ""))
        if not path or not os.path.exists(path):
            safe_log(f"[EventDispatcher] '{name}': Arquivo não encontrado: {path}")
            return

        resolved = self._resolve_files(path)
        if resolved:
            safe_log(f"[EventDispatcher] Overlay: {name} → {len(resolved)} arquivo(s) em {path}")
            # P4-2 (D12): toca TODOS os arquivos do bloco em sequência, não apenas o 1º
            for idx, audio_file in enumerate(resolved):
                # P4-1: category goes to the as-run (comercial → AD_SPOT, vinhetas → JINGLE)
                self._call("core.play_overlay_as", audio_file, category)
                if idx < len(resolved) - 1:
                    self._wait_for_overlay_or_track_end()
        else:
            safe_log(f"[EventDispatcher] '{name}': Nenhum arquivo válido em {path}")

    def _wait_for_overlay_or_track_end(self, max_wait_sec: float = 300.0, start_timeout_sec: float = 3.0) -> None:
        """Aguarda o overlay atual finalizar antes de disparar o próximo spot do bloco.

        Primeiro espera o player começar (o VLC leva alguns ms para reportar
        "tocando"); sem isso o laço saía na hora e cada spot cortava o anterior.
        """
        start = time.monotonic()
        deadline = start + max_wait_sec
        started = False
        while time.monotonic() < deadline:
            time.sleep(0.2)
            is_playing = bool(self._call("core.is_overlay_playing"))
            if is_playing:
                started = True
            elif started or time.monotonic() - start >= start_timeout_sec:
                return

    def _dispatch_news(self, name: str, action: str, params: Dict) -> None:
        """
        Categoria 'noticias':
        Dispara leitura de notícias via IA ou TTS com texto customizado.
        """
        if action == "radio_ia":
            safe_log(f"[EventDispatcher] Notícias via Radio IA para '{name}'")
            self._call("news.trigger_hour")
        else:
            text = params.get("text", "")
            if text:
                self._call("ai_voice.synthesize_and_play", text, "noticias")
            else:
                safe_log(f"[EventDispatcher] '{name}': Nenhum texto para TTS")

    def _dispatch_playlist(self, name: str, action: str, params: Dict, is_hard: bool) -> None:
        """
        Categoria 'playlist':
        Toca arquivo, playlist ou executa TTS/comando.
        """
        if action in ("play", "play_file"):
            path = self._sanitize_path(params.get("path", ""))
            if not path or not os.path.exists(path):
                safe_log(f"[EventDispatcher] '{name}': Arquivo não encontrado: {path}")
                return

            prio = "HARD" if is_hard else "SOFT"
            safe_log(f"[EventDispatcher] {prio} START: '{name}' → {path}")

            if path.lower().endswith(".mpl"):
                if is_hard:
                    self._call("core.stop")
                self._call("core.load_playlist", path)
                self._call("core.play_index", 0)
            else:
                # Arquivo único toca como overlay sem interromper playlist
                self._call("core.play_overlay", path)

        elif action == "tts":
            text = params.get("text", "")
            if text:
                self._call("ai_voice.synthesize_and_play", text, "locutor")
            else:
                safe_log(f"[EventDispatcher] '{name}': Nenhum texto para TTS")

        elif action == "command":
            cmd = params.get("command", "")
            if cmd:
                self._call(cmd)
        else:
            safe_log(f"[EventDispatcher] Action '{action}' não reconhecida para '{name}'")

    # ── Soft Start (aguardar faixa terminar) ──────────────────────────────────

    def _wait_for_track_end(
        self,
        event_name: str,
        max_wait_str: Optional[str],
        action_after_wait: str
    ) -> bool:
        """
        Aguarda o fim da faixa atual antes de executar (Soft Start).

        Args:
            event_name:       Nome do evento (para logs).
            max_wait_str:     Timeout no formato "HH:MM:SS". None = sem timeout (5min default).
            action_after_wait: "discard" | "execute" após timeout.

        Returns:
            True: pode executar o evento.
            False: evento foi descartado por timeout.
        """
        is_playing = self._call("core.is_playing")
        if not is_playing:
            return True  # Player parado — pode executar imediatamente

        # Calcula timeout
        max_wait_seconds = 300  # 5 minutos default
        if max_wait_str:
            try:
                h, m, s = map(int, max_wait_str.split(":"))
                max_wait_seconds = h * 3600 + m * 60 + s
            except Exception:
                pass

        current_index = self._call("core.get_current_index") or 0
        safe_log(f"[EventDispatcher] SOFT START '{event_name}': aguardando faixa (idx={current_index}, timeout={max_wait_seconds}s)")

        deadline = time.monotonic() + max_wait_seconds
        while time.monotonic() < deadline:
            new_index = self._call("core.get_current_index") or 0
            still_playing = self._call("core.is_playing")

            if new_index != current_index:
                safe_log(f"[EventDispatcher] SOFT START '{event_name}': faixa terminou. Executando.")
                return True
            if not still_playing:
                safe_log(f"[EventDispatcher] SOFT START '{event_name}': player parado. Executando.")
                return True

            time.sleep(0.5)

        # Timeout atingido
        if action_after_wait == "discard":
            safe_log(f"[EventDispatcher] '{event_name}': Timeout ({max_wait_seconds}s). DESCARTADO.")
            return False
        else:
            safe_log(f"[EventDispatcher] '{event_name}': Timeout. Executando mesmo assim.")
            return True

    # ── Utilitários ───────────────────────────────────────────────────────────

    def _call(self, service_key: str, *args, **kwargs) -> Any:
        """Runs a service call on the Qt thread (VLC/Qt objects are not thread-safe)."""
        if service_key in self.WORKER_SAFE_CALLS:
            return self._call_direct(service_key, *args, **kwargs)
        return self._on_gui_thread(lambda: self._call_direct(service_key, *args, **kwargs), service_key)

    def _on_gui_thread(self, fn, label: str = "") -> Any:
        """Executes `fn` on the Backend's Qt thread and waits for its result.

        Without a real Backend (unit tests, headless tools) it runs inline.
        """
        runner = getattr(type(self._backend), "run_on_gui_thread", None) if self._backend is not None else None
        if not callable(runner):
            return fn()

        done = threading.Event()
        box: Dict[str, Any] = {}

        def task():
            try:
                box["value"] = fn()
            except Exception as exc:  # reported below, never raised into Qt
                box["error"] = exc
            finally:
                done.set()

        self._backend.run_on_gui_thread(task)
        if not done.wait(GUI_CALL_TIMEOUT_SEC):
            safe_log(f"[EventDispatcher] Timeout aguardando a thread da GUI para '{label}'")
            return None
        if "error" in box:
            safe_log(f"[EventDispatcher] Erro em '{label}': {box['error']}")
            return None
        return box.get("value")

    def _call_direct(self, service_key: str, *args, **kwargs) -> Any:
        """
        Chama um serviço via AppContext com fallback para o backend legado.

        Exemplo:
            self._call("core.play")
            self._call("core.load", "/path/to/file.mp3")
        """
        if self._context:
            result = self._context.call_service(service_key, *args, **kwargs)
            if result is not None:
                return result

        # Fallback para o backend legado durante a transição
        if self._backend:
            return self._fallback_legacy(service_key, *args, **kwargs)

        safe_log(f"[EventDispatcher] Serviço '{service_key}' não disponível (contexto e backend ausentes)")
        return None

    def _fallback_legacy(self, service_key: str, *args, **kwargs) -> Any:
        """Fallback para chamadas ao backend legado (compatibilidade durante migração)."""
        LEGACY_MAP = {
            "core.play": lambda: self._backend.play(),
            "core.stop": lambda: self._backend.player.stop(),
            "core.play_index": lambda idx=0: self._backend.playIndex(idx),
            "core.load_playlist": lambda p: self._backend.loadPlaylistFromFile(p),
            "core.play_overlay": lambda p: self._backend.playOverlayFile(p),
            "core.play_overlay_as": lambda p, cat=None: self._backend.playOverlayFile(p, cat),
            "core.is_overlay_playing": lambda: bool(self._backend.player.is_overlay_playing()),
            "core.play_overlay_list": lambda fl: self._backend.playOverlayFile(fl[0]) if fl else None,
            "core.is_playing": lambda: self._backend.isPlaying,
            "core.get_current_index": lambda: self._backend.playlist.current_index,
            "news.trigger_hour": lambda: self._backend.playManualNews(),
            "ai_voice.synthesize_and_play": lambda t, c="locutor": self._backend.execute_tts_event(t, False, c),
            "backend.set_controls_lock": lambda v: self._backend.set_controls_lock(v),
        }
        fn = LEGACY_MAP.get(service_key)
        if fn:
            try:
                return fn(*args, **kwargs)
            except Exception as e:
                safe_log(f"[EventDispatcher] Fallback legado falhou para '{service_key}': {e}")
        else:
            safe_log(f"[EventDispatcher] Serviço '{service_key}' não mapeado no fallback legado")
        return None

    @staticmethod
    def _sanitize_path(path: str) -> str:
        """Remove prefixo file:/// e URL encoding de caminhos."""
        if not path:
            return ""
        path = path.strip().strip('"')
        if path.startswith("file:///"):
            path = unquote(path[8:])
        else:
            path = unquote(path)
        return os.path.normpath(path)

    @staticmethod
    def _resolve_files(path: str) -> list:
        """
        Resolve um caminho para uma lista de arquivos de áudio.
        Suporta: arquivo único, diretório, ou playlist .mpl.
        """
        if not os.path.exists(path):
            return []

        if os.path.isfile(path):
            if path.lower().endswith(".mpl"):
                try:
                    import json
                    with open(path, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    return [item["path"] for item in data.get("items", []) if item.get("path")]
                except Exception:
                    return []
            return [path]

        if os.path.isdir(path):
            AUDIO_EXT = {".mp3", ".wav", ".flac", ".ogg", ".aac", ".m4a"}
            return sorted([
                os.path.join(path, fn)
                for fn in os.listdir(path)
                if os.path.splitext(fn)[1].lower() in AUDIO_EXT
            ])

        return []
