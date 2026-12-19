import os
import subprocess
import sys

# Adiciona o diretório raiz ao sys.path
sys.path.append(os.getcwd())

def test():
    # Caminhos
    model_path = "data/voices/kokoro_v1.0.onnx"
    voices_path = "data/voices/kokoro_v1.0.bin"
    output_wav = "test_kokoro_output.wav"
    voice_name = "pf_dora"

    # Texto de teste
    text = "Olá! Esta é uma demonstração da voz de alta fidelidade do Kokoro."

    # Usa o kokoro_subprocess.py diretamente
    script_path = "src/ai/kokoro_subprocess.py"

    print("Executando subprocess Kokoro...")
    result = subprocess.run(
        [sys.executable, script_path, model_path, voices_path, voice_name, output_wav, "1.0"],
        input=text.encode('utf-8'),
        capture_output=True,
        timeout=120
    )

    if result.returncode == 0 and os.path.exists(output_wav):
        print(f"SUCESSO! Arquivo gerado: {output_wav}")
        print(f"Tamanho: {os.path.getsize(output_wav)} bytes")
    else:
        print("ERRO!")
        print(f"STDOUT: {result.stdout.decode('utf-8', errors='replace')}")
        print(f"STDERR: {result.stderr.decode('utf-8', errors='replace')}")

if __name__ == "__main__":
    test()
