"""
Testes de hardware do MediaPlayout.

ATENÇÃO: Estes testes requerem:
    - VLC Media Player 64-bit instalado
    - Dispositivos de áudio disponíveis
    - Ambiente com suporte a PyQt6

Para executar:
    pytest tests/hardware/ -m hardware

Estes testes são IGNORADOS pelo CI e na execução padrão do pytest.
"""

import pytest


def pytest_collection_modifyitems(items):
    """Marca automaticamente todos os testes deste diretório com @hardware."""
    for item in items:
        if "hardware" in str(item.fspath):
            item.add_marker(pytest.mark.hardware)
