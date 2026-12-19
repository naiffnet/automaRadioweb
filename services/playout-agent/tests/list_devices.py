import subprocess


def list_audio_devices():
    print("Listando dispositivos de áudio via FFmpeg (DirectShow)...")
    try:
        # No Windows, ffmpeg envia a lista de dispositivos para o stderr
        result = subprocess.run(
            ["ffmpeg", "-list_devices", "true", "-f", "dshow", "-i", "dummy"],
            stderr=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
            encoding='utf-8',
            errors='ignore'
        )
        
        output = result.stderr
        print("\n--- Saída do FFmpeg ---")
        print(output)
        
        # Salva em um arquivo para análise posterior se necessário
        with open("audio_devices.txt", "w", encoding='utf-8') as f:
            f.write(output)
            
        print("\n--- Fim da lista ---")
    except Exception as e:
        print(f"Erro ao listar dispositivos: {e}")

if __name__ == "__main__":
    list_audio_devices()
