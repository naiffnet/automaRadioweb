import subprocess
import sys
from pathlib import Path
from typing import Optional

from PyQt6.QtCore import QThread, pyqtSignal


class SynthesisWorker(QThread):
    """Worker thread para síntese de voz assíncrona via subprocess."""

    finished = pyqtSignal(str)  # Caminho do arquivo gerado
    error = pyqtSignal(str)     # Mensagem de erro
    progress = pyqtSignal(str)  # Status de progresso

    def __init__(self, text: str, model_path: str, output_path: str, length_scale: float = 1.0,
                 speaker_id: Optional[int] = None, engine: str = "piper", voices_path: Optional[str] = None,
                 voice_name: Optional[str] = None, noise_scale: float = 0.9, noise_w: float = 1.0,
                 piper_script: str = "", kokoro_script: str = ""):
        super().__init__()
        self.text = text
        self.model_path = model_path
        self.output_path = output_path
        self.length_scale = length_scale
        self.speaker_id = speaker_id
        self.engine = engine
        self.voices_path = voices_path
        self.voice_name = voice_name
        self.noise_scale = noise_scale
        self.noise_w = noise_w
        self.piper_script = piper_script
        self.kokoro_script = kokoro_script

    def run(self):
        """Executa a síntese em subprocess separado."""
        try:
            self.progress.emit("Sintetizando voz...")

            if self.engine == "kokoro":
                speed = 1.0 / self.length_scale
                args = [sys.executable, self.kokoro_script, self.model_path, self.voices_path,
                        self.voice_name, self.output_path, str(speed)]
            else:
                args = [sys.executable, self.piper_script, self.model_path, self.output_path,
                        str(self.length_scale), str(self.noise_scale), str(self.noise_w)]
                if self.speaker_id is not None:
                    args.append(str(self.speaker_id))

            result = subprocess.run(args, input=self.text.encode('utf-8'), capture_output=True, timeout=180)

            if result.returncode == 0 and Path(self.output_path).exists():
                self.progress.emit("Síntese concluída!")
                self.finished.emit(self.output_path)
            else:
                error_msg = result.stderr.decode('utf-8', errors='replace') if result.stderr else "Erro desconhecido"
                self.error.emit(f"Erro na síntese: {error_msg}")
        except Exception as e:
            self.error.emit(f"Erro na síntese: {str(e)}")
