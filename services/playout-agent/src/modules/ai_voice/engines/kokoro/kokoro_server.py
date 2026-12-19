"""
═══════════════════════════════════════════════════════════════════════════════
                    KOKORO SERVER - Servidor Persistente de Síntese
═══════════════════════════════════════════════════════════════════════════════

Servidor de síntese Kokoro que mantém os modelos carregados em memória.
Recebe comandos JSON via stdin e responde com paths de áudio gerados.

PROTOCOLO:
- Entrada (stdin):  {"action": "synthesize", "model": "path", "voices": "path", "voice": "name", "text": "texto", "output": "path", "speed": 1.0}
- Entrada (stdin):  {"action": "preload", "model": "path", "voices": "path"}
- Entrada (stdin):  {"action": "shutdown"}
- Saída (stdout):   {"status": "ok", "path": "output.wav", "duration_ms": 1234}
- Saída (stdout):   {"status": "error", "message": "erro"}
"""

import json
import re
import sys
import time
import wave
from typing import Any, Dict

import numpy as np

# Bibliotecas pesadas (importadas uma única vez)
try:
    # kokoro-onnx >= 0.6: vocabulário do modelo v1.0 + fonemização pt-br correta (nasais, "r", números)
    from kokoro_onnx import Kokoro
except ImportError:
    print("[KokoroServer] ERRO: Bibliotecas onnxruntime ou kokoro_onnx não instaladas.", file=sys.stderr)

# Constantes do modelo Kokoro v1.0
SAMPLE_RATE = 24000
MAX_PHONEME_LENGTH = 510

# Cache de modelos e vozes
_session = None
_voices_data = {}
_loaded_model_path = None
_loaded_voices_path = None

def get_vocab():
    _pad = "$"
    _punctuation = ';:,.!?¡¿—…"«»"" '
    _letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
    _letters_ipa = "ɑɐɒæɓʙβɔɕçɗɖðʤəɘɚɛɜɝɞɟʄɡɠɢʛɦɧħɥʜɨɪʝɭɬɫɮʟɱɯɰŋɳɲɴøɵɸθœɶʘɹɺɾɻʀʁɽʂʃʈʧʉʊʋⱱʌɣɤʍχʎʏʑʐʒʔʡʕʢǀǁǂǃˈˌːˑʼʴʰʱʲʷˠˤ˞↓↑→↗↘'̩'ᵻ"
    symbols = [_pad] + list(_punctuation) + list(_letters) + list(_letters_ipa)
    return {s: i for i, s in enumerate(symbols)}

VOCAB = get_vocab()

def tokenize(phonemes: str) -> list:
    return [VOCAB.get(p, 0) for p in phonemes if p in VOCAB]

def split_phonemes(phonemes: str):
    words = re.split(r"([.,!?;])", phonemes)
    batches = []
    current = ""
    for part in words:
        part = part.strip()
        if part:
            if len(current) + len(part) + 1 > MAX_PHONEME_LENGTH:
                batches.append(current.strip())
                current = part
            else:
                if part in ".,!?;":
                    current += part
                else:
                    if current:
                        current += " "
                    current += part
    if current:
        batches.append(current.strip())
    return batches

def _load_resources(model_path: str, voices_path: str):
    global _session, _voices_data, _loaded_model_path, _loaded_voices_path

    # Se já estiver carregado, pula
    if _loaded_model_path == model_path and _loaded_voices_path == voices_path:
        return

    start = time.time()

    # Otimização para latência (0 = auto, melhor para CPUs modernas)
    _session = Kokoro(model_path, voices_path)

    _loaded_model_path = model_path
    _loaded_voices_path = voices_path

    elapsed = (time.time() - start) * 1000
    print(f"[KokoroServer] Recursos carregados em {elapsed:.0f}ms", file=sys.stderr)

def _synthesize(model_path: str, voices_path: str, voice_name: str, text: str, output_path: str, speed: float = 1.0) -> Dict[str, Any]:
    start_time = time.time()

    try:
        _load_resources(model_path, voices_path)

        full_audio, sr = _session.create(text, voice=voice_name, speed=float(speed), lang="pt-br",
                                         sentence_pause=0.3, clause_pause=0.12)
        if full_audio is None or len(full_audio) == 0:
            return {"status": "error", "message": "Nenhum áudio gerado"}
        samples_int16 = (np.clip(full_audio, -1, 1) * 32767).astype(np.int16)

        with wave.open(output_path, 'wb') as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(SAMPLE_RATE)
            wav_file.writeframes(samples_int16.tobytes())

        elapsed_ms = int((time.time() - start_time) * 1000)
        return {"status": "ok", "path": output_path, "duration_ms": elapsed_ms}

    except Exception as e:
        import traceback
        traceback.print_exc(file=sys.stderr)
        return {"status": "error", "message": str(e)}

def run_server():
    print("[KokoroServer] Iniciado. Aguardando comandos...", file=sys.stderr)

    for line in sys.stdin:
        line = line.strip()
        if not line: continue

        try:
            cmd = json.loads(line)
            action = cmd.get("action", "")

            if action == "synthesize":
                result = _synthesize(
                    model_path=cmd["model"],
                    voices_path=cmd["voices"],
                    voice_name=cmd["voice"],
                    text=cmd["text"],
                    output_path=cmd["output"],
                    speed=cmd.get("speed", 1.0)
                )
                print(json.dumps(result), flush=True)

            elif action == "preload":
                _load_resources(cmd["model"], cmd["voices"])
                print(json.dumps({"status": "ok", "message": "Kokoro preloaded"}), flush=True)

            elif action == "shutdown":
                print(json.dumps({"status": "ok", "message": "Kokoro shutting down"}), flush=True)
                break

        except Exception as e:
            print(json.dumps({"status": "error", "message": str(e)}), flush=True)

if __name__ == "__main__":
    run_server()
