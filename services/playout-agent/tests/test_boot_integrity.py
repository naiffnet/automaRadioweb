import sys

import pytest
from PyQt6.QtWidgets import QApplication


@pytest.fixture(scope="session")
def app():
    """Garante uma única instância de QApplication para os testes."""
    _app = QApplication.instance()
    if not _app:
        _app = QApplication(sys.argv)
    return _app

def test_boot_sequence_integrity(app, qtbot):
    """
    Simula uma sequência de boot completa para detectar NameErrors e AttributeErrors.
    """
    from src.backend import Backend
    from src.player.engine import AudioEngine
    
    # 1. Instanciação isolada
    backend = Backend()
    assert backend._context is not None, "AppContext deve ser criado no __init__"
    
    # 2. Verificação de serviços registrados (AppContext)
    # Recentemente falhou porque settings.get não estava registrado
    settings_service = backend._context.get_service("settings.get")
    assert settings_service is not None, "Serviço 'settings.get' deve estar registrado no boot"
    
    # 3. Verificação de módulos (AppContext)
    # Recentemente falhou porque a propriedade cache_service sumiu do NewsModule
    news_module = backend._context.get_module("news")
    assert news_module is not None, "Módulo 'news' deve estar registrado"
    assert hasattr(news_module, "cache_service"), "NewsModule deve expor 'cache_service'"
    
    # 4. Verificação de integridade do AudioEngine (Mixins)
    # Recentemente falhou por NameError 'vlc' e AttributeError 'track_ended'
    # Nota: PlayerController usa _audio_engine internamente
    engine = backend.player._audio_engine
    assert hasattr(engine, "trackEnded"), "AudioEngine deve ter o sinal 'trackEnded' (v29.7 fix)"
    assert hasattr(engine, "instance"), "EngineVLCBaseMixin deve ter atributo 'instance' (VLC carregado)"
    
    # 5. Inicialização de serviços (Async-safe)
    # backend.initialize() dispara timers. O test_smoke já cobre isso, 
    # mas aqui focamos na existência dos caminhos de execução.
    assert hasattr(backend, "handleStartup"), "Backend deve ter handleStartup para o QML"
    
    print("\n✅ Integridade de Boot validada com sucesso.")

def test_safe_log_presence():
    """Garante que o safe_log está disponível nos arquivos críticos."""
    from src.utils.audio_utils import safe_log
    assert callable(safe_log), "safe_log deve ser uma função chamável"
