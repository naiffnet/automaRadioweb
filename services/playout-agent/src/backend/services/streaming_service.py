# =============================================================================
# AVISO DE MIGRAÇÃO (v2.0 → RaaS)
# =============================================================================
# Este arquivo é LEGADO. A interface pública do streaming agora é
# gerenciada por: src/modules/streaming/module.py (StreamingModule)
#
# Roadmap:
#   Fase 1 (atual): StreamingModule é uma fachada sobre este arquivo.
#   Fase 2:         Código de IcecastService e SRTService migrado para:
#                   src/modules/streaming/services/icecast_service.py
#                   src/modules/streaming/services/srt_service.py
#   Fase 3:         Este arquivo é removido.
#
# ATENÇÃO: Este arquivo possui 633 linhas (acima do limite de 600).
#          A quebra ocorrerá na Fase 2. Não adicione código aqui.
# =============================================================================
import os
import queue
import select
import socket
import subprocess
import threading
import time

import miniaudio
from PyQt6.QtCore import QObject, pyqtProperty, pyqtSignal, pyqtSlot

from src.audio.level_meter import pcm_peak
from src.backend.services.encoder_resilience import (
    ReconnectPolicy,
    backup_config,
    metadata_request,
    nowplaying_payload,
)
from src.utils.atomic_io import atomic_write_json
from src.utils.audio_utils import safe_log


