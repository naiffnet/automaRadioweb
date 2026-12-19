
import os
import sys

# Adiciona o diretório raiz ao path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.backend.services.streaming_service import StreamingService


def test_smart_poker_command():
    print("--- Testando Geração de Comando para Smart Poker (v4) ---")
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
    
    errors = []
    
    # 1. Verificar anullsrc
    if "anullsrc" not in cmd_str:
        errors.append("Silent master (anullsrc) faltando.")
        
    # 2. Verificar inputs de VLC (TS) com -f mpegts
    for p in [12001, 12002, 12003, 12004, 12005]:
        expected = f"-f mpegts -i udp://127.0.0.1:{p}"
        if expected not in cmd_str:
            errors.append(f"Porta VLC {p} faltando '-f mpegts' ou mal formatada.")
            
    # 3. Verificar inputs de Miniaudio (RAW) com -f s16le
    for p in [12006, 12007, 12008]:
        expected = f"-f s16le -ac 2 -ar 44100 -i udp://127.0.0.1:{p}"
        if expected not in cmd_str:
            errors.append(f"Porta RAW {p} faltando '-f s16le' ou mal formatada.")
            
    # 4. Verificar amix=inputs=9
    if "amix=inputs=9" not in cmd_str:
        errors.append("Filtro amix=inputs=9 faltando.")
        
    if not errors:
        print("✅ Geração de comando (v4) validada com sucesso!")
        return True
    else:
        print("❌ Erros encontrados:")
        for e in errors:
            print(f"  - {e}")
        return False

if __name__ == "__main__":
    success = test_smart_poker_command()
    sys.exit(0 if success else 1)
