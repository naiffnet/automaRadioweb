# =============================================================================
# AVISO DE MIGRAÇÃO (v2.0 → RaaS)
# =============================================================================
# Este arquivo é LEGADO. O SchedulerModule modular está em:
#
#   src/modules/scheduler/module.py          → SchedulerModule (orquestrador)
#   src/modules/scheduler/services/
#       event_store.py                       → Persistência (JSON)
#       dispatcher.py                        → Execução via AppContext
#       monitor.py                           → Loop de relógio
#
# O Backend ainda usa este SchedulerService diretamente por compatibilidade.
# Quando o Backend for migrado para usar o SchedulerModule via AppContext,
# este arquivo poderá ser removido.
#
# NOTA: Este arquivo tem 386 linhas (dentro do limite de 600 ✅).
#       NÃO adicione código aqui — evolua o SchedulerModule.
# =============================================================================
import json
import os
import threading
import time
from datetime import datetime
from typing import Dict, List, Optional
from src.utils.audio_utils import safe_log


class SchedulerService:
    """
    Serviço de Agendamento de Eventos (Playout Automation).
    Monitora o tempo e executa ações programadas (Hard/Soft Start).
    """

    def __init__(self, backend, data_path: str = "data/events.json"):
        self.backend = backend
        self.data_path = data_path
        self.events: List[Dict] = []
        self.is_running = False
        self.enabled = True
        self._thread: Optional[threading.Thread] = None
        self._last_executed: Dict[str, str] = {} # Evita execuções duplas no mesmo segundo
        self.daily_queue: List[Dict] = []
        self.daily_queue_full: List[Dict] = []  # Fila completa para UI
        self._last_date: str = ""
        self.load_events()

    def load_events(self):
        """Carrega eventos do arquivo JSON."""
        try:
            if os.path.exists(self.data_path):
                with open(self.data_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.events = data.get("events", [])
                    safe_log(f"[SchedulerService] {len(self.events)} eventos carregados.")
            else:
                self.events = []

            # Ordena inicialmente
            self._sort_events()
            self._generate_daily_queue()
        except Exception as e:
            safe_log(f"[SchedulerService] Erro ao carregar eventos: {e}")
            self.events = []

    def _generate_daily_queue(self):
        """
        Gera uma fila plana de todas as ocorrências de eventos para HOJE.
        Isso torna o monitoramento O(1) em vez de O(N).
        
        Também gera daily_queue_full para exibição no UI (inclui eventos passados).
        """
        now = datetime.now()
        current_date = now.strftime("%Y-%m-%d")
        current_weekday = now.weekday()
        current_time = now.strftime("%H:%M:%S")
        self._last_date = current_date

        new_queue = []

        for event in self.events:
            event_name = event.get("name", "Sem Nome")

            # Ignora se desativado (mas o monitor imediato ainda olha o flag is_immediate)
            if not event.get("enabled", True):
                print(f"[Scheduler] '{event_name}' ignorado: desativado")
                continue

            # Validações de data
            start_date = event.get("start_date")
            if start_date and current_date < start_date:
                print(f"[Scheduler] '{event_name}' ignorado: ainda não iniciou")
                continue

            if event.get("has_expiry"):
                expiry_date = event.get("expiry_date")
                if expiry_date and current_date > expiry_date:
                    print(f"[Scheduler] '{event_name}' ignorado: expirado")
                    continue

            # Validação de dia da semana
            weekdays = event.get("weekdays", [0,1,2,3,4,5,6])
            if current_weekday not in weekdays:
                print(f"[Scheduler] '{event_name}' ignorado: dia {current_weekday} não em {weekdays}")
                continue

            # Explode os horários
            times = event.get("times", [])
            if not times and "time" in event:
                times = [event["time"]]

            for t in times:
                occurrence = event.copy()
                occurrence["trigger_time"] = t
                occurrence["trigger_date"] = current_date
                # Marca se já passou para status visual
                occurrence["status"] = "Reproduzido" if t < current_time else "Pendente"
                new_queue.append(occurrence)

        # Fila completa para UI (todos os eventos do dia, ordenados)
        self.daily_queue_full = sorted(new_queue, key=lambda x: x["trigger_time"])

        # Fila de execução (filtra apenas eventos futuros)
        self.daily_queue = [e for e in self.daily_queue_full if e["trigger_time"] >= current_time]

        safe_log(f"[SchedulerService] Fila diária gerada: {len(self.daily_queue)} pendentes, {len(self.daily_queue_full)} total para hoje.")

    def _sort_events(self):
        """Ordena a lista de eventos pelo primeiro horário programado (HH:MM:SS)."""
        def get_first_time(ev):
            t_list = ev.get("times", [])
            if not t_list and "time" in ev: t_list = [ev["time"]]
            if not t_list: return "99:99:99"
            try:
                # Retorna o menor horário da lista para ordenação
                return sorted(t_list)[0]
            except:
                return "99:99:99"

        self.events.sort(key=get_first_time)

    def start(self):
        """Inicia o loop de monitoramento."""
        if self.is_running:
            return
        self.is_running = True
        self._thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self._thread.start()
        safe_log("[SchedulerService] Serviço de monitoramento iniciado.")

    def stop(self):
        """Para o serviço."""
        self.is_running = False
        if self._thread:
            self._thread.join(timeout=1.0)
        safe_log("[SchedulerService] Serviço parado.")

    def _monitor_loop(self):
        """Loop Otimizado: Monitora apenas o próximo evento da fila diária."""
        while self.is_running:
            if not self.enabled:
                time.sleep(1.0)
                continue

            now = datetime.now()
            current_date = now.strftime("%Y-%m-%d")
            current_time = now.strftime("%H:%M:%S")
            current_time_short = now.strftime("%H:%M")

            # 1. Verificação de Virada de Dia (Midnight Roll)
            if current_date != self._last_date:
                safe_log(f"[SchedulerService] Virada de dia detectada ({self._last_date} -> {current_date}). Regenerando fila...")
                self._generate_daily_queue()

            # 2. Check de Eventos Imediatos (Alta prioridade)
            # Como immediate é raro, fazemos uma varredura rápida na lista de regras original
            for event in self.events:
                if event.get("is_immediate"):
                    safe_log(f"[SchedulerService] DISPARO IMEDIATO solicitado para '{event.get('name')}'")
                    event["is_immediate"] = False
                    self._execute_event(event)
                    self._save_events()

            # 3. Processamento da Fila Diária (Otimizado)
            # A fila está ordenada. Só precisamos olhar o primeiro item.
            while self.daily_queue:
                next_ev = self.daily_queue[0]
                trigger_t = next_ev["trigger_time"] # String "HH:MM" ou "HH:MM:SS"

                # Se o horário atual já passou ou é igual ao trigger
                if current_time >= trigger_t:
                    # Remove da fila
                    self.daily_queue.pop(0)

                    # Evita double trigger no mesmo minuto se necessário (embora a pop já garanta isso)
                    event_id = next_ev.get("id") or next_ev.get("name", "unnamed")
                    exec_key = f"{event_id}_{current_date}_{trigger_t[:5]}"

                    if self._last_executed.get(event_id) != exec_key:
                        self._last_executed[event_id] = exec_key
                        safe_log(f"[SchedulerService] AGENDAMENTO ATIVADO: '{event_id}' para as {trigger_t}")
                        self._execute_event(next_ev)

                    # Continua o loop 'while' para ver se há mais eventos no mesmo segundo
                    continue
                else:
                    # Se o primeiro item ainda não chegou, nenhum outro chegou (está ordenado)
                    break

            # Heartbeat logging a cada ~15 segundos
            if not hasattr(self, "_loop_count"): self._loop_count = 0
            self._loop_count += 1
            if self._loop_count >= 30:
                self._loop_count = 0
                safe_log(f"[SchedulerService] Heartbeat: {current_time} | {len(self.daily_queue)} eventos restantes na fila.")

            time.sleep(0.5)

    def _execute_event(self, event: Dict):
        """Executa a ação do evento com suporte a prioridade, bloqueio e Max Wait."""
        name = event.get("name", "Evento Agendado")
        action = event.get("action")
        params = event.get("params", {})
        priority = event.get("priority", "low")
        is_hard = (priority == "high")
        lock_controls = event.get("lock_controls", False)
        category = event.get("category", "playlist")  # Default: playlist (comportamento legado)

        # Max Wait settings
        use_max_wait = event.get("use_max_wait", False)
        max_wait_str = event.get("max_wait_time", "00:00:00")
        action_after_wait = event.get("action_after_wait", "discard")

        safe_log(f"[SchedulerService] DISPARANDO: {name} (Categoria: {category}, Prio: {priority})")

        # ═══════════════════════════════════════════════════════════
        # UTILS: SANEAMENTO DE CAMINHOS (Remover file:/// e URL Encode)
        # ═══════════════════════════════════════════════════════════
        def sanitize_path(p: str) -> str:
            if not p: return ""
            p = p.strip().strip('"')
            from urllib.parse import unquote
            if p.startswith("file:///"):
                # No Windows, file:///C:/... deve virar C:/...
                p = unquote(p[8:])
            else:
                p = unquote(p)
            return os.path.normpath(p)

        # ═══════════════════════════════════════════════════════════
        # ROTEAMENTO POR CATEGORIA
        # ═══════════════════════════════════════════════════════════
        if category in ("comercial", "vinhetas"):
            # Executa em janela overlay separada (não substitui playlist)
            raw_path = params.get("path", "")
            path = sanitize_path(raw_path)

            if path and os.path.exists(path):
                # Resolve .mpl ou pasta em lista de arquivos reais
                resolved_files = self.backend.resolvePathToFiles(path)
                if resolved_files:
                    safe_log(f"[SchedulerService] Overlay Trigger: {category} -> {path}")
                    self.backend.triggerOverlay(category, resolved_files, "")
                else:
                    safe_log(f"[SchedulerService] ERRO: Nenhum arquivo válido encontrado em: {path}")
            else:
                safe_log(f"[SchedulerService] ERRO: Caminho não encontrado ou inválido: {path} (Original: {raw_path})")
            return

        elif category == "noticias":
            # Executa Notícias via Radio IA
            # Se action == "radio_ia", usa o módulo de notícias da IA
            if action == "radio_ia":
                safe_log("[SchedulerService] Executando Notícias via Radio IA...")
                self.backend.playManualNews()
            else:
                # TTS personalizado (texto do usuário)
                tts_text = params.get("text", "")
                if tts_text:
                    self.backend.triggerOverlay(category, [], tts_text)
                else:
                    safe_log("[SchedulerService] ERRO: Nenhum texto para TTS em evento de notícias")
            return

        # ═══════════════════════════════════════════════════════════
        # CATEGORIA PLAYLIST (comportamento original)
        # ═══════════════════════════════════════════════════════════
        def run_execution():
            # SOFT START: Aguarda a faixa atual terminar antes de executar
            if not is_hard and self.backend.isPlaying:
                initial_index = self.backend.playlist.current_index
                safe_log(f"[SchedulerService] SOFT START: Aguardando fim da faixa atual (index={initial_index})...")

                max_wait = 300  # Default: 5 minutos
                if use_max_wait:
                    try:
                        h, m, s = map(int, max_wait_str.split(':'))
                        max_wait = h * 3600 + m * 60 + s
                    except:
                        max_wait = 300

                waited = 0
                while waited < max_wait:
                    # Detecta mudança de faixa (index mudou = faixa acabou)
                    if self.backend.playlist.current_index != initial_index:
                        safe_log(f"[SchedulerService] SOFT START: Faixa terminou. Executando evento.")
                        break
                    # Detecta se player parou
                    if not self.backend.isPlaying:
                        safe_log(f"[SchedulerService] SOFT START: Player parado. Executando evento.")
                        break
                    time.sleep(0.5)
                    waited += 0.5
                else:
                    # Timeout
                    if use_max_wait and action_after_wait == "discard":
                        safe_log(f"[SchedulerService] {name}: Tempo esgotado ({max_wait}s). Evento DESCARTADO.")
                        return
                    safe_log(f"[SchedulerService] {name}: Timeout. Executando mesmo assim.")

            # BLOQUEIO DE CONTROLES
            if lock_controls:
                self.backend.set_controls_lock(True)

            # EXECUÇÃO (igual para HARD e SOFT — a diferença é só o momento)
            try:
                if action in ("play", "play_file"):
                    raw_path = params.get("path", "")
                    path = sanitize_path(raw_path)

                    if path and os.path.exists(path):
                        prio_label = "HARD" if is_hard else "SOFT"
                        safe_log(f"[SchedulerService] Executando {prio_label} START: {path}")
                        if is_hard and path.lower().endswith('.mpl'):
                            # HARD: Para imediatamente, troca playlist e inicia
                            self.backend.player.stop()
                            self.backend.loadPlaylistFromFile(path)
                            self.backend.playlistChanged.emit()
                            self.backend.playIndex(0)
                        elif path.lower().endswith('.mpl'):
                            # SOFT: Playlist swap (já esperou a faixa terminar acima)
                            self.backend.loadPlaylistFromFile(path)
                            self.backend.playlistChanged.emit()
                            self.backend.playIndex(0)
                        else:
                            # Arquivo único: toca via overlay (não interrompe playlist)
                            self.backend.playOverlayFile(path)
                    else:
                        safe_log(f"[SchedulerService] ERRO: Arquivo não encontrado: {path} (Original: {raw_path})")

                elif action == "tts":
                    text = params.get("text")
                    if text:
                        self.backend.execute_tts_event(text, is_hard)

                elif action == "command":
                    cmd = params.get("command")
                    if cmd:
                        self.backend.execute_custom_command(cmd)

                else:
                    safe_log(f"[SchedulerService] AVISO: Action '{action}' não reconhecida para evento '{name}'")
            except Exception as e:
                safe_log(f"[SchedulerService] Erro na execução de {name}: {e}")

        # Executa em thread separada para não travar o monitor principal durante o 'Wait'
        threading.Thread(target=run_execution, daemon=True).start()

    def get_daily_queue_full(self) -> List[Dict]:
        """Retorna a fila completa de eventos do dia para a UI."""
        return self.daily_queue_full

    def add_event(self, event: Dict):
        if "enabled" not in event: event["enabled"] = True
        self.events.append(event)
        self._sort_events()
        self._generate_daily_queue()
        self._save_events()

    def toggle_event(self, index: int):
        if 0 <= index < len(self.events):
            self.events[index]["enabled"] = not self.events[index].get("enabled", True)
            self._generate_daily_queue()
            self._save_events()

    def remove_event(self, index: int):
        if 0 <= index < len(self.events):
            self.events.pop(index)
            self._generate_daily_queue()
            self._save_events()

    def update_event(self, index: int, data: Dict):
        if 0 <= index < len(self.events):
            self.events[index].update(data)
            self._sort_events()
            self._generate_daily_queue()
            self._save_events()

    def _save_events(self):
        try:
            with open(self.data_path, 'w', encoding='utf-8') as f:
                json.dump({"events": self.events}, f, indent=2, ensure_ascii=False)
        except Exception as e:
            safe_log(f"[SchedulerService] Erro ao salvar: {e}")
