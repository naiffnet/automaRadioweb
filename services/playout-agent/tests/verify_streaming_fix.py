
import os
import sys

# Adiciona o diretório raiz ao path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.backend.services.streaming_service import StreamingService


def test_streaming_fix():
    print("--- Testando Correção de Conexão e Bridge (v3) ---")
    ss = StreamingService()
    
    config = {
        'dispositivo_audio': "💎 [INTERNO] Mixagem do Sistema",
        'servidor_endereco': "radio.exemplo.com",
        'porta': "80.0", # Passando como string float
        'usuario': "source",
        'senha_stream': "senha123",
        'mount_point': "/live",
        'bitrate': "128.0",
        'formato': "mp3",
        'servidor_tipo': "icecast"
    }
    
    cmd = ss._build_ffmpeg_command(config)
    cmd_str = " ".join(cmd)
    
    print(f"Comando Gerado:\n{cmd_str}\n")
    
    errors = []
    
    # 1. Verificar porta inteira
    if "radio.exemplo.com:80/" not in cmd_str:
        errors.append("Porta não foi convertida para inteiro (esperado :80/).")
        
    # 2. Verificar bitrate inteiro
    if "-ab 128k" not in cmd_str:
        errors.append("Bitrate não foi convertido para inteiro (esperado 128k).")

    # 3. Verificar anullsrc
    if "anullsrc" not in cmd_str:
        errors.append("Silent master (anullsrc) faltando.")
        
    # 4. Verificar amix=inputs=9
    if "amix=inputs=9" not in cmd_str:
        errors.append("Mixer esperado com 9 entradas (anullsrc + 8 UDP).")
        
    # 5. Verificar timeouts
    if "timeout=5000000" not in cmd_str:
        errors.append("Timeouts UDP faltando.")
        
    if not errors:
        print("✅ Geração de comando (v3) validada com sucesso!")
        return True
    else:
        print("❌ Erros encontrados:")
        for e in errors:
            print(f"  - {e}")
        return False

if __name__ == "__main__":
    success = test_streaming_fix()
    sys.exit(0 if success else 1)
