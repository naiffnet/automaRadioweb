import os
import time
import threading
import socketio
from PyQt6.QtCore import QObject, pyqtSignal, pyqtProperty, pyqtSlot, QTimer
from src.utils.audio_utils import safe_log

class SyncService(QObject):
    """
    Serviço de Sincronização entre Estúdio (Master) e Servidor (Slave).
    Gera snapshots do estado atual para replicação e envia via Socket.
    """
    snapshotReady = pyqtSignal(dict)
    connectionStatusChanged = pyqtSignal(bool)

    def __init__(self, backend):
        super().__init__()
        self.backend = backend
        self._timer = QTimer(self)
        self._timer.setInterval(1000) # 1 snapshot por segundo
        self._timer.timeout.connect(self._generate_snapshot)
        self._is_active = False
        
        # Socket Client para enviar snapshots (Modo Master)
        self.sio = socketio.Client(reconnection=True, reconnection_attempts=5)
        self._target_url = None
        self._is_connected = False
        
        self._setup_socket_handlers()

    def _setup_socket_handlers(self):
        @self.sio.on('connect')
        def on_connect():
            self._is_connected = True
            self.connectionStatusChanged.emit(True)
            safe_log(f"[SyncService] Conectado ao Slave: {self._target_url}")

        @self.sio.on('disconnect')
        def on_disconnect():
            self._is_connected = False
            self.connectionStatusChanged.emit(False)
            safe_log("[SyncService] Desconectado do Slave")

    @pyqtSlot(str)
    def start_master(self, target_url):
        """Inicia o envio de pulso para um servidor slave"""
        self._target_url = target_url
        try:
            if self.sio.connected: self.sio.disconnect()
            self.sio.connect(target_url, wait_timeout=5)
            self._is_active = True
            self._timer.start()
            safe_log(f"[SyncService] Sincronização MASTER iniciada p/ {target_url}")
            
            # Envia o estado completo imediatamente!
            QTimer.singleShot(1000, self.send_full_sync)
        except Exception as e:
            safe_log(f"[SyncService] Erro ao conectar no slave: {e}")

    @pyqtSlot()
    def stop_master(self):
        self._is_active = False
        self._timer.stop()
        if self.sio.connected: self.sio.disconnect()
        safe_log("[SyncService] Sincronização MASTER parada.")

    @pyqtSlot()
    def send_full_sync(self):
        """Envia um snapshot completo de estado (Playlist + Settings + Player)"""
        if not self._is_connected: return
        
        try:
            full_snapshot = {
                "type": "full_state",
                "timestamp": time.time(),
                "operator": self.backend.user_service.currentUser,
                "state": {
                    "isPlaying": self.backend.isPlaying,
                    "isPaused": self.backend.isPaused,
                    "volume": self.backend.volume
                },
                "playback": {
                    "path": self.backend.currentTrackPath,
                    "position": self.backend.playPosition,
                    "duration": self.backend.duration,
                    "currentIndex": self.backend.currentIndex
                },
                "playlist": self.backend.getPlaylist(), # Snapshot da playlist atual
                "settings": self.backend.settings_service.all_settings,
                "station": self.backend.station_service.getProfile()
            }
            
            safe_log("[SyncService] Enviando FULL SYNC para o Slave...")
            self.sio.emit('master_heartbeat', full_snapshot)
        except Exception as e:
            safe_log(f"[SyncService] Erro ao enviar full sync: {e}")

    def _generate_snapshot(self):
        """Coleta o estado atual e envia via Socket"""
        try:
            snapshot = {
                "type": "heartbeat",
                "timestamp": time.time(),
                "operator": self.backend.user_service.currentUser,
                "state": {
                    "isPlaying": self.backend.isPlaying,
                    "isPaused": self.backend.isPaused,
                    "volume": self.backend.volume,
                },
                "playback": {
                    "path": self.backend.currentTrackPath,
                    "position": self.backend.playPosition,
                    "duration": self.backend.duration,
                    "currentIndex": self.backend.currentIndex
                }
            }
            
            # Emitimos localmente para debug/UI
            self.snapshotReady.emit(snapshot)
            
            # Enviamos para o slave se conectado
            if self._is_connected:
                self.sio.emit('master_heartbeat', snapshot)
                
        except Exception as e:
            safe_log(f"[SyncService] Erro ao gerar/enviar snapshot: {e}")

    def _play_path(self, remote_path: str) -> bool:
        """Plays `remote_path` on the slave: reuses its playlist row or appends it.

        Returns False (and keeps playing what it has) when the file does not exist
        locally, instead of crashing the sync loop.
        """
        wanted = remote_path.replace("\\", "/")
        items = list(getattr(self.backend.playlist, "items", []) or [])
        for i, item in enumerate(items):
            path = (item.get("path") if isinstance(item, dict) else "") or ""
            if path.replace("\\", "/") == wanted:
                self.backend.playIndex(i)
                return True
        if not os.path.exists(remote_path):
            safe_log(f"[SyncService] Alerta: Path master não existe no slave ({remote_path}).")
            return False
        self.backend.playlist.add(remote_path)
        self.backend.playIndex(len(self.backend.playlist.items) - 1)
        return True

    def apply_snapshot(self, snapshot):
        """Aplica um snapshot vindo do Master (Usado no modo SLAVE)"""
        try:
            kind = snapshot.get("type", "heartbeat")
            state = snapshot.get("state", {})
            playback = snapshot.get("playback", {})
            remote_path = playback.get("path")
            
            # v7.6: Sincronização Completa (Playlist + Settings)
            if kind == "full_state":
                safe_log(f"[SyncService] [SLAVE] Recebido FULL STATE de {snapshot.get('operator')}. Sincronizando...")
                if "playlist" in snapshot and hasattr(self.backend, "playlist"):
                    safe_log(f"[SyncService] [SLAVE] Sincronizando Playlist ({len(snapshot['playlist'])} itens)")
                    self.backend.playlist.set_playlist_formatted(snapshot["playlist"])
                    # Força salvamento da playlist no Slave para persistência
                    self.backend.savePlaylistByName("last_sync_playlist")
                
                if "settings" in snapshot:
                    safe_log("[SyncService] [SLAVE] Sincronizando Configurações")
                    self.backend.settings_service.merge_sync(snapshot["settings"])
                    # SettingsService.merge_sync já chama self.save() internamente
                
                if "station" in snapshot:
                    safe_log("[SyncService] [SLAVE] Sincronizando Perfil da Estação")
                    self.backend.station_service.update_profile(snapshot["station"])
                    # Força salvamento do perfil
                    self.backend.station_service.save()

            # 1. Sincroniza Faixa Selecionada
            if remote_path and self.backend.currentTrackPath != remote_path:
                safe_log(f"[SyncService] Slave Sync: Master mudou para {remote_path}")
                # Fallback: Se o path não existir localmente, tenta achar pelo indexador (título/artista)
                self._play_path(remote_path)
            
            # 2. Sincroniza Posição (Shadow Playback)
            if playback.get("position") is not None:
                local_pos = self.backend.playPosition
                remote_pos = playback.get("position")
                # Se a diferença for > 3 segundos, forçamos o seek para alinhar
                if abs(local_pos - remote_pos) > 3000:
                    safe_log(f"[SyncService] Slave Sync: Ajustando drift de {abs(local_pos - remote_pos)}ms")
                    self.backend.player.seek(remote_pos)
            
            # 3. Sincroniza Play/Pause/Stop
            master_is_playing = state.get("isPlaying", False)
            master_is_paused = state.get("isPaused", False)
            
            if master_is_playing and not self.backend.isPlaying:
                self.backend.play()
            elif master_is_paused and not self.backend.isPaused:
                self.backend.pause()
            elif not master_is_playing and self.backend.isPlaying:
                self.backend.stop()
                
            # 4. Sincroniza Volume
            target_vol = state.get("volume", 100)
            if abs(self.backend.volume - target_vol) > 5:
                self.backend.setVolume(target_vol)

        except Exception as e:
            safe_log(f"[SyncService] Erro ao aplicar snapshot: {e}")
