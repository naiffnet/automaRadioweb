
import os
import sys

# Adiciona o diretório raiz ao path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.backend.services.streaming_service import StreamingService


def test_internal_mixer_command_v2():
    print("--- Testando Geração de Comando para Mixer Interno (v2 - Listener) ---")
    ss = StreamingService()
    
    config = {
        'dispositivo_audio': "💎 [INTERNO] Mixagem do Sistema",
        'servidor_endereco': "radio.exemplo.com",
        'porta': 8000,
        'usuario': "source",
        'senha_stream': "senha123",
        'mount_point': "/live",
        'bitrate': 128,
        'formato': "mp3",
        'servidor_tipo': "icecast"
    }
    
    cmd = ss._build_ffmpeg_command(config)
    cmd_str = " ".join(cmd)
    
    print(f"Comando Gerado:\n{cmd_str}\n")
    
    # Verificações
    errors = []
    
    # 1. Verificar inputs de VLC (TS) com listen=1
    for p in [12001, 12002, 12003, 12004, 12005]:
        expected = f"udp://127.0.0.1:{p}?listen=1"
        if expected not in cmd_str:
            errors.append(f"Porta VLC {p} faltando 'listen=1' ou mal formatada.")
            
    # 2. Verificar inputs de Miniaudio (RAW) com listen=1
    for p in [12006, 12007, 12008]:
        expected = f"-f s16le -ac 2 -ar 44100 -i udp://127.0.0.1:{p}?listen=1"
        if expected not in cmd_str:
            errors.append(f"Porta RAW {p} faltando 'listen=1' ou mal formatada.")
            
    # 3. Verificar filtro amix
    if "amix=inputs=8" not in cmd_str:
        errors.append("Filtro amix=inputs=8 faltando.")
        
    if not errors:
        print("✅ Geração de comando (v2) validada com sucesso!")
        return True
    else:
        print("❌ Erros encontrados:")
        for e in errors:
            print(f"  - {e}")
        return False

if __name__ == "__main__":
    success = test_internal_mixer_command_v2()
    sys.exit(0 if success else 1)
