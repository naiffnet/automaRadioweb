
from src.backend.services.streaming_service import StreamingService


def test_connectivity_check():
    svc = StreamingService()
    
    print("--- Testando Verificação de Conectividade ---")
    
    # 1. Teste com servidor online (Google DNS na porta 53 ou HTTP na 80 costuma funcionar)
    online_host = "google.com"
    online_port = 80
    if svc._check_server_reachability(online_host, online_port):
        print(f"✅ Caso 1 (Online): Detectado corretamente ({online_host}:{online_port})")
    else:
        print(f"❌ Caso 1 FAILED: Não detectou servidor online ({online_host}:{online_port})")
        
    # 2. Teste com servidor offline/inválido
    offline_host = "1.2.3.4"
    offline_port = 5555
    if not svc._check_server_reachability(offline_host, offline_port, timeout=1):
        print(f"✅ Caso 2 (Offline): Detectado corretamente ({offline_host}:{offline_port})")
    else:
        print(f"❌ Caso 2 FAILED: Identificou servidor offline como online ({offline_host}:{offline_port})")

    # 3. Teste com hostname inválido
    invalid_host = "servidor.que.nao.existe.xyz"
    if not svc._check_server_reachability(invalid_host, 80, timeout=1):
        print("✅ Caso 3 (Hostname Inválido): Detectado corretamente")
    else:
        print("❌ Caso 3 FAILED: Identificou hostname inexistente como online")

if __name__ == "__main__":
    test_connectivity_check()
