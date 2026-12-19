
import os
import sys

# Adiciona o diretório raiz ao path
sys.path.append(os.getcwd())

from PyQt6.QtCore import QVariant

from src.backend.services.streaming_service import StreamingService


def test_parse_config():
    service = StreamingService()
    
    # Teste 1: Dict puro
    cfg1 = {"servidor_endereco": "localhost", "porta": 8000}
    parsed1 = service._parse_config(cfg1)
    assert parsed1 == cfg1
    print("Teste 1 (Dict): OK")
    
    # Teste 2: QVariant de dict
    cfg2 = {"servidor_endereco": "127.0.0.1", "porta": "8080"}
    v2 = QVariant(cfg2)
    parsed2 = service._parse_config(v2)
    assert parsed2 == cfg2
    print("Teste 2 (QVariant): OK")
    
    # Teste 3: Objeto com to_dict (simulado)
    class MockCfg:
        def to_dict(self):
            return {"servidor_endereco": "test.com", "porta": 9000}
    
    cfg3 = MockCfg()
    parsed3 = service._parse_config(cfg3)
    assert parsed3 == {"servidor_endereco": "test.com", "porta": 9000}
    print("Teste 3 (to_dict): OK")

    # Teste 4: Valores inválidos
    parsed4 = service._parse_config(None)
    assert parsed4 == {}
    print("Teste 4 (None): OK")

if __name__ == "__main__":
    try:
        from PyQt6.QtWidgets import QApplication
        app = QApplication(sys.argv)
        test_parse_config()
        print("\nTodos os testes de parse passaram!")
    except Exception as e:
        print(f"\nErro nos testes: {e}")
        sys.exit(1)
