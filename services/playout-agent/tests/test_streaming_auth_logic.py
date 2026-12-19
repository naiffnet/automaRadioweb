
from src.backend.services.streaming_service import StreamingService


def test_auth_logic():
    svc = StreamingService()
    
    # Caso 1: Usuário Vazio (Deve usar 'source')
    config_empty = {
        'servidor_endereco': 'radio.com',
        'porta': 8000,
        'usuario': '',
        'senha_stream': 'pass123',
        'mount_point': '/live',
        'bitrate': 128,
        'formato': 'mp3',
        'servidor_tipo': 'icecast'
    }
    
    cmd_empty = svc._build_ffmpeg_command(config_empty)
    url_empty = cmd_empty[-1]
    expected_empty = "icecast://source:pass123@radio.com:8000/live"
    
    if url_empty == expected_empty:
        print("✅ Caso 1 (Vazio -> source): PASS")
    else:
        print(f"❌ Caso 1 FAILED: Expected {expected_empty}, got {url_empty}")

    # Caso 2: Usuário Customizado (Deve respeitar)
    config_custom = config_empty.copy()
    config_custom['usuario'] = 'admin'
    
    cmd_custom = svc._build_ffmpeg_command(config_custom)
    url_custom = cmd_custom[-1]
    expected_custom = "icecast://admin:pass123@radio.com:8000/live"
    
    if url_custom == expected_custom:
        print("✅ Caso 2 (Custom -> admin): PASS")
    else:
        print(f"❌ Caso 2 FAILED: Expected {expected_custom}, got {url_custom}")

    # Caso 3: Sem campo usuário (Deve usar 'source')
    config_none = config_empty.copy()
    del config_none['usuario']
    
    cmd_none = svc._build_ffmpeg_command(config_none)
    url_none = cmd_none[-1]
    
    if url_none == expected_empty:
        print("✅ Caso 3 (None -> source): PASS")
    else:
        print(f"❌ Caso 3 FAILED: Expected {expected_empty}, got {url_none}")

if __name__ == "__main__":
    test_auth_logic()