class BridgeMixer:
    """
    Mixer de áudio interno.
    Coleta áudio de 8 portas UDP (12001-12008), mistura em memória e 
    escreve diretamente no stdin do FFmpeg via pipe binário.
    Zero perda de pacotes, zero jitter.
    """
    def __init__(self, service):
        self.service = service
        self.input_ports = [12001, 12002, 12003, 12004, 12005, 12006, 12007, 12008]
        self.sockets = {}
        self.buffers = {p: bytearray() for p in self.input_ports}
        self.running = False
        self.thread = None
        # 1024 frames stereo s16le = 4096 bytes (~23.2ms)
        self.chunk_size = 4096
        self.pre_roll_seconds = 3.0
        self._started_streaming = False
        self._pipe = None  # Será setado para process.stdin (binário)
        self._paused = False  # Flag de pausa para flush automático
        self._volume = 100  # Volume master (0-100), atualizado externamente
        self._ducking_active = False
        self.playback_device = None
        self.playback_queue = None
        self.socket_to_port = {}
        self.ffmpeg_queue = None
        self.ffmpeg_thread = None
        self.last_peak = None       # (L, R) 0..1 of the last mixed block
        self.port_gains = {}        # P2-3: per-port gain (deck crossfade + track loudness)
        from src.audio.transitions import DuckEnvelope
        self._duck_env = DuckEnvelope()  # P2-5: ramped ducking instead of an instant 0.35
        self.last_peak_at = 0.0     # time.monotonic() of that block
        
        try:
            import numpy as np
            self._np = np
        except ImportError:
            self._np = None
            import array
            self._array = array

    def start(self):
        self.running = True
        self._started_streaming = False
        for p in self.input_ports:
            try:
                s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                s.bind(('127.0.0.1', p))
                s.setblocking(False)
                s.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 1024*1024)
                self.sockets[p] = s
            except Exception as e:
                self.service._diag_log(f"Erro ao abrir porta bridge {p}: {e}")
        
        self.socket_to_port = {s: p for p, s in self.sockets.items()}
        self.playback_queue = queue.Queue(maxsize=100)
        
        def local_playback_generator():
            # Primeira chamada recebe None (prime do gerador)
            frame_count = yield b""
            buffered = False
            while self.running:
                num_bytes = frame_count * 4
                
                # Pre-roll local: espera a fila acumular pelo menos 15 itens (~340ms)
                if not buffered:
                    if self.playback_queue.qsize() >= 15:
                        buffered = True
                    else:
                        frame_count = yield b'\x00' * num_bytes
                        continue
                
                try:
                    # Lê do buffer. timeout estendido para maior segurança
                    data = self.playback_queue.get(timeout=0.05)
                    if len(data) > num_bytes:
                        data = data[:num_bytes]
                    elif len(data) < num_bytes:
                        data += b'\x00' * (num_bytes - len(data))
                    frame_count = yield data
                except queue.Empty:
                    # Underflow: desmarca buffered para reacumular e evitar picotado
                    buffered = False
                    frame_count = yield b'\x00' * num_bytes
            yield b""
            
        try:
            # Inicializa com 400ms de buffer físico para tolerância máxima
            self.playback_device = miniaudio.PlaybackDevice(buffersize_msec=400)
            self.playback_gen = local_playback_generator()
            next(self.playback_gen) # DÁ O PRIME
            self.playback_device.start(self.playback_gen)
            self.service._diag_log("BridgeMixer: Monitor local miniaudio iniciado com sucesso.")
        except Exception as e:
            self.service._diag_log(f"BridgeMixer: Falha ao iniciar monitor local: {e}")
            self.playback_device = None

        self.ffmpeg_queue = queue.Queue(maxsize=100)
        self.ffmpeg_thread = threading.Thread(target=self._ffmpeg_writer_loop, daemon=True)
        self.ffmpeg_thread.start()

        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()
        self.service._diag_log("BridgeMixer: Iniciado (Pipe Mode)")

    def set_pipe(self, pipe):
        """Define o pipe de saída (stdin do FFmpeg em modo binário)."""
        self._pipe = pipe
        self.service._diag_log("BridgeMixer: Pipe conectado ao FFmpeg stdin.")

    def flush_buffers(self):
        """Limpa todos os buffers UDP para evitar stutter ao retomar."""
        for p in self.input_ports:
            self.buffers[p] = bytearray()
        # Drena qualquer dado pending nos sockets UDP
        for p, s in self.sockets.items():
            try:
                while True:
                    s.recvfrom(16384)
            except BlockingIOError:
                pass
            except:
                pass
        self.service._diag_log("BridgeMixer: Buffers drenados (flush).")

    def set_volume(self, vol: int):
        """Atualiza o volume master do mixer (0-100)."""
        self._volume = max(0, min(100, vol))
        self.service._diag_log(f"BridgeMixer: Volume atualizado para {self._volume}%")

    def set_paused(self, is_paused: bool):
        """Notifica o mixer que o player pausou/retomou."""
        if self._paused and not is_paused:
            # Retomando: flush para evitar burst de dados antigos
            self.flush_buffers()
        self._paused = is_paused

    def _run(self):
        num_samples = self.chunk_size // 2  # 2048 shorts
        interval = (num_samples / 2) / 44100.0  # ~23.2ms (1024 frames / 44100)
        
        pre_roll_bytes = int(self.pre_roll_seconds * 44100 * 4)
        
        self.service._diag_log(f"BridgeMixer: Loop ({interval*1000:.1f}ms/tick, pre-roll={self.pre_roll_seconds}s)")
        
        # Relógio drift-compensado
        next_tick = time.perf_counter()
        
        while self.running:
            # 1. Coleta dados dos canais VLC ativos usando select (evita exceptions lentas)
            try:
                readable, _, _ = select.select(self.sockets.values(), [], [], 0)
                for s in readable:
                    p = self.socket_to_port.get(s)
                    if p is not None:
                        try:
                            while True:
                                data, _ = s.recvfrom(16384)
                                self.buffers[p].extend(data)
                        except BlockingIOError:
                            pass
            except Exception as e:
                safe_log(f"BridgeMixer: erro ao selecionar sockets: {e}")

            total_buffered = sum(len(self.buffers[p]) for p in self.input_ports)
            for p in self.input_ports:
                buf_len = len(self.buffers[p])
                # Limite de segurança (5s)
                if buf_len > 882000:
                    self.buffers[p] = self.buffers[p][-882000:]
            
            # Pre-roll: acumula antes de começar
            if not self._started_streaming:
                if total_buffered >= pre_roll_bytes:
                    self._started_streaming = True
                    self.service._diag_log("BridgeMixer: Pre-roll OK. Streaming.")
                    next_tick = time.perf_counter()
                else:
                    time.sleep(0.05)
                    continue

            # 2. Mixagem com Numpy (v5.8: Aplicando Volume Master)
            if self._np:
                # v7.0: Lê volume direto do atributo local (atualizado via set_volume)
                vol_gain = self._volume / 100.0
                duck_mult = self._duck_env.update(time.monotonic() * 1000.0)
                port_gains = self.port_gains
                music_ports = {12001, 12002, 12004, 12005, 12007}

                mixed = self._np.zeros(num_samples, dtype=self._np.int32)
                for p in self.input_ports:
                    buf = self.buffers[p]
                    if len(buf) >= self.chunk_size:
                        chunk = bytes(buf[:self.chunk_size])
                        self.buffers[p] = buf[self.chunk_size:]
                        samples = self._np.frombuffer(chunk, dtype=self._np.int16).astype(self._np.int32)
                        
                        # Deck crossfade/loudness gain, then ducking for music channels
                        gain = port_gains.get(p, 1.0)
                        if p in music_ports:
                            gain *= duck_mult
                        if gain != 1.0:
                            samples = (samples * gain).astype(self._np.int32)
                            
                        mixed += samples
                
                # Aplica o volume master na mixagem final antes do clip
                if vol_gain != 1.0:
                    mixed = (mixed * vol_gain).astype(self._np.int32)

                # Saturação para int16
                self._np.clip(mixed, -32768, 32767, out=mixed)
                pcm = mixed.astype(self._np.int16)
                # Real program level for the VU / dead-air watchdog (P1-2)
                self.last_peak = pcm_peak(pcm, self._np)
                self.last_peak_at = time.monotonic()
                mixed_data = pcm.tobytes()
            else:
                mixed_data = b'\x00' * self.chunk_size

            # 3. Escreve na fila do FFmpeg de forma assíncrona (não-bloqueante)
            if self.ffmpeg_queue:
                if self.ffmpeg_queue.full():
                    try: self.ffmpeg_queue.get_nowait()
                    except: pass
                self.ffmpeg_queue.put_nowait(mixed_data)
            
            # 3.1 Escreve na fila de monitoramento local do PC
            if self.playback_device and self.playback_queue:
                if self.playback_queue.full():
                    try: self.playback_queue.get_nowait()
                    except: pass
                self.playback_queue.put_nowait(mixed_data)
            
            # 4. Clock de alta precisão
            next_tick += interval
            sleep_time = next_tick - time.perf_counter()
            if sleep_time > 0:
                time.sleep(sleep_time)
            elif sleep_time < -0.2:
                next_tick = time.perf_counter()

    def _ffmpeg_writer_loop(self):
        self.service._diag_log("BridgeMixer: Thread de escrita do FFmpeg iniciada.")
        while self.running:
            try:
                # timeout pequeno para poder responder ao self.running = False rapidamente
                data = self.ffmpeg_queue.get(timeout=0.1)
            except queue.Empty:
                continue
                
            if not self.running:
                break
                
            if self._pipe:
                try:
                    self._pipe.write(data)
                    self._pipe.flush()
                except (BrokenPipeError, OSError):
                    self.service._diag_log("BridgeMixer: Pipe quebrado na thread FFmpeg")
                    self.running = False
                    break
        self.service._diag_log("BridgeMixer: Thread de escrita do FFmpeg encerrada.")

    def set_ducking_active(self, active: bool):
        self._ducking_active = active
        self._duck_env.set_active(active, time.monotonic() * 1000.0)

    def set_port_gains(self, gains: dict):
        """Replaced atomically from the Qt thread; read by the mixer thread."""
        self.port_gains = dict(gains)

    def configure_ducking(self, depth_db: float, attack_ms: int, release_ms: int):
        env = self._duck_env
        env.depth_db, env.attack_ms, env.release_ms = min(0.0, float(depth_db)), int(attack_ms), int(release_ms)
        self.service._diag_log(f"BridgeMixer: Ducking manual {'ativado' if active else 'desativado'}")

    def stop(self):
        self.running = False
        self._pipe = None
        if self.playback_device:
            try:
                self.playback_device.stop()
                self.playback_device.close()
            except: pass
            self.playback_device = None
        if self.ffmpeg_thread:
            try: self.ffmpeg_thread.join(1)
            except: pass
            self.ffmpeg_thread = None
        if self.thread:
            self.thread.join(2)
        for s in self.sockets.values():
            try: s.close()
            except: pass
        self.sockets.clear()
        self.buffers = {p: bytearray() for p in self.input_ports}
        self.service._diag_log("BridgeMixer: Encerrado.")

