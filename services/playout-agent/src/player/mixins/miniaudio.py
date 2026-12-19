import os
import socket
import time
from urllib.parse import unquote

import miniaudio
from pydub import AudioSegment

from src.utils.audio_utils import safe_log


class UDPStreamWrapper:
    """Wrapper para enviar buffers de áudio via UDP enquanto reproduz."""
    def __init__(self, stream, port):
        self.stream = stream
        self.port = port
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.addr = ('127.0.0.1', port)
        
    def __next__(self):
        samples = next(self.stream)
        try:
            # Envia o buffer bruto para o mixer interno
            self.sock.sendto(samples, self.addr)
        except: pass
        return samples
        
    def __iter__(self):
        return self

    def close(self):
        try: self.sock.close()
        except: pass


class EngineMiniaudioMixin:
    """Mixin para motores auxiliares Miniaudio (Pré-escuta, TTS e Trilhas Aux)."""

    def get_prelisten_devices(self) -> list:
        try:
            devices = miniaudio.Devices()
            playbacks = devices.get_playbacks()
            return [{"id": -1, "name": "Padrão do sistema"}] + [{"id": i, "name": d["name"]} for i, d in enumerate(playbacks)]
        except: return [{"id": -1, "name": "Padrão do sistema"}]

    def get_input_devices(self) -> list:
        try:
            # Força novo escaneamento de hardware
            devices = miniaudio.Devices()
            captures = devices.get_captures()
            
            # Filtra dispositivos vazios ou inválidos
            valid_captures = []
            for i, d in enumerate(captures):
                name = d.get("name", f"Microfone {i+1}")
                if name:
                    valid_captures.append({"id": i, "name": name})
            
            safe_log(f"AudioEngine: {len(valid_captures)} microfones detectados por miniaudio.")
            return valid_captures
        except Exception as e:
            safe_log(f"AudioEngine: Erro ao listar microfones: {e}")
            return []

    @staticmethod
    def _ma_device_id(index, capture=False):
        """Converte o índice salvo (int/str) no ma_device_id* que o miniaudio espera; None/-1 = padrão."""
        try:
            i = int(index)
            if i < 0: return None
            devs = miniaudio.Devices()
            lst = devs.get_captures() if capture else devs.get_playbacks()
            return lst[i]["id"] if i < len(lst) else None
        except Exception:
            return None

    def set_prelisten_device(self, device_id: str) -> bool:
        try:
            self._prelisten_device_id = int(device_id) if device_id else None
            return True
        except:
            self._prelisten_device_id = None
            return False

    def set_mic_device(self, device_id: str) -> bool:
        try:
            self._mic_device_id = int(device_id) if device_id else None
            return True
        except:
            self._mic_device_id = None
            return False

    def play_prelisten(self, path: str) -> bool:
        try:
            self.stop_prelisten()
            if path.startswith("file:///"): path = unquote(path[8:])
            path = os.path.normpath(path)
            if not os.path.exists(path): return False
            self._prelisten_duration_ms = int(miniaudio.get_file_info(path).duration * 1000)
            self.prelisten_player = miniaudio.PlaybackDevice(
                device_id=self._ma_device_id(getattr(self, '_prelisten2_device_id', None) if getattr(self, '_prelisten_target', 1) == 2
                                             else getattr(self, '_prelisten_device_id', None)))  # FONE 1 / FONE 2
            self._prelisten_stream = self._with_volume(miniaudio.stream_file(path))
            self.prelisten_player.start(self._prelisten_stream)
            self._prelisten_file = path
            self._prelisten_is_paused = False
            self._prelisten_offset_ms = 0
            self._prelisten_t0 = time.time()
            return True
        except Exception as e:
            safe_log(f"AudioEngine: Erro pré-escuta Miniaudio: {e}")
            return False

    def _with_volume(self, src):
        """Volume da saída auxiliar (FONE 1/2): 0-150%, lido a cada bloco (mexer no controle vale na hora)."""
        import numpy as np
        def gen():
            n = yield b""
            while True:
                chunk = src.send(n)
                v = (getattr(self, '_prelisten2_volume', 100) if getattr(self, '_prelisten_target', 1) == 2
                     else getattr(self, '_prelisten_volume', 100)) / 100.0
                if v != 1.0:
                    chunk = np.clip(np.frombuffer(chunk, dtype=np.int16) * v, -32768, 32767).astype(np.int16).tobytes()
                n = yield chunk
        g = gen(); next(g)
        return g

    def stop_prelisten(self):
        if self.prelisten_player:
            try:
                self.prelisten_player.stop()
                self.prelisten_player.close()
            except: pass
            self.prelisten_player = None
            self._prelisten_stream = None
            self._prelisten_file = ""

    def play_tts_aux(self, path: str, volume: int = 100) -> bool:
        try:
            self.stop_tts_aux()
            if path.startswith("file:///"): path = unquote(path[8:])
            path = os.path.normpath(path)
            if not os.path.exists(path): return False
            info = miniaudio.get_file_info(path)
            self._tts_aux_sample_rate = info.sample_rate
            self._tts_aux_duration = int(info.duration * 1000)
            self.tts_aux_player = miniaudio.PlaybackDevice(device_id=self._main_miniaudio_device_id)
            self._tts_aux_stream = miniaudio.stream_file(path)
            
            # Duplicação para Streaming Interno
            if getattr(self, '_internal_streaming', False):
                port = getattr(self, 'get_internal_port', lambda x: 0)('tts_aux')
                if port > 0:
                    self._tts_aux_stream = UDPStreamWrapper(self._tts_aux_stream, port)
                    print(f"AudioEngine: Roteando TTS para UDP {port}")

            self.tts_aux_player.start(self._tts_aux_stream)
            self._tts_aux_start_time = time.time()
            self._tts_aux_is_paused = False
            self._tts_aux_file = path
            return True
        except Exception as e:
            print(f"AudioEngine: Erro TTS Aux: {e}")
            return False

    def stop_tts_aux(self):
        if self.tts_aux_player:
            try:
                self.tts_aux_player.stop()
                self.tts_aux_player.close()
            except: pass
            self.tts_aux_player = None
            self._tts_aux_stream = None
            self._tts_aux_file = ""
            self._tts_aux_start_time = 0

    def pause_tts_aux(self):
        if self.tts_aux_player and not getattr(self, '_tts_aux_is_paused', False):
            try:
                self.tts_aux_player.stop()
                self._tts_aux_pause_time = time.time()
                self._tts_aux_is_paused = True
            except: pass

    def resume_tts_aux(self):
        if self.tts_aux_player and getattr(self, '_tts_aux_is_paused', False) and self._tts_aux_stream:
            try:
                self.tts_aux_player.start(self._tts_aux_stream)
                pause_duration = time.time() - self._tts_aux_pause_time
                self._tts_aux_start_time += pause_duration
                self._tts_aux_is_paused = False
            except: pass

    def play_bed_aux(self, path: str, volume: int = 30) -> bool:
        try:
            self.stop_bed_aux()
            if path.startswith("file:///"): path = unquote(path[8:])
            path = os.path.normpath(path)
            if not os.path.exists(path): return False
            audio = AudioSegment.from_file(path)
            self._bed_aux_duration = len(audio)
            self.bed_aux_player = miniaudio.PlaybackDevice(device_id=self._main_miniaudio_device_id)
            self._bed_aux_stream = miniaudio.stream_file(path)
            
            # Duplicação para Streaming Interno
            if getattr(self, '_internal_streaming', False):
                port = getattr(self, 'get_internal_port', lambda x: 0)('bed_aux')
                if port > 0:
                    self._bed_aux_stream = UDPStreamWrapper(self._bed_aux_stream, port)
                    print(f"AudioEngine: Roteando Bed Aux para UDP {port}")

            self.bed_aux_player.start(self._bed_aux_stream)
            self._bed_aux_start_time = time.time()
            self._bed_aux_is_paused = False
            self._bed_aux_file = path
            return True
        except Exception as e:
            print(f"AudioEngine: Erro Bed Aux: {e}")
            return False

    def stop_bed_aux(self):
        if self.bed_aux_player:
            try:
                self.bed_aux_player.stop()
                self.bed_aux_player.close()
            except: pass
            self.bed_aux_player = None
            self._bed_aux_stream = None
            self._bed_aux_file = ""
            self._bed_aux_start_time = 0

    def pause_bed_aux(self):
        if self.bed_aux_player and not getattr(self, '_bed_aux_is_paused', False):
            try:
                self.bed_aux_player.stop()
                self._bed_aux_pause_time = time.time()
                self._bed_aux_is_paused = True
            except: pass

    def resume_bed_aux(self):
        if self.bed_aux_player and getattr(self, '_bed_aux_is_paused', False) and self._bed_aux_stream:
            try:
                self.bed_aux_player.start(self._bed_aux_stream)
                pause_duration = time.time() - self._bed_aux_pause_time
                self._bed_aux_start_time += pause_duration
                self._bed_aux_is_paused = False
            except: pass

    def get_tts_aux_position(self) -> int:
        if self.tts_aux_player and self._tts_aux_start_time > 0:
            if getattr(self, '_tts_aux_is_paused', False):
                return int((self._tts_aux_pause_time - self._tts_aux_start_time) * 1000)
            return int((time.time() - self._tts_aux_start_time) * 1000)
        return 0

    def is_tts_aux_playing(self) -> bool:
        return self._tts_aux_start_time > 0 and (time.time() - self._tts_aux_start_time) < (self._tts_aux_duration / 1000.0)

    def seek_tts_aux(self, position_ms: int):
        if not getattr(self, '_tts_aux_file', None) or not os.path.exists(self._tts_aux_file): return
        try:
            if self.tts_aux_player: self.tts_aux_player.stop()
            seek_frame = int((position_ms / 1000.0) * self._tts_aux_sample_rate)
            self._tts_aux_stream = miniaudio.stream_file(self._tts_aux_file, seek_frame=seek_frame)
            if self.tts_aux_player: self.tts_aux_player.start(self._tts_aux_stream)
            self._tts_aux_start_time = time.time() - (position_ms / 1000.0)
        except Exception as e: safe_log(f"AudioEngine: Erro seek TTS Aux: {e}")

    def get_tts_aux_duration(self) -> int:
        return max(0, getattr(self, '_tts_aux_duration', 0))

    def pause_prelisten(self):
        if self.prelisten_player and not getattr(self, '_prelisten_is_paused', False):
            self._prelisten_offset_ms = self.get_prelisten_position()
            self.prelisten_player.stop()
            self._prelisten_is_paused = True

    def resume_prelisten(self):
        if self.prelisten_player and getattr(self, '_prelisten_is_paused', False):
            # stream_file é um generator: recomeça do ponto pausado
            self.seek_prelisten(self._prelisten_offset_ms)

    def is_prelisten_playing(self) -> bool:
        return self.prelisten_player is not None and not getattr(self, '_prelisten_is_paused', False)

    def get_prelisten_position(self) -> int:
        if not self.prelisten_player: return 0
        off = getattr(self, '_prelisten_offset_ms', 0)
        if getattr(self, '_prelisten_is_paused', False): return off
        return off + int((time.time() - getattr(self, '_prelisten_t0', time.time())) * 1000)

    def get_prelisten_duration(self) -> int:
        return getattr(self, '_prelisten_duration_ms', 0) if self.prelisten_player else 0

    def seek_prelisten(self, position_ms: int):
        if not getattr(self, '_prelisten_file', None) or not os.path.exists(self._prelisten_file): return
        try:
            if self.prelisten_player: self.prelisten_player.stop()
            info = miniaudio.get_file_info(self._prelisten_file)
            seek_frame = int((position_ms / 1000.0) * info.sample_rate)
            self._prelisten_stream = self._with_volume(miniaudio.stream_file(self._prelisten_file, seek_frame=seek_frame))
            if self.prelisten_player: self.prelisten_player.start(self._prelisten_stream)
            self._prelisten_offset_ms = int(position_ms)
            self._prelisten_t0 = time.time()
            self._prelisten_is_paused = False
        except Exception as e: print(f"AudioEngine: Erro seek Pré-escuta: {e}")
    def get_prelisten_file(self) -> str:
        """Retorna o caminho do arquivo sendo ouvido na pré-escuta."""
        return getattr(self, '_prelisten_file', "")

    # ---- Microfones (mixer multicanal, ver src/player/mic_mixer.py) ----
    def set_mic_config(self, cfg: dict):
        """cfg: {"mics": [{"name","volume","enabled"}], "clean": bool, "gateDb": float}. Reinicia se estiver no ar."""
        cfg = cfg or {}
        old = getattr(self, "_mic_config", None) or {}
        strip = lambda c: (c.get("clean"), c.get("gateDb"), [(m.get("name"), m.get("enabled", True)) for m in c.get("mics", [])])
        mixer = getattr(self, "mic_mixer", None)
        if strip(cfg) == strip(old):   # só volume/nome mudou: ajusta ao vivo, sem reabrir (a voz não corta)
            self._mic_config = cfg
            if mixer:
                vols = [m.get("volume", 100) for m in cfg.get("mics", []) if m.get("enabled", True)]
                for ch, v in zip(mixer.channels, vols): ch.volume = max(0, int(v)) / 100.0
            return
        self._mic_config = cfg
        if getattr(self, "mic_mixer", None):
            self.set_microphone_enabled(True)

    def _main_output_ma_id(self):
        """Mesma placa da saída principal (VLC), achada pelo nome na lista do miniaudio; None = padrão."""
        vlc_id = getattr(self, "_current_output_device", "") or ""
        name = next((n for n, i in getattr(self, "_output_device_ids", {}).items() if i == vlc_id and i), "")
        if not name: return None
        try:
            for d in miniaudio.Devices().get_playbacks():
                if d["name"] in name or name in d["name"]: return d["id"]
        except Exception: pass
        return None

    def mic_speaking(self) -> bool:
        m = getattr(self, "mic_mixer", None)
        return bool(m and m.speaking)

    def mic_levels(self) -> list:
        m = getattr(self, "mic_mixer", None)
        return m.levels() if m else []

    def set_microphone_enabled(self, enabled: bool):
        """Abre/fecha os microfones: vão para a saída principal, tratados e somados."""
        self.stop_microphone()
        if not enabled: return
        try:
            from src.player.mic_mixer import MicMixer
            cfg = getattr(self, "_mic_config", None) or {}
            mics = cfg.get("mics") or [{"name": "", "volume": 100, "enabled": True}]
            caps = miniaudio.Devices().get_captures()
            chosen = []
            for m in mics:
                if not m.get("enabled", True): continue
                dev = next((c["id"] for c in caps if m.get("name") and c["name"] == m["name"]), None)
                chosen.append({"device_id": dev, "volume": m.get("volume", 100)})
            if not chosen: return
            port = self.get_internal_port('mic') if getattr(self, '_internal_streaming', False) and hasattr(self, 'get_internal_port') else 0
            self.mic_mixer = MicMixer(chosen, self._main_output_ma_id(), clean=cfg.get("clean", True),
                                      gate_db=float(cfg.get("gateDb", -45)), udp_port=port or 0)
            self.mic_mixer.start()
            safe_log(f"AudioEngine: {len(chosen)} microfone(s) no ar (tratamento={'sim' if cfg.get('clean', True) else 'não'})")
        except Exception as e:
            safe_log(f"AudioEngine: Erro ao abrir microfones: {e}")
            self.stop_microphone()
    def stop_microphone(self):
        if getattr(self, "mic_mixer", None):
            self.mic_mixer.stop(); self.mic_mixer = None
        if hasattr(self, 'mic_capture') and self.mic_capture:
            try: self.mic_capture.stop(); self.mic_capture.close()
            except: pass
            self.mic_capture = None
        if hasattr(self, 'mic_output') and self.mic_output:
            try: self.mic_output.stop(); self.mic_output.close()
            except: pass
            self.mic_output = None
        if hasattr(self, 'mic_loopback') and self.mic_loopback:
            if hasattr(self.mic_loopback, 'sock') and self.mic_loopback.sock:
                try: self.mic_loopback.sock.close()
                except: pass
            self.mic_loopback = None
        self.mic_cap_stream = None
        self.mic_play_stream = None
