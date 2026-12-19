import asyncio
import socketio
from aiohttp import web
import threading
import traceback
from PyQt6.QtCore import QObject, pyqtSignal, QTimer
from src.utils.audio_utils import safe_log
from src.network.remote_security import (
    SYNC_COMMANDS,
    CommandRejected,
    is_loopback_peer,
    redact_secrets,
    resolve_bind_host,
    resolve_command,
    resolve_cors,
    token_matches,
)

from datetime import datetime

class CommandBridge(QObject):
    """Helper para mover execução para a thread do Qt via Sinais (v6.2)"""
    triggered = pyqtSignal(str, list, object) # cmd, args, future

    def __init__(self, backend):
        super().__init__()
        self.backend = backend
        self.triggered.connect(self._execute)

    def _execute(self, cmd, args, future):
        try:
            # `cmd` was already validated against the allowlist (remote_security)
            # and `args` coerced; we only walk the fixed, trusted path here.
            target = self.backend
            parts = cmd.split('.')
            method_name = parts[-1]
            if any(p.startswith('_') for p in parts):
                raise CommandRejected(f"private attribute refused: {cmd}")

            for part in parts[:-1]:
                if hasattr(target, part):
                    target = getattr(target, part)
                else:
                    safe_log(f"[Socket] [BRIDGE] Object '{part}' NOT found on target.")
                    future.get_loop().call_soon_threadsafe(future.set_result, None)
                    return

            if not hasattr(target, method_name):
                safe_log(f"[Socket] [BRIDGE] Method '{method_name}' NOT found on {target}.")
                future.get_loop().call_soon_threadsafe(future.set_result, None)
                return

            method = getattr(target, method_name)
            safe_log(f"[Socket] [BRIDGE] Calling '{cmd}'")
            res = method(*args)
            safe_log(f"[Socket] [BRIDGE] Execution of '{cmd}' finished.")

            # v7.0: Notifica o BridgeMixer sobre pause/resume para flush de buffers
            if method_name in ('pause', 'play', 'stop', 'next', 'previous'):
                try:
                    ss = getattr(self.backend, 'streaming_service', None)
                    if ss and hasattr(ss, '_bridge_mixer') and ss._bridge_mixer:
                        is_paused = method_name in ('pause', 'stop')
                        ss._bridge_mixer.set_paused(is_paused)
                except Exception as e:
                    safe_log(f"[Socket] [BRIDGE] Mixer notify error: {e}")

            # v7.0: Sincroniza volume do BridgeMixer com o slider web
            if method_name == 'setVolume' and args:
                try:
                    ss = getattr(self.backend, 'streaming_service', None)
                    if ss and hasattr(ss, '_bridge_mixer') and ss._bridge_mixer:
                        ss._bridge_mixer.set_volume(int(args[0]))
                except Exception as e:
                    safe_log(f"[Socket] [BRIDGE] Mixer volume error: {e}")

            future.get_loop().call_soon_threadsafe(future.set_result, res)
        except Exception as err:
            safe_log(f"[Socket] [BRIDGE] ERROR executing '{cmd}': {err}")
            import traceback
            safe_log(traceback.format_exc())
            future.get_loop().call_soon_threadsafe(future.set_exception, err)

