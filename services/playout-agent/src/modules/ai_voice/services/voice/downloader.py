import urllib.request
from pathlib import Path
from typing import Tuple


class VoiceDownloader:
    """Baixa modelos de voz do Piper e Kokoro."""

    # URLs dos modelos
    VOICE_URLS = {
        "faber_medium": {
            "model": "https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/pt/pt_BR/faber/medium/pt_BR-faber-medium.onnx",
            "config": "https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/pt/pt_BR/faber/medium/pt_BR-faber-medium.onnx.json",
        },
        "cadu_medium": {
            "model": "https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/pt/pt_BR/cadu/medium/pt_BR-cadu-medium.onnx",
            "config": "https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/pt/pt_BR/cadu/medium/pt_BR-cadu-medium.onnx.json",
        },
        "jeff_medium": {
            "model": "https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/pt/pt_BR/jeff/medium/pt_BR-jeff-medium.onnx",
            "config": "https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/pt/pt_BR/jeff/medium/pt_BR-jeff-medium.onnx.json",
        },
        "kokoro_v1.0": {
            "model": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx",
            "config": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin",
        },
        "pf_dora": {
            "model": "shared:kokoro_v1.0",
            "config": "shared:kokoro_v1.0",
        },
        "pm_alex": {
            "model": "shared:kokoro_v1.0",
            "config": "shared:kokoro_v1.0",
        }
    }

    def __init__(self, voices_dir: str = "data/voices"):
        self.voices_dir = Path(voices_dir)
        self.voices_dir.mkdir(parents=True, exist_ok=True)

    def is_downloaded(self, voice_id: str) -> bool:
        """Verifica se um modelo/voz já foi baixado."""
        if voice_id not in self.VOICE_URLS:
            return False
        urls = self.VOICE_URLS[voice_id]

        model_id = voice_id
        if isinstance(urls["model"], str) and urls["model"].startswith("shared:"):
            model_id = urls["model"].split(":")[1]

        model_path = self.voices_dir / f"{model_id}.onnx"
        config_ext = "onnx.json" if "json" in urls["config"] else "bin"
        config_path = self.voices_dir / f"{voice_id}.{config_ext}"

        return model_path.exists() and config_path.exists()

    def download(self, voice_id: str) -> Tuple[str, str]:
        """Baixa um modelo de voz."""
        if voice_id not in self.VOICE_URLS:
            raise ValueError(f"Voz desconhecida: {voice_id}")

        urls = self.VOICE_URLS[voice_id]

        # Trata modelo compartilhado
        model_id = voice_id
        if isinstance(urls["model"], str) and urls["model"].startswith("shared:"):
            model_id = urls["model"].split(":")[1]
            self.download(model_id)
            model_path = self.voices_dir / f"{model_id}.onnx"
        else:
            model_path = self.voices_dir / f"{voice_id}.onnx"
            if not model_path.exists():
                print(f"[VoiceDownloader] Baixando modelo ONNX para {voice_id}...")
                urllib.request.urlretrieve(urls["model"], model_path)

        # Baixa config/voices
        config_ext = "onnx.json" if "json" in urls["config"] else "bin"
        config_path = self.voices_dir / f"{voice_id}.{config_ext}"

        if not config_path.exists():
            print(f"[VoiceDownloader] Baixando config/weights para {voice_id}...")
            urllib.request.urlretrieve(urls["config"], config_path)

        return str(model_path), str(config_path)

    def get_model_paths(self, voice_id: str) -> Tuple[str, str]:
        """Retorna caminhos do modelo (baixa se necessário)."""
        if not self.is_downloaded(voice_id):
            return self.download(voice_id)

        urls = self.VOICE_URLS[voice_id]
        model_id = voice_id
        if isinstance(urls["model"], str) and urls["model"].startswith("shared:"):
            model_id = urls["model"].split(":")[1]

        model_path = self.voices_dir / f"{model_id}.onnx"
        config_ext = "onnx.json" if "json" in urls["config"] else "bin"
        config_path = self.voices_dir / f"{voice_id}.{config_ext}"

        return str(model_path), str(config_path)
