import os
import sys
import time

# Adiciona o diretório raiz ao path (um nível acima de scripts/)
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(SCRIPT_DIR)
sys.path.insert(0, ROOT_DIR)

# Muda para o diretório raiz para que os caminhos relativos de dados funcionem
os.chdir(ROOT_DIR)

from PyQt6.QtWidgets import QApplication

from src.backend import Backend


def test_backend_init():
    app = QApplication(sys.argv)
    print(f"CWD: {os.getcwd()}")
    print("Iniciando Backend...")
    try:
        backend = Backend()
        print("Backend instanciado com sucesso.")
        
        # Simula o fluxo de inicialização
        print("Chamando backend.initialize()...")
        backend.initialize()
        
        print("Aguardando 2 segundos para processar eventos iniciais...")
        # Processa eventos por 2 segundos
        start_wait = time.time()
        while time.time() - start_wait < 2:
            app.processEvents()
            time.sleep(0.05)
        
        print("Chamando backend.handleStartup()...")
        backend.handleStartup()
        
        # Mantém rodando para ver os threads (AudioUtils, etc)
        print("Rodando loop por 5 segundos...")
        start_time = time.time()
        while time.time() - start_time < 5:
            app.processEvents()
            time.sleep(0.1)
            
        print("Teste finalizado sem crash fatal (Python).")
    except Exception as e:
        import traceback
        print("❌ CRITICAL EXCEPTION:")
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    test_backend_init()
