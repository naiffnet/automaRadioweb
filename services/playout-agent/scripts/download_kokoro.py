import os
import sys

# Adiciona o diretório raiz ao sys.path para importar src
sys.path.append(os.getcwd())

from src.ai.voice_engine import VoiceDownloader


def start_download():
    downloader = VoiceDownloader()
    print("[Download] Iniciando download do Kokoro v1.0 (Oficial)...")
    try:
        downloader.get_model_paths("kokoro_v1.0")
        print("[Download] Sucesso!")
    except Exception as e:
        print(f"[Download] Erro: {e}")

if __name__ == "__main__":
    start_download()