class StreamingService(QObject):
    """
    Serviço que gerencia o encoder FFmpeg para streaming.
    Captura o áudio do sistema (ou dispositivo específico) e envia para o servidor.
    """
    
    statusChanged = pyqtSignal(bool)
    internalStreamingRequested = pyqtSignal(bool)
    errorOccurred = pyqtSignal(str)
    statsUpdated = pyqtSignal(float, float) # bitrate, volume_level
    devicesChanged = pyqtSignal()
    
    _last_error = ""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._is_connected = False
        self._process = None
        self._monitor_thread = None
        self._config = None
        self._last_error = ""
        self._available_devices = []
        self._bridge_mixer = None
        # P1-5: the operator's intent survives encoder crashes
        self._want_connected = False
        self._primary_config = None
        self._active_config = None
        self._reconnect = ReconnectPolicy()
        self._reconnect_lock = threading.Lock()
        self._reconnecting = False
        self._connected_at = 0.0
        # Busca dispositivos na inicialização
        threading.Thread(target=self.refresh_devices, daemon=True).start()

    # Peak older than this is considered stale (mixer stopped / starved).
    PEAK_MAX_AGE_SEC = 0.5

    def get_output_peak(self):
        """Peak (L, R) of the PCM sent to the encoder, or None when not measuring."""
        mixer = getattr(self, "_bridge_mixer", None)
        if mixer is None or getattr(mixer, "last_peak", None) is None:
            return None
        if time.monotonic() - mixer.last_peak_at > self.PEAK_MAX_AGE_SEC:
            return None
        return mixer.last_peak

    @pyqtProperty(bool, notify=statusChanged)
    def isConnected(self):
        return self._is_connected

    @pyqtProperty(str, notify=errorOccurred)
    def lastError(self):
        return self._last_error

    @pyqtProperty(list, notify=devicesChanged)
    def availableDevices(self):
        return self._available_devices

    @pyqtSlot()
    def clearError(self):
        """Limpa o erro atual e notifica a interface."""
        self._last_error = ""
        self.errorOccurred.emit("")

    @pyqtSlot()
    def refresh_devices(self):
        """Define os dispositivos de captura. Agora limitado apenas à ponte interna por solicitação."""
        try:
            internal_label = "💎 [INTERNO] Mixagem do Sistema"
            devices = [internal_label]
            
            if self._available_devices != devices:
                self._available_devices = devices
                self.devicesChanged.emit()
                safe_log("[StreamingService] Lista de captura limitada à ponte interna.")
                
        except Exception as e:
            safe_log(f"[StreamingService] Erro ao definir dispositivos: {e}")
            self._available_devices = ["💎 [INTERNO] Mixagem do Sistema"]
            self.devicesChanged.emit()

    def _diag_log(self, msg):
        """Escreve uma linha no log de diagnóstico de streaming."""
        try:
            path = getattr(self, '_diag_path', None)
            if path:
                with open(path, 'a', encoding='utf-8') as f:
                    f.write(f"[{time.strftime('%H:%M:%S')}] {msg}\n")
        except: pass


    def _parse_config(self, config_var):
        """Converte QVariant/QJSValue/dict para um dicionário Python real de forma robusta."""
        if config_var is None:
            return {}
            
        config = config_var
        
        # Se for QVariant (PyQt6), extrai o valor real
        if hasattr(config_var, 'value') and callable(config_var.value):
            config = config_var.value()
        elif hasattr(config_var, 'toVariant') and callable(config_var.toVariant):
            config = config_var.toVariant()
        elif hasattr(config_var, 'to_dict') and callable(config_var.to_dict):
            config = config_var.to_dict()
        
        # Se for QJSValue (comum em QML), tenta converter via toVariant/value
        if hasattr(config, 'toVariant') and callable(config.toVariant):
            config = config.toVariant()
        
        if not isinstance(config, dict):
            try:
                # Tenta conversão forçada se for algo iterável parecido com dict
                config = dict(config)
            except:
                # Se não for dict-like, retorna vazio para evitar crash
                if config:
                    safe_log(f"[StreamingService] Falha ao converter config tipo {type(config)}")
                return {}
                
        return config

    @pyqtSlot("QVariant")
    def connect_stream(self, config_var):
        """
        Inicia a transmissão com base na configuração fornecida.
        Se o encoder cair depois, reconecta sozinho até o operador desconectar.
        """
        if self._is_connected:
            return

        config = self._parse_config(config_var)
        if not config:
            return

        self._want_connected = True
        self._primary_config = config
        self._reconnect.reset()
        if not self._start_stream(config):
            self._schedule_reconnect()

    def _start_stream(self, config) -> bool:
        """Starts FFmpeg for `config`. True if the process was launched."""
        if self._is_connected:
            return True
        self._config = config
        self._active_config = config
        self._last_error = ""
        self.errorOccurred.emit("")
        
        # Detecta se é modo interno (ponte de áudio)
        is_internal = config.get('dispositivo_audio', "").startswith("💎 [INTERNO]")
        
        # Constroi o comando FFmpeg
        cmd = self._build_ffmpeg_command(config)
        
        try:
            # 1. Se modo interno, inicia o BridgeMixer ANTES de tudo
            if is_internal:
                if self._bridge_mixer: self._bridge_mixer.stop()
                self._bridge_mixer = BridgeMixer(self)
                self._bridge_mixer.set_port_gains(getattr(self, "_port_gains", {}))
                if getattr(self, "_duck_settings", None):
                    self._bridge_mixer.configure_ducking(*self._duck_settings)
                self._bridge_mixer.start()
            
            startupinfo = None
            if os.name == 'nt':
                startupinfo = subprocess.STARTUPINFO()
                startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            
            # 0. Verificação Prévia de Conectividade (Evita hang do FFmpeg)
            host = config.get('servidor_endereco', '')
            try:
                port = int(float(config.get('porta', 8000)))
            except:
                port = 8000

            if host and not self._check_server_reachability(host, port):
                self._last_error = f"Servidor Offline ou Inalcanzável: {host}:{port}"
                self.errorOccurred.emit(self._last_error)
                self.statusChanged.emit(False)
                if self._bridge_mixer:
                    self._bridge_mixer.stop()
                    self._bridge_mixer = None
                return False

            # 1. Inicia o FFmpeg
            # Para modo interno: stdin recebe PCM binário do BridgeMixer (pipe)
            # Para modo tradicional: stdin fica disponível para 'q' (quit)
            self._process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                stdin=subprocess.PIPE,
                startupinfo=startupinfo,
                text=False if is_internal else True,
                bufsize=0 if is_internal else 1
            )
            
            self._is_connected = True
            self._connected_at = time.monotonic()
            self.statusChanged.emit(True)
            
            self._monitor_thread = threading.Thread(target=self._monitor_process, daemon=True)
            self._monitor_thread.start()
            
            # Log de diagnóstico
            diag_path = os.path.join("data", "streaming_diag.log")
            with open(diag_path, 'w', encoding='utf-8') as f:
                f.write("=== DIAGNÓSTICO DE STREAMING ===\n")
                f.write(f"Hora: {time.strftime('%H:%M:%S')}\n")
                f.write(f"Modo: {'INTERNO (Pipe)' if is_internal else 'DIRETO (DirectShow)'}\n")
                f.write(f"Dispositivo: {config.get('dispositivo_audio', 'N/A')}\n")
                f.write(f"Servidor: {config.get('servidor_endereco', 'N/A')}:{config.get('porta', 'N/A')}\n")
                f.write(f"Comando: {' '.join(cmd)}\n")
                f.write(f"FFmpeg PID: {self._process.pid}\n")
                f.write("===\n")
            self._diag_path = diag_path
            
            self._diag_path = diag_path
            
            # Subir um log seguro sem senha
            safe_cmd = [c if not any(p in c for p in [config.get('senha_stream', ''), config.get('senha_admin', '')]) else '****' for c in cmd]
            safe_log(f"[StreamingService] FFmpeg iniciado (Modo: {'Interno' if is_internal else 'DirectShow'})")
            safe_log(f"[StreamingService] Log diagnóstico: {os.path.abspath(diag_path)}")
            
            # 2. Para modo interno: conecta o pipe e ativa a ponte
            if is_internal:
                # Conecta o pipe binário do BridgeMixer ao stdin do FFmpeg
                self._bridge_mixer.set_pipe(self._process.stdin)
                
                # Ativa a duplicação no AudioEngine após 0.5s
                def _activate_bridge():
                    time.sleep(0.5)
                    if self._is_connected:
                        safe_log("[StreamingService] Ativando ponte de áudio interna...")
                        self._diag_log("Ativando ponte de áudio interna")
                        self.internalStreamingRequested.emit(True)
                threading.Thread(target=_activate_bridge, daemon=True).start()
            return True

        except Exception as e:
            self._is_connected = False
            self._last_error = f"Erro ao iniciar: {str(e)}"
            self.statusChanged.emit(False)
            self.errorOccurred.emit(self._last_error)
            safe_log(f"[StreamingService] Falha crítica: {e}")
            return False

    # ── P1-5: automatic reconnection ───────────────────────────────────────
    def _schedule_reconnect(self):
        """Retries with exponential back-off (1, 2, 4 ... 60 s) while the operator wants to be on air."""
        with self._reconnect_lock:
            if self._reconnecting or not self._want_connected:
                return
            self._reconnecting = True
        threading.Thread(target=self._reconnect_loop, daemon=True, name="EncoderReconnect").start()

    def _reconnect_loop(self):
        try:
            while self._want_connected and not self._is_connected:
                delay = self._reconnect.next_delay()
                attempt = self._reconnect.attempts
                backup = backup_config(self._primary_config or {})
                use_backup = self._reconnect.use_backup(backup is not None)
                target = "servidor reserva" if use_backup else "servidor principal"
                self._last_error = f"Encoder fora do ar. Reconectando ao {target} em {delay:.0f}s (tentativa {attempt})..."
                self.errorOccurred.emit(self._last_error)
                safe_log(f"[StreamingService] {self._last_error}")
                deadline = time.monotonic() + delay
                while self._want_connected and time.monotonic() < deadline:
                    time.sleep(0.2)
                if not self._want_connected:
                    break
                if self._start_stream(backup if use_backup else self._primary_config):
                    safe_log(f"[StreamingService] Reconectado ({target}).")
                    break
        finally:
            with self._reconnect_lock:
                self._reconnecting = False

    # ── P1-6: now playing ─────────────────────────────────────────────────
    NOWPLAYING_PATH = os.path.join("data", "nowplaying.json")

    def update_now_playing(self, artist: str, title: str, duration_ms: int = 0,
                           next_title: str = "", station: str = ""):
        """Writes data/nowplaying.json and pushes the song title to the streaming server."""
        try:
            atomic_write_json(self.NOWPLAYING_PATH,
                              nowplaying_payload(artist, title, duration_ms, next_title, station))
        except OSError as e:
            safe_log(f"[StreamingService] nowplaying.json: {e}")
        if not self._is_connected or not self._active_config:
            return
        request = metadata_request(self._active_config, artist, title)
        if request is None:
            return
        threading.Thread(target=self._send_metadata, args=(request,), daemon=True).start()

    @staticmethod
    def _send_metadata(request) -> bool:
        import urllib.request
        try:
            req = urllib.request.Request(request.url, headers=request.headers)
            with urllib.request.urlopen(req, timeout=5) as resp:
                ok = 200 <= resp.status < 300
        except Exception as e:  # metadata must never disturb the audio
            safe_log(f"[StreamingService] Metadados não enviados ({request.describe()}): {type(e).__name__}")
            return False
        if not ok:
            safe_log(f"[StreamingService] Servidor recusou metadados ({request.describe()})")
        return ok

    @pyqtSlot("QVariant")
    def testConnection(self, config_var):
        """Apenas testa se o servidor está visível na rede, sem iniciar streaming."""
        config = self._parse_config(config_var)
        if not config:
            self._last_error = "Configuração inválida para teste."
            self.errorOccurred.emit(self._last_error)
            return
        
        # Feedback imediato
        self._last_error = "🔍 Testando conexão... aguarde."
        self.errorOccurred.emit(self._last_error)
        
        host = config.get('servidor_endereco', '')
        try: 
            port_val = config.get('porta', 8000)
            port = int(float(port_val))
        except: 
            port = 8000
        
        # Função para rodar o teste em thread para não travar a UI
        def _run_test():
            if not host:
                self._last_error = "Endereço do servidor não informado."
                self.errorOccurred.emit(self._last_error)
                return

            if self._check_server_reachability(host, port):
                print(f"[StreamingService] Teste de link OK: {host}:{port}")
                self._last_error = "✨ Conexão com o servidor estabelecida com sucesso!"
                self.errorOccurred.emit(self._last_error)
            else:
                self._last_error = f"Servidor Offline ou Inalcanzável: {host}:{port}"
                self.errorOccurred.emit(self._last_error)
                
        threading.Thread(target=_run_test, daemon=True).start()

    def _check_server_reachability(self, host, port, timeout=3):
        """Verifica se Host/Porta estão abertos via Socket."""
        try:
            with socket.create_connection((host, port), timeout=timeout):
                return True
        except (socket.timeout, ConnectionRefusedError, socket.gaierror):
            return False
        except Exception as e:
            safe_log(f"[StreamingService] Erro check_reachability: {e}")
            return False

    @pyqtSlot(bool)
    def set_ducking_active(self, active: bool):
        """Ativa/Desativa o ducking na ponte de áudio (BridgeMixer)."""
        if self._bridge_mixer:
            self._bridge_mixer.set_ducking_active(active)

    def set_port_gains(self, gains: dict):
        """Per-deck gains from the audio engine (crossfade + loudness), P2-3."""
        self._port_gains = dict(gains)
        if self._bridge_mixer:
            self._bridge_mixer.set_port_gains(self._port_gains)

    def configure_ducking(self, depth_db: float, attack_ms: int, release_ms: int):
        self._duck_settings = (depth_db, attack_ms, release_ms)
        if self._bridge_mixer:
            self._bridge_mixer.configure_ducking(depth_db, attack_ms, release_ms)

    @pyqtSlot()
    def disconnect_stream(self):
        """Finaliza a transmissão (ação do operador: cancela a reconexão automática)."""
        self._want_connected = False
        self._teardown()

    def _teardown(self):
        """Stops FFmpeg and the mixer without changing the operator's intent."""
        if not self._is_connected or not self._process:
            return
        
        # Para o BridgeMixer PRIMEIRO (fecha o pipe)
        if self._bridge_mixer:
            self._bridge_mixer.stop()
            self._bridge_mixer = None

        try:
            # Fecha stdin para sinalizar EOF ao FFmpeg
            if self._process.stdin:
                try: self._process.stdin.close()
                except: pass
            
            # Espera um pouco antes de forçar
            if self._process.wait(timeout=3) is None:
                self._process.terminate()
        except Exception:
            if self._process: self._process.kill()
        
        self._is_connected = False
        self._process = None
            
        self.internalStreamingRequested.emit(False)
        self.statusChanged.emit(False)
        safe_log("[StreamingService] Desconectado.")

    def _run_udp_poker(self):
        """Envia batidas de coração (Null Packets) para manter as portas UDP vivas.
        Agora usa apenas PCM Bruto (zeros) para todos os canais para máxima velocidade.
        """
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        # Todas as portas agora recebem PCM bruto (s16le)
        ports = [12001, 12002, 12003, 12004, 12005, 12006, 12007, 12008]
        
        # Silêncio PCM (zeros) - Envia blocos maiores (4KB) para o FFmpeg detectar rápido
        pcm_null = b'\x00' * 4096
        
        safe_log(f"[StreamingService] Smart UDP Poker (MODO BURST) em {len(ports)} portas.")
        start_time = time.time()
        while self._is_connected:
            for p in ports:
                try: sock.sendto(pcm_null, ('127.0.0.1', p))
                except: pass
            
            # Burst inicial agressivo (primeiros 5 segundos)
            elapsed = time.time() - start_time
            if elapsed < 5.0:
                time.sleep(0.05) # 20fps de batida de coração
            else:
                time.sleep(0.3)
        safe_log("[StreamingService] Smart UDP Poker encerrado.")

    @staticmethod
    def _clean_device_name(name):
        """Remove ícones (🎤/♻️) do nome do dispositivo."""
        if len(name) > 2 and (name.startswith("🎤 ") or name.startswith("♻️ ")):
            return name[2:].strip()
        return name

    def _build_ffmpeg_command(self, config):
        """Constrói a linha de comando do FFmpeg (DirectShow ou Mixer Interno)."""
        addr = config.get('servidor_endereco', '')
        try:
            # Garante que porta e bitrate sejam inteiros (evita host:80.0)
            port = int(float(config.get('porta', 8000)))
            bitrate = int(float(config.get('bitrate', 128)))
        except:
            port = 8000
            bitrate = 128
            
        user = config.get('usuario', '') or 'source'
        pwd = config.get('senha_stream', '')
        mount = config.get('mount_point', '/live')
        fmt = config.get('formato', 'mp3').lower()
        srv_type = config.get('servidor_tipo', 'icecast').lower()
        
        device_raw = config.get('dispositivo_audio', "")
        is_internal = device_raw.startswith("💎 [INTERNO]")

        if mount and not mount.startswith('/'): mount = '/' + mount
        url = f"{srv_type}://{user}:{pwd}@{addr}:{port}{mount}"

        # Início do comando
        cmd = ["ffmpeg", "-hide_banner", "-y"]
        
        if is_internal:
            # MIXER INTERNO (BridgeMixer -> stdin pipe -> FFmpeg)
            # FFmpeg lê PCM bruto do stdin (pipe:0) - zero perda de pacotes
            cmd.extend([
                "-f", "s16le", 
                "-ac", "2", 
                "-ar", "44100",
                "-i", "pipe:0"
            ])
            
        else:
            # MODO TRADICIONAL (DirectShow)
            device = self._clean_device_name(device_raw) or "Default Audio Device"
            mic_raw = config.get('dispositivo_microfone', '')
            mic_device = self._clean_device_name(mic_raw)

            # Entrada 0: Áudio da Rádio
            cmd.extend(["-f", "dshow", "-i", f"audio={device}"])
                
            # Entrada 1: Microfone (se configurado e diferente da rádio)
            if mic_device and mic_device != device:
                cmd.extend(["-f", "dshow", "-i", f"audio={mic_device}"])
                cmd.extend(["-filter_complex", "amix=inputs=2:duration=first:dropout_transition=3"])
        
        # Configurações de Saída
        cmd.extend([
            "-acodec", "libmp3lame" if fmt == "mp3" else "aac",
            "-ab", f"{bitrate}k",
            "-ac", "2",
            "-ar", "44100",
            "-f", fmt,
            url
        ])
        
        return cmd

    def _monitor_process(self):
        """Monitora saída do FFmpeg para capturar erros específicos."""
        # Captura referência local para evitar race condition se self._process for setado como None no meio
        process = self._process
        if not process:
            return

        buffer = []
        start_time = time.time()
        try:
            while self._is_connected and process:
                line = process.stderr.readline()
                if not line:
                    if process.poll() is not None: break
                    continue
                
                # Suporta modo binário (interno) e texto (dshow)
                if isinstance(line, bytes):
                    line = line.decode('utf-8', errors='ignore')
                
                line = line.strip()
                if not line: continue
                
                elapsed = time.time() - start_time
                
                # Nos primeiros 15s, loga TUDO (diagnóstico de inicialização)
                if elapsed < 15:
                    safe_log(f"[FFmpeg] {line}")
                    self._diag_log(f"[FFmpeg] {line}")
                
                # Log de erros significativos (sempre)
                if any(msg in line.lower() for msg in ["error", "failed", "could not", "invalid", "refused", "denied"]):
                    safe_log(f"[StreamingService] FFmpeg ERRO: {line}")
                    buffer.append(line)
                
                # Análise de Bitrate em tempo real
                if "bitrate=" in line:
                    try:
                        parts = line.split("bitrate=")[1].split("kbits")[0].strip()
                        br = float(parts)
                        self.statsUpdated.emit(br, 0.0)
                    except: pass
        except (ValueError, AttributeError, IOError):
            # Processo pode ter sido fechado por outra thread
            pass
        
        # Se saiu do loop, o processo encerrou
        exit_code = process.poll() if process else None
        if self._is_connected:
            if exit_code != 0 and exit_code is not None:
                # Tenta extrair o motivo do erro do buffer
                error_msg = "Falha na conexão de streaming."
                lower_buffer = " ".join(buffer).lower()
                
                if "found" in lower_buffer and "audio" in lower_buffer:
                    error_msg = f"Dispositivo '{self._config.get('dispositivo_audio')}' não encontrado."
                elif "denied" in lower_buffer or "auth" in lower_buffer:
                    error_msg = "Erro de autenticação: Verifique usuário e senha."
                elif "refused" in lower_buffer or "host" in lower_buffer:
                    error_msg = "Servidor recusou a conexão. Verifique o endereço e porta."
                
                self._last_error = error_msg
                self.errorOccurred.emit(error_msg)
                safe_log(f"[StreamingService] Encerrado com erro ({exit_code}): {error_msg}")
            
            elif exit_code is not None:
                safe_log("[StreamingService] FFmpeg encerrou sem erro (servidor fechou a conexão?).")

            # Libera recursos e devolve o som à placa local; reconecta se o operador não pediu para sair
            self._reconnect.connection_ended(time.monotonic() - self._connected_at)
            self._teardown()
            self._schedule_reconnect()
