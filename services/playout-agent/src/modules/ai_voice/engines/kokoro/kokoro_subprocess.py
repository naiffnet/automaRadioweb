"""
═══════════════════════════════════════════════════════════════════════════════
                    KOKORO SUBPROCESS - Síntese de Voz de Alta Fidelidade
                    (Implementação Standalone - Sem Bug de Codec do Windows)
═══════════════════════════════════════════════════════════════════════════════

Executa síntese Kokoro TTS em processo separado com carregamento direto do ONNX.
"""

import os
import re
import sys
import wave

import numpy as np

# Constantes do modelo Kokoro v1.0
SAMPLE_RATE = 24000
MAX_PHONEME_LENGTH = 510

def get_vocab():
    """Gera vocabulário de fonemas para tokenização."""
    _pad = "$"
    _punctuation = ';:,.!?¡¿—…"«»"" '
    _letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
    _letters_ipa = "ɑɐɒæɓʙβɔɕçɗɖðʤəɘɚɛɜɝɞɟʄɡɠɢʛɦɧħɥʜɨɪʝɭɬɫɮʟɱɯɰŋɳɲɴøɵɸθœɶʘɹɺɾɻʀʁɽʂʃʈʧʉʊʋⱱʌɣɤʍχʎʏʑʐʒʔʡʕʢǀǁǂǃˈˌːˑʼʴʰʱʲʷˠˤ˞↓↑→↗↘'̩'ᵻ"
    symbols = [_pad] + list(_punctuation) + list(_letters) + list(_letters_ipa)
    return {s: i for i, s in enumerate(symbols)}

VOCAB = get_vocab()

def tokenize(phonemes: str) -> list:
    """Converte fonemas em tokens."""
    return [VOCAB.get(p, 0) for p in phonemes if p in VOCAB]

def synthesize(model_path: str, voices_path: str, voice_name: str, text: str, output_path: str, speed: float = 1.0) -> bool:
    """
    Sintetiza texto usando Kokoro TTS (implementação standalone).
    """
    try:
        from kokoro_onnx.tokenizer import phonemize
        from onnxruntime import InferenceSession

        # Carrega as vozes como NPZ (formato ZIP com arrays numpy)
        voices_data = np.load(voices_path, allow_pickle=True)

        # Carrega o modelo ONNX diretamente
        sess = InferenceSession(model_path)

        # Fonemaiza o texto
        phonemes = phonemize(text, "pt-br")

        # Split em batches se necessário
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

        batches = split_phonemes(phonemes)

        audio_parts = []
        for batch in batches:
            tokens = tokenize(batch)
            if len(tokens) > MAX_PHONEME_LENGTH:
                tokens = tokens[:MAX_PHONEME_LENGTH]

            # Obtém o estilo da voz
            style = np.array(voices_data[voice_name], dtype=np.float32)[len(tokens)]

            # Prepara tokens com padding
            padded_tokens = [[0, *tokens, 0]]

            # Executa inferência ONNX
            audio = sess.run(
                None,
                dict(
                    input_ids=padded_tokens,
                    style=style,
                    speed=np.ones(1, dtype=np.float32) * speed
                )
            )[0]
            audio_parts.append(audio)

        # Concatena todos os segmentos
        full_audio = np.concatenate(audio_parts) if audio_parts else np.array([], dtype=np.float32)

        # Converte para int16 (PCM 16-bit)
        samples_int16 = (full_audio * 32767).astype(np.int16)

        # Salva como WAVE
        with wave.open(output_path, 'wb') as wav_file:
            wav_file.setnchannels(1)  # Mono
            wav_file.setsampwidth(2)  # 16-bit
            wav_file.setframerate(SAMPLE_RATE)
            wav_file.writeframes(samples_int16.tobytes())

        return os.path.exists(output_path) and os.path.getsize(output_path) > 1024

    except Exception as e:
        import traceback
        print(f"Erro na síntese Kokoro: {e}", file=sys.stderr)
        traceback.print_exc(file=sys.stderr)
        return False

if __name__ == "__main__":
    if len(sys.argv) < 5:
        print("Usage: kokoro_subprocess.py <model_path> <voices_path> <voice_name> <output_path> [speed]")
        sys.exit(1)

    model_path = sys.argv[1]
    voices_path = sys.argv[2]
    voice_name = sys.argv[3]
    output_path = sys.argv[4]
    speed = float(sys.argv[5]) if len(sys.argv) > 5 else 1.0

    # Lê texto do stdin
    try:
        raw_text = sys.stdin.buffer.read()
        text = raw_text.decode('utf-8', errors='replace').strip()
    except Exception as e:
        print(f"Erro ao ler stdin: {e}", file=sys.stderr)
        sys.exit(1)

    if not text:
        print("Erro: texto vazio", file=sys.stderr)
        sys.exit(1)

    success = synthesize(model_path, voices_path, voice_name, text, output_path, speed=speed)
    sys.exit(0 if success else 1)
