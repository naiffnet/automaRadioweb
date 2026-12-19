import os
import sys
import time

# Add project root to path
sys.path.append(os.getcwd())

from PyQt6.QtCore import QCoreApplication

from src.backend.services.network_service import NetworkService


def test_network_functionality():
    app = QCoreApplication(sys.argv)
    print("--- Testing NetworkService ---")
    
    service = NetworkService()
    
    # Aguarda o primeiro loop de monitoramento
    print("Verificando conexão inicial...")
    time.sleep(2)
    
    print(f"Status Online: {service.isOnline}")
    print(f"Ping: {service.currentPing}ms")
    print(f"Qualidade: {service.connectionQuality}")
    
    # Teste de host customizado
    custom_host = "google.com"
    print(f"Testando host customizado ({custom_host})...")
    ping = service.test_custom_host(custom_host)
    print(f"Ping customizado: {ping}ms")
    
    if service.isOnline and ping > 0:
        print("\n✨ TESTE PASSOU! O serviço detectou a internet e mediu a latência corretamente.")
    else:
        print("\n⚠️ ALERTA: O serviço pode estar offline ou o ping falhou.")
    
    # Encerra o monitoramento para o script terminar
    service.stop_monitoring()
    return True

if __name__ == "__main__":
    test_network_functionality()
