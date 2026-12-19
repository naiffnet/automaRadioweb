import os
import sys

# Adiciona o diretório src ao path
ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT_DIR)

from PyQt6.QtWidgets import QApplication
from src.backend.backend import Backend

def test_multiuser():
    app = QApplication(sys.argv)
    backend = Backend()
    
    user_service = backend.user_service
    print(f"Usuários disponíveis: {user_service.users}")
    
    # Teste 1: Login como 'Locutor_A'
    print("\n--- Testando Login: Locutor_A ---")
    user_service.login("Locutor_A")
    
    expected_settings = os.path.join(ROOT_DIR, "data", "profiles", "Locutor_A", "settings.json")
    expected_cartridge = os.path.join(ROOT_DIR, "data", "profiles", "Locutor_A", "cartridge.json")
    
    print(f"Path Configurações: {backend.settings_service._settings.get('_lastModified', 'N/A')}")
    print(f"Path Cartucheira: {backend.cartridge._data_path}")
    
    if "Locutor_A" in backend.cartridge._data_path:
        print("✅ Cartucheira apontando para pasta do usuário.")
    else:
        print("❌ Falha no path da cartucheira.")

    # Teste 2: Criar novo usuário 'Operador_X'
    print("\n--- Testando Criação: Operador_X ---")
    user_service.create_user("Operador_X")
    print(f"Usuários agora: {user_service.users}")
    
    if "Operador_X" in user_service.users:
        print("✅ Usuário criado com sucesso.")
    else:
        print("❌ Falha ao criar usuário.")

    print("\nVerificação concluída. Encerrando...")
    sys.exit(0)

if __name__ == "__main__":
    test_multiuser()