class SocketServer:
    def __init__(self, backend, port=5000, host=None):
        # Same-origin by default; '*' is refused (see remote_security.resolve_cors).
        self.sio = socketio.AsyncServer(cors_allowed_origins=resolve_cors())
        self.app = web.Application()
        self.sio.attach(self.app)

        self.backend = backend
        self.bridge = CommandBridge(backend)
        self.port = port
        self.expected_token = self._resolve_token()
        self.host, warning = resolve_bind_host(host, self.expected_token)
        if warning:
            safe_log(f"[Socket] [SECURITY] {warning}")
        self.thread = None
        self._running = False
        self.loop = None
        
        self._setup_events()
        self._setup_sync()

    def _setup_events(self):
        @self.sio.event
        async def connect(sid, environ, auth=None):
            safe_log(f"[Socket] Client connecting: {sid}")

            # Authentication: peers on this machine are trusted; any remote peer
            # must present the token in the Socket.IO `auth` payload.
            if not is_loopback_peer(environ):
                if not token_matches(self.expected_token, auth):
                    safe_log(f"[Socket] [SECURITY] Connection rejected for {sid}: invalid or missing token")
                    raise ConnectionRefusedError("Authentication failed: invalid token")

            try:
                state = self._get_full_state()
                import json
                payload_size = len(json.dumps(state))
                safe_log(f"[Socket] Sending full state to {sid} ({payload_size} bytes)")
                await self.sio.emit('state_update', state, room=sid)
                safe_log(f"[Socket] Full state sent to {sid} ✅")
            except Exception as e:
                safe_log(f"[Socket] ERROR in connect for {sid}: {e}")
                import traceback
                safe_log(traceback.format_exc())

        # Servir painel web (v5.5)
        import os
        web_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web")
        if os.path.exists(web_dir):
            static_dir = os.path.join(web_dir, 'static')
            if not os.path.exists(static_dir):
                os.makedirs(static_dir, exist_ok=True)
            self.app.router.add_static('/static', static_dir, name='static')
            async def index(request):
                return web.FileResponse(os.path.join(web_dir, 'index.html'))
            self.app.router.add_get('/', index)
            safe_log(f"[Socket] Web Dashboard ready at http://{self.host}:{self.port}")

        @self.sio.event
        async def disconnect(sid):
            safe_log(f"[Socket] Client disconnected: {sid}")

        @self.sio.on('command')
        async def on_command(sid, data):
            if not isinstance(data, dict):
                return
            cmd = data.get('cmd')
            try:
                backend_path, args = resolve_command(cmd, data.get('args', []))
            except CommandRejected as rej:
                safe_log(f"[Socket] [SECURITY] Rejected command from {sid}: {rej}")
                await self.sio.emit('command_result', {'cmd': cmd, 'error': 'command not allowed'}, room=sid)
                return
            safe_log(f"[Socket] COMMAND ARRIVED: {cmd} (Args: {args})")

            try:
                # v6.0: INVOCAÇÃO SEGURA NA THREAD PRINCIPAL (Thread Bridge)
                result = await self._invoke_backend(backend_path, args)
                safe_log(f"[Socket] RESULT FOR {cmd}: {result}")
                
                if cmd == "searchLibrary":
                    await self.sio.emit('search_results', result, room=sid)
                else:
                    await self.sio.emit('command_result', {'cmd': cmd, 'result': redact_secrets(result)}, room=sid)
            except Exception as e:
                safe_log(f"[Socket] CRITICAL ERROR on {cmd}: {e}")
                import traceback
                safe_log(traceback.format_exc())

        # v7.0: Sync de configs offline→online
        @self.sio.on('sync_config')
        async def on_sync_config(sid, data):
            """Recebe config sync de outra plataforma (QML offline → servidor)."""
            safe_log(f"[Socket] CONFIG SYNC from {sid}")
            try:
                changed = self.backend.settings_service.merge_sync(data)
                if changed:
                    safe_log(f"[Socket] Merged {len(changed)} settings: {list(changed.keys())}")
                    self.backend._apply_settings_runtime(changed)
                    self.backend.settingsChanged.emit()
                    await self.sio.emit('command_result', {
                        'cmd': 'sync_config',
                        'result': {'merged': list(changed.keys()), 'count': len(changed)}
                    }, room=sid)
                else:
                    safe_log("[Socket] Config sync: no changes needed")
                    await self.sio.emit('command_result', {
                        'cmd': 'sync_config',
                        'result': {'merged': [], 'count': 0}
                    }, room=sid)
            except Exception as e:
                safe_log(f"[Socket] ERROR in sync_config: {e}")
                import traceback
                safe_log(traceback.format_exc())

        # v7.5: Heartbeat de Sincronização entre Master (Físico) e Slave (Docker)
        @self.sio.on('master_heartbeat')
        async def on_master_heartbeat(sid, data):
            """Recebe snapshot do App Master para replicar no Slave"""
            try:
                kind = data.get("type", "unknown")
                safe_log(f"[Socket] [SYNC] Received {kind} from {sid}")
                # Usamos a ponte de sinais para aplicar o snapshot no backend slave
                if not isinstance(data, dict):
                    return
                await self._invoke_backend(next(iter(SYNC_COMMANDS)), [data])
                safe_log(f"[Socket] [SYNC] Snapshot {kind} applied successfully.")
            except Exception as e:
                safe_log(f"[Socket] ERROR in master_heartbeat: {e}")

    def _resolve_token(self):
        """REMOTE_CONTROL_TOKEN env var, or `remote_token` in the station profile."""
        import os
        token = os.getenv("REMOTE_CONTROL_TOKEN", "")
        if not token and hasattr(self.backend, 'station_service'):
            try:
                token = self.backend.station_service.getProfile().get("remote_token", "") or ""
            except Exception:
                token = ""
        return token

    def _setup_sync(self):
        """Conecta todos os sinais do backend para o Socket (v6.3)"""
        # Sincronização de Estado do Player
        def sync_player_state():
            state = {
                'isPlaying': bool(self.backend.isPlaying),
                'isPaused': bool(self.backend.isPaused),
                'volume': int(self.backend.volume),
                'isLocutorMode': bool(self.backend.isLocutorMode)
            }
            safe_log(f"[Socket] Emitindo player_state: {state}")
            self._emit_sync('player_state', state)

        self.backend.playerStateChanged.connect(sync_player_state)
        self.backend.locutorModeChanged.connect(sync_player_state)
        
        self.backend.currentTrackChanged.connect(lambda: self._emit_sync('track_changed', {
            'currentTrack': self.backend.currentTrack,
            'currentArtist': self.backend.currentArtist,
            'currentTrackPath': getattr(self.backend, 'currentTrackPath', ''),
            'duration': getattr(self.backend, 'duration', 0),
            'nextTrack': self.backend.nextTrackName,
            'currentIndex': getattr(self.backend, 'currentIndex', -1)
        }))

        self.backend.playlistChanged.connect(lambda: self._emit_sync('playlist_update', {
            'items': self.backend.playlist.get_playlist_formatted(self.backend.player, self.backend.ai_service, self.backend.indexer) if hasattr(self.backend, 'playlist') else []
        }))

        # P5-6 (I5): Telemetria de posição limitada a 1 Hz (< 5 msg/s)
        from src.network.telemetry_limiter import TelemetryLimiter
        self._telemetry_limiter = TelemetryLimiter(position_interval_sec=1.0)

        def emit_position_throttled():
            if self._telemetry_limiter.should_emit_position():
                self._emit_sync('position_update', {
                    'position': self.backend.playPosition,
                    'duration': self.backend.duration
                })

        self.backend.playPositionChanged.connect(emit_position_throttled)

        self.backend.historyChanged.connect(lambda: self._emit_sync('history_update', {
            'items': self.backend.history.items if hasattr(self.backend, 'history') else []
        }))

        def sync_events():
            self._emit_sync('events_update', {
                'items': self.backend.scheduler.events if hasattr(self.backend, 'scheduler') else []
            })
            # Também atualiza a fila diária
            self._emit_sync('daily_queue_update', {
                'items': self.backend.getDailyQueue() if hasattr(self.backend, 'getDailyQueue') else []
            })
        self.backend.eventsChanged.connect(sync_events)

        self.backend.cartridgeChanged.connect(lambda: self._emit_sync('cartridge_update', {
            'items': self.backend.cartridge.get_slots_info() if hasattr(self.backend, 'cartridge') else []
        }))

        # Sincronização de Ratings (v5.9)
        if hasattr(self.backend, 'metadata_service'):
            self.backend.metadata_service.ratingChanged.connect(
                lambda path, score: self._emit_sync('rating_update', {'path': path, 'score': score})
            )

        # P1-3: dead-air alerts reach every connected panel
        if hasattr(self.backend, 'deadAirStateChanged'):
            self.backend.deadAirStateChanged.connect(lambda state, secs: self._emit_sync('dead_air', {
                'state': state, 'seconds': secs, 'at': datetime.now().isoformat(timespec='seconds')
            }))

        # v7.0: Sincronização de Settings entre plataformas
        if hasattr(self.backend, 'settingsChanged'):
            self.backend.settingsChanged.connect(lambda: self._emit_sync('settings_sync',
                redact_secrets(self.backend.settings_service.get_sync_payload()) if hasattr(self.backend, 'settings_service') else {}
            ))

    async def _invoke_backend(self, cmd, args):
        """Usa a ponte de sinais para executar na thread principal (v6.2)"""
        # Cria um Future para receber o resultado
        future = self.loop.create_future()

        # Dispara o sinal. Como a bridge está na thread do Qt, 
        # a conexão 'triggered' rodará na thread certa automaticamente.
        self.bridge.triggered.emit(cmd, args, future)
        
        return await future

    def _emit_sync(self, event, data):
        """Helper para emitir eventos de threads não-async"""
        if self.loop:
            asyncio.run_coroutine_threadsafe(self.sio.emit(event, data), self.loop)

    def _get_full_state(self):
        # Resolve streaming URL (v5.6)
        safe_log("[Socket] Generating full state...")
        profile = self.backend.station_service.getProfile()
        s = profile.get("streaming", {})
        
        # v6.4: Construção robusta da URL de monitoramento
        stream_url = ""
        if s.get('servidor_endereco'):
            host = s.get('servidor_endereco')
            port = int(s.get('porta', 80))
            mount = s.get('mount_point', '')
            if not mount.startswith('/'): mount = '/' + mount
            # Se for Zeno.fm, usamos o formato do stream.zeno.fm se possível, 
            # senão usamos o host:port/mount padrão (mais compatível)
            if "zeno.fm" in host:
                zeno_id = mount.split('/')[1] if '/' in mount else ""
                stream_url = f"https://stream.zeno.fm/{zeno_id}" if zeno_id else f"http://{host}:{port}{mount}"
            else:
                stream_url = f"http://{host}:{port}{mount}"

        state = {
            'isPlaying': self.backend.isPlaying,
            'isPaused': self.backend.isPaused,
            'currentTrack': self.backend.currentTrack,
            'currentArtist': self.backend.currentArtist,
            'currentTrackPath': getattr(self.backend, 'currentTrackPath', ''),
            'nextTrack': self.backend.nextTrackName,
            'position': self.backend.playPosition,
            'duration': self.backend.duration,
            'currentRating': self.backend.getRating(getattr(self.backend, 'currentTrackPath', '')) if hasattr(self.backend, 'getRating') else 0,
            'volume': self.backend.volume,
            'isLocutorMode': getattr(self.backend, 'isLocutorMode', False),
            'currentIndex': getattr(self.backend, 'currentIndex', -1),
            'playlist': self.backend.playlist.get_playlist_formatted(self.backend.player, self.backend.ai_service, self.backend.indexer) if hasattr(self.backend, 'playlist') else [],
            'history': self.backend.history.items if hasattr(self.backend, 'history') else [],
            'events': self.backend.getEvents() if hasattr(self.backend, 'getEvents') else [],
            'dailyQueue': self.backend.getDailyQueue() if hasattr(self.backend, 'getDailyQueue') else [],
            'cartridges': self.backend.cartridge.get_slots_info() if hasattr(self.backend, 'cartridge') else [],
            'station': self.backend.station_service.getProfile() if hasattr(self.backend, 'station_service') else {},
            'weather': {
                'temp': self.backend.voice_engine.weather.currentTemp if hasattr(self.backend.voice_engine, 'weather') else 0,
                'icon': self.backend.voice_engine.weather.currentIcon if hasattr(self.backend.voice_engine, 'weather') else ""
            },
            'streamingUrl': stream_url,
            'settings': self.backend.settings_service.get_sync_payload() if hasattr(self.backend, 'settings_service') else {}
        }
        safe_log("[Socket] Full state generated successfully.")
        # Never ship stream/admin passwords, API keys or tokens to clients.
        return redact_secrets(state)

    def start(self):
        if self._running: return
        self._running = True
        self.thread = threading.Thread(target=self._run_server, daemon=True)
        self.thread.start()
        safe_log(f"[Socket] Server started on port {self.port} (aiohttp)")

    def _run_server(self):
        try:
            self.loop = asyncio.new_event_loop()
            asyncio.set_event_loop(self.loop)
            runner = web.AppRunner(self.app)
            self.loop.run_until_complete(runner.setup())
            site = web.TCPSite(runner, self.host, self.port)
            self.loop.run_until_complete(site.start())
            
            safe_log("=" * 40)
            safe_log(f"  SOCKET SERVER VIVO NA PORTA {self.port}")
            safe_log("=" * 40)
            
            self.loop.run_forever()
        except OSError as e:
            if e.errno == 10048:
                safe_log(f"\n[ERRO CRÍTICO] A porta {self.port} já está em uso.")
                safe_log(f"Sugestão: Use 'python main_headless.py --port {self.port + 1}' ou feche o programa que está usando a porta {self.port}.")
            else:
                safe_log(f"[Socket] Erro de rede: {e}")
            self._running = False
        except Exception as e:
            safe_log(f"[Socket] Erro inesperado no servidor: {e}")
            self._running = False

    def stop(self):
        self._running = False
        if self.loop and self.loop.is_running():
            try:
                self.loop.call_soon_threadsafe(self.loop.stop)
            except Exception:
                pass
