import json
import subprocess
import sys
from typing import Optional


class KokoroMixin:
    """Mixin para lógica do motor Kokoro (Servidor Persistente)."""

    def _start_kokoro_server(self) -> bool:
        """Inicia o servidor persistente de síntese Kokoro."""
        if hasattr(self, '_kokoro_server_process') and self._kokoro_server_process and self._kokoro_server_process.poll() is None:
            return True

        try:
            self._kokoro_server_process = subprocess.Popen(
                [sys.executable, str(self.KOKORO_SERVER)],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1
            )
            print("[VoiceEngine] Servidor Kokoro iniciado com sucesso!")
            return True
        except Exception as e:
            print(f"[VoiceEngine] Erro ao iniciar servidor Kokoro: {e}")
            self._kokoro_server_process = None
            return False

    def _send_kokoro_command(self, cmd: dict) -> Optional[dict]:
        """Envia comando JSON ao servidor Kokoro e retorna resposta."""
        if not hasattr(self, '_kokoro_server_process') or not self._kokoro_server_process or self._kokoro_server_process.poll() is not None:
            if not self._start_kokoro_server():
                return None
        try:
            self._kokoro_server_process.stdin.write(json.dumps(cmd) + "\n")
            self._kokoro_server_process.stdin.flush()
            response = self._kokoro_server_process.stdout.readline()
            if response:
                return json.loads(response.strip())
        except Exception as e:
            print(f"[VoiceEngine] Erro de comunicação com servidor Kokoro: {e}")
        return None

    def _synthesize_via_kokoro_server(self, text: str, model_path: str, voices_path: str,
                                     voice_name: str, output_path: str, speed: float) -> bool:
        """Sintetiza usando o servidor persistente Kokoro."""
        result = self._send_kokoro_command({
            "action": "synthesize",
            "model": model_path,
            "voices": voices_path,
            "voice": voice_name,
            "text": text,
            "output": output_path,
            "speed": speed
        })

        if result and result.get("status") == "ok":
            print(f"[VoiceEngine] Síntese Kokoro via servidor: {result.get('duration_ms', 0)}ms")
            return True
        return False

    def _stop_kokoro_server(self):
        if hasattr(self, '_kokoro_server_process') and self._kokoro_server_process and self._kokoro_server_process.poll() is None:
            try:
                self._send_kokoro_command({"action": "shutdown"})
                self._kokoro_server_process.wait(timeout=2)
            except:
                self._kokoro_server_process.terminate()
            self._kokoro_server_process = None
