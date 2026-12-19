import json
import subprocess
import sys
from typing import Optional


class PiperMixin:
    """Mixin para lógica do motor Piper (Servidor Persistente)."""

    def _start_server(self) -> bool:
        """Inicia o servidor persistente de síntese Piper."""
        if hasattr(self, '_server_process') and self._server_process and self._server_process.poll() is None:
            return True

        try:
            self._server_process = subprocess.Popen(
                [sys.executable, str(self.PIPER_SERVER)],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1
            )
            print("[VoiceEngine] Servidor Piper iniciado com sucesso!")
            return True
        except Exception as e:
            print(f"[VoiceEngine] Erro ao iniciar servidor Piper: {e}")
            self._server_process = None
            return False

    def _send_server_command(self, cmd: dict) -> Optional[dict]:
        """Envia comando JSON ao servidor e retorna resposta."""
        if not hasattr(self, '_server_process') or not self._server_process or self._server_process.poll() is not None:
            if not self._start_server():
                return None

        try:
            self._server_process.stdin.write(json.dumps(cmd) + "\n")
            self._server_process.stdin.flush()
            response = self._server_process.stdout.readline()
            if response:
                return json.loads(response.strip())
        except Exception as e:
            print(f"[VoiceEngine] Erro de comunicação com servidor Piper: {e}")
        return None

    def _synthesize_via_server(self, text: str, model_path: str, output_path: str,
                                length_scale: float, speaker_id: Optional[int],
                                noise_scale: float = 0.667, noise_w: float = 0.8) -> bool:
        """Sintetiza usando o servidor persistente Piper."""
        result = self._send_server_command({
            "action": "synthesize",
            "model": model_path,
            "text": text,
            "output": output_path,
            "length_scale": length_scale,
            "speaker_id": speaker_id,
            "noise_scale": noise_scale,
            "noise_w": noise_w
        })

        if result and result.get("status") == "ok":
            print(f"[VoiceEngine] Síntese Piper via servidor: {result.get('duration_ms', 0)}ms")
            return True
        return False

    def _stop_piper_server(self):
        if hasattr(self, '_server_process') and self._server_process and self._server_process.poll() is None:
            try:
                self._send_server_command({"action": "shutdown"})
                self._server_process.wait(timeout=2)
            except:
                self._server_process.terminate()
            self._server_process = None
