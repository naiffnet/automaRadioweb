"""
═══════════════════════════════════════════════════════════════════════════════
                    PIPER SUBPROCESS - Síntese de Voz Isolada
═══════════════════════════════════════════════════════════════════════════════

Executa síntese Piper em processo separado para evitar conflito PyQt6/onnxruntime.
"""

import os
import sys
import wave
from typing import Optional


def synthesize(model_path: str, text: str, output_path: str, length_scale: float = 1.0, noise_scale: float = 0.667, noise_w: float = 0.8, speaker_id: Optional[int] = None) -> bool:
    """
    Sintetiza texto usando Piper TTS com suporte a múltiplas versões de API.
    
    Args:
        model_path: Caminho do modelo ONNX
        text: Texto a ser sintetizado
        output_path: Caminho do arquivo WAV de saída
        length_scale: Fator de duração (1.0 = normal, >1.0 = mais lento)
        noise_scale: Variância do fonema (tonalidade/emoção, padrão 0.667)
        noise_w: Cadência (padrão 0.8)
        
    Returns:
        True se sucesso, False se erro
    """
    try:
        from piper import PiperVoice
        from piper.config import SynthesisConfig

        # Carrega o modelo
        print(f"[Piper] Carregando modelo: {os.path.basename(model_path)}")
        voice = PiperVoice.load(model_path)

        # Cria a configuração de síntese
        syn_config = SynthesisConfig(
            speaker_id=speaker_id,
            length_scale=length_scale,
            noise_scale=noise_scale,
            noise_w_scale=noise_w
        )

        # Abre o arquivo wave para escrita
        with wave.open(output_path, 'wb') as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)  # 16-bit
            wav_file.setframerate(voice.config.sample_rate)

            # API do Piper: sintetiza o texto
            audio_generator = voice.synthesize(text, syn_config=syn_config)

            # Se for um gerador (comum), iteramos e escrevemos frames
            if hasattr(audio_generator, "__iter__"):
                for chunk in audio_generator:
                    if hasattr(chunk, 'audio_int16_array'):
                        wav_file.writeframes(chunk.audio_int16_array.tobytes())
                    elif hasattr(chunk, 'audio_bytes'):
                        wav_file.writeframes(chunk.audio_bytes)
                    elif hasattr(chunk, 'audio'):
                        wav_file.writeframes(chunk.audio)
                    elif isinstance(chunk, (bytes, bytearray)):
                        wav_file.writeframes(chunk)
            else:
                # Se não for iterável, tentamos o método que aceita o wav_file (API alternativa)
                voice.synthesize(text, wav_file)

        # Validação final: Header WAV padrão tem 44 bytes.
        if os.path.exists(output_path) and os.path.getsize(output_path) > 1024:
            return True
        else:
            size = os.path.getsize(output_path) if os.path.exists(output_path) else 0
            print(f"Erro: Áudio gerado é muito curto ou inválido ({size} bytes)", file=sys.stderr)
            return False

    except Exception as e:
        import traceback
        print(f"Erro na síntese Piper: {e}", file=sys.stderr)
        traceback.print_exc(file=sys.stderr)
        return False


if __name__ == "__main__":
    if len(sys.argv) < 4:
        print("Usage: piper_subprocess.py <model_path> <output_path> <length_scale> [noise_scale] [noise_w]")
        sys.exit(1)

    model_path = sys.argv[1]
    output_path = sys.argv[2]
    length_scale = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
    noise_scale = float(sys.argv[4]) if len(sys.argv) > 4 else 0.667
    noise_w = float(sys.argv[5]) if len(sys.argv) > 5 else 0.8
    speaker_id = int(sys.argv[6]) if len(sys.argv) > 6 else None

    # Lê texto do stdin de forma robusta e forçamos UTF-8
    try:
        raw_text = sys.stdin.buffer.read()
        text = raw_text.decode('utf-8', errors='replace').strip()
    except Exception as e:
        print(f"Erro ao ler stdin: {e}", file=sys.stderr)
        sys.exit(1)

    if not text:
        print("Erro: texto vazio", file=sys.stderr)
        sys.exit(1)

    success = synthesize(model_path, text, output_path, length_scale=length_scale, noise_scale=noise_scale, noise_w=noise_w, speaker_id=speaker_id)

    sys.exit(0 if success else 1)
