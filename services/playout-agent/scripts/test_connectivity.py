import socket
import os

def get_local_ip():
    try:
        # Tenta conectar a um IP externo para descobrir a interface padrão
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

def check_port(port):
    import socket
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex(('localhost', port)) == 0

def main():
    print("=" * 50)
    print("  MEDIAPLAYOUT - CONNECTIVITY HELPER")
    print("=" * 50)
    
    ip = get_local_ip()
    print(f"\n[INFO] Seu IP Local: {ip}")
    print(f"[TIP] Use este IP nos outros dispositivos para conectar:")
    print(f"      python main_qml.py --remote http://{ip}:5000")
    
    print("\n[INFO] Verificando Servidor Local...")
    if check_port(5000):
        print("[OK] Servidor Socket.io detectado na porta 5000.")
    else:
        print("[AVISO] Nenhum servidor detectado na porta 5000.")
        print("        Certifique-se de rodar 'python main_headless.py' ou 'docker-compose up'.")

    if check_port(8000):
        print("[OK] Servidor Icecast detectado na porta 8000.")
    else:
        print("[AVISO] Nenhum servidor Icecast detectado na porta 8000.")

    print("\n" + "=" * 50)
    print("  Pronto para testar remotamente!")
    print("=" * 50)

if __name__ == "__main__":
    main()
