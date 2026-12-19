"""
═══════════════════════════════════════════════════════════════════════════════
                    PIPER SERVER - Servidor Persistente de Síntese
═══════════════════════════════════════════════════════════════════════════════

Servidor de síntese Piper que mantém os modelos carregados em memória.
Recebe comandos JSON via stdin e responde com paths de áudio gerados.

PROTOCOLO:
- Entrada (stdin):  {"action": "synthesize", "model": "path", "text": "texto", "output": "path", "length_scale": 1.0, "speaker_id": null}
- Entrada (stdin):  {"action": "preload", "model": "path"}
- Entrada (stdin):  {"action": "shutdown"}
- Saída (stdout):   {"status": "ok", "path": "output.wav", "duration_ms": 1234}
- Saída (stdout):   {"status": "error", "message": "erro"}
"""

import json
import os
import sys
import time
import wave
from typing import Any, Dict, Optional

# Cache de modelos carregados
_loaded_models: Dict[str, Any] = {}
_piper_available = False

def _ensure_piper():
    """Garante que o Piper está disponível e configura ONNX para PCs fracos"""
    global _piper_available
    try:
        # Limita threads ONNX para PCs fracos (2 threads = bom balanço CPU/performance)
        import os
        os.environ["OMP_NUM_THREADS"] = "2"
        os.environ["ONNX_NUM_THREADS"] = "2"

        from piper import PiperVoice
        from piper.config import SynthesisConfig
        _piper_available = True
        return True
    except ImportError:
        _piper_available = False
        return False

def _load_model(model_path: str):
    """Carrega um modelo e mantém em cache"""
    global _loaded_models

    if model_path in _loaded_models:
        return _loaded_models[model_path]

    from piper import PiperVoice

    start = time.time()
    voice = PiperVoice.load(model_path)
    elapsed = (time.time() - start) * 1000

    _loaded_models[model_path] = voice
    print(f"[PiperServer] Modelo carregado em {elapsed:.0f}ms: {os.path.basename(model_path)}", file=sys.stderr)

    return voice

def _synthesize(model_path: str, text: str, output_path: str,
                length_scale: float = 1.0, noise_scale: float = 0.667,
                noise_w: float = 0.8, speaker_id: Optional[int] = None) -> Dict[str, Any]:
    """Sintetiza texto usando modelo em cache"""
    from piper.config import SynthesisConfig

    start = time.time()

    try:
        voice = _load_model(model_path)

        syn_config = SynthesisConfig(
            speaker_id=speaker_id,
            length_scale=length_scale,
            noise_scale=noise_scale,
            noise_w_scale=noise_w
        )

        with wave.open(output_path, 'wb') as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(voice.config.sample_rate)

            audio_generator = voice.synthesize(text, syn_config=syn_config)

            if hasattr(audio_generator, "__iter__"):
                # Pausa curta entre frases (o Piper devolve um chunk por frase, que antes saíam colados)
                gap = b"\x00\x00" * int(voice.config.sample_rate * 0.28)
                for n, chunk in enumerate(audio_generator):
                    if n: wav_file.writeframes(gap)
                    if hasattr(chunk, 'audio_int16_array'):
                        wav_file.writeframes(chunk.audio_int16_array.tobytes())
                    elif hasattr(chunk, 'audio_bytes'):
                        wav_file.writeframes(chunk.audio_bytes)
                    elif hasattr(chunk, 'audio'):
                        wav_file.writeframes(chunk.audio)
                    elif isinstance(chunk, (bytes, bytearray)):
                        wav_file.writeframes(chunk)
            else:
                voice.synthesize(text, wav_file)

        elapsed_ms = int((time.time() - start) * 1000)

        if os.path.exists(output_path) and os.path.getsize(output_path) > 1024:
            return {"status": "ok", "path": output_path, "duration_ms": elapsed_ms}
        else:
            return {"status": "error", "message": "Arquivo de áudio inválido"}

    except Exception as e:
        return {"status": "error", "message": str(e)}

def _preload(model_path: str) -> Dict[str, Any]:
    """Pré-carrega um modelo em memória"""
    try:
        _load_model(model_path)
        return {"status": "ok", "message": f"Modelo pré-carregado: {os.path.basename(model_path)}"}
    except Exception as e:
        return {"status": "error", "message": str(e)}

def run_server():
    """Loop principal do servidor"""
    if not _ensure_piper():
        print(json.dumps({"status": "error", "message": "Piper TTS não instalado"}))
        sys.exit(1)

    print("[PiperServer] Servidor iniciado. Aguardando comandos...", file=sys.stderr)

    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue

        try:
            cmd = json.loads(line)
            action = cmd.get("action", "")

            if action == "synthesize":
                result = _synthesize(
                    model_path=cmd["model"],
                    text=cmd["text"],
                    output_path=cmd["output"],
                    length_scale=cmd.get("length_scale", 1.0),
                    noise_scale=cmd.get("noise_scale", 0.667),
                    noise_w=cmd.get("noise_w", 0.8),
                    speaker_id=cmd.get("speaker_id")
                )
                print(json.dumps(result), flush=True)

            elif action == "preload":
                result = _preload(cmd["model"])
                print(json.dumps(result), flush=True)

            elif action == "shutdown":
                print(json.dumps({"status": "ok", "message": "Servidor encerrado"}), flush=True)
                break

            else:
                print(json.dumps({"status": "error", "message": f"Ação desconhecida: {action}"}), flush=True)

        except json.JSONDecodeError as e:
            print(json.dumps({"status": "error", "message": f"JSON inválido: {e}"}), flush=True)
        except Exception as e:
            print(json.dumps({"status": "error", "message": str(e)}), flush=True)

    print("[PiperServer] Servidor encerrado.", file=sys.stderr)

if __name__ == "__main__":
    run_server()
