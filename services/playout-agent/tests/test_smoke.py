import pytest
from PyQt6.QtCore import QObject


def test_backend_initialization(backend, qtbot):
    """Verifica se o Backend inicializa corretamente, incluindo timers adiados."""
    assert backend is not None
    
    # Dispara a inicialização adiada e aguarda o primeiro sinal de progresso (20%)
    with qtbot.waitSignal(backend.initProgressChanged, timeout=5000):
        backend.initialize()
    
    # Verifica atributos críticos para UI e Mixins
    assert hasattr(backend, 'handleStartup'), "Backend deve ter handleStartup para o QML"
    assert hasattr(backend, 'news_cache'), "Backend deve expor news_cache para os Mixins"
    assert backend.news_cache is not None, "news_cache não deve ser None após inicialização"
    # Verifica se getEvents retorna lista (mesmo que vazia)
    events = backend.getEvents()
    assert isinstance(events, list), "getEvents deve retornar uma lista"

    # Verificações v16.0 (Slots QML faltantes)
    assert hasattr(backend, 'getCartridges'), "Falta getCartridges"
    assert isinstance(backend.getCartridges(), list), "getCartridges deve retornar lista"
    
    assert hasattr(backend, 'getAiVoices'), "Falta getAiVoices"
    assert isinstance(backend.getAiVoices(), list), "getAiVoices deve retornar lista"
    
    assert hasattr(backend, 'getAudioDevices'), "Falta getAudioDevices"
    assert isinstance(backend.getAudioDevices(), list), "getAudioDevices deve retornar lista"
    
    assert hasattr(backend, 'getLiveLevels'), "Falta getLiveLevels"
    levels = backend.getLiveLevels()
    assert isinstance(levels, list) and len(levels) == 2, "getLiveLevels deve retornar [L, R]"

    assert hasattr(backend, 'isLocutorMode'), "Falta propriedade isLocutorMode"
    
    # Verificações v17.0 (Pré-escuta)
    assert hasattr(backend, 'playPrelisten'), "Falta playPrelisten"
    assert hasattr(backend, 'stopPrelisten'), "Falta stopPrelisten"
    assert hasattr(backend, 'pausePrelisten'), "Falta pausePrelisten"
    assert hasattr(backend, 'resumePrelisten'), "Falta resumePrelisten"
    assert hasattr(backend, 'seekPrelisten'), "Falta seekPrelisten"
    assert hasattr(backend, 'getPrelistenPosition'), "Falta getPrelistenPosition"
    assert hasattr(backend, 'getPrelistenDuration'), "Falta getPrelistenDuration"
    assert hasattr(backend, 'getPrelistenFile'), "Falta getPrelistenFile"
    
    # Valida retornos básicos
    assert isinstance(backend.getPrelistenPosition(), int)
    assert isinstance(backend.getPrelistenDuration(), int)
    assert isinstance(backend.getPrelistenFile(), str)

    # Verificações v20.0 (Agendamento)
    assert hasattr(backend, 'getEvents'), "Falta getEvents (Regras)"
    assert hasattr(backend, 'getDailyQueue'), "Falta getDailyQueue (Fila Diária)"
    assert isinstance(backend.getDailyQueue(), list), "getDailyQueue deve retornar uma lista"
    assert isinstance(backend.getEvents(), list), "getEvents deve retornar uma lista"

    assert isinstance(backend.getEvents(), list), "getEvents deve retornar uma lista"
    assert hasattr(backend, '_sync_playlist_model'), "Falta _sync_playlist_model"
    assert hasattr(backend, 'addAiTask'), "Falta addAiTask"

    assert hasattr(backend, 'getPlaylistOutputDevice'), "Falta getPlaylistOutputDevice"
    assert hasattr(backend, 'getStreamingCaptureDevice'), "Falta getStreamingCaptureDevice"
    assert hasattr(backend, 'getMicrophoneDevice'), "Falta getMicrophoneDevice"
    
    print("✓ Backend inicializado e slots v22.0 validados.")

def test_audio_engine_initialization():
    """Verifica se o AudioEngine inicializa corretamente."""
    from src.player.engine import AudioEngine
    engine = AudioEngine()
    assert engine is not None
    print("✓ AudioEngine inicializado com sucesso.")

def test_voice_engine_initialization():
    """Verifica se o VoiceEngine inicializa corretamente."""
    from src.modules.ai_voice.services.voice_service import VoiceEngine
    engine = VoiceEngine()
    assert engine is not None
    print("✓ VoiceEngine inicializado com sucesso.")

def test_weather_forecast_initialization():
    """Verifica se o WeatherForecast inicializa corretamente."""
    from src.modules.ai_voice.modules.weather_forecast import WeatherForecast
    weather = WeatherForecast()
    assert weather is not None
    print("✓ WeatherForecast inicializado com sucesso.")

def test_backend_shutdown_safety(backend, qtbot):
    """Stress Test: Verifica resiliência contra fechamentos rápidos durante indexação."""
    assert backend is not None
    
    # 5 iterações de stress para capturar race conditions
    for i in range(5):
        # Inicia inicialização
        with qtbot.waitSignal(backend.initProgressChanged, timeout=5000):
            backend.initialize()
        
        # Dispara indexação pesada (ponto atual)
        backend.indexer.start_indexing(".")
        
        # Aguarda um milésimo para a thread realmente entrar no loop
        qtbot.wait(50) 
        
        # Fecha abruptamente
        try:
            backend.close()
        except RuntimeError as e:
            pytest.fail(f"FALHA NA ITERAÇÃO {i}: Objeto deletado prematuramente: {e}")
    
    print("✓ Stress Test: Backend resiliente a 5 ciclos de fechamento rápido.")

def test_audio_device_selection():
    """Verifica se a seleção de dispositivos de áudio (entrada/saída) funciona."""
    from src.backend.services.streaming_service import StreamingService
    from src.backend.station.profile import StreamingInfo
    from src.player.engine import AudioEngine

    # 1. AudioEngine deve expor outputDevices
    engine = AudioEngine()
    assert hasattr(engine, 'outputDevices'), "Falta propriedade outputDevices"
    assert hasattr(engine, 'refresh_output_devices'), "Falta método refresh_output_devices"
    assert hasattr(engine, 'set_output_device'), "Falta método set_output_device"
    assert isinstance(engine._output_devices, list), "outputDevices deve ser lista"

    # 2. StreamingService deve expor availableDevices (entrada)
    svc = StreamingService()
    assert hasattr(svc, 'availableDevices'), "Falta propriedade availableDevices"
    assert hasattr(svc, 'refresh_devices'), "Falta método refresh_devices"

    # 3. Modelo deve ter ambos os campos
    info = StreamingInfo()
    assert hasattr(info, 'dispositivo_audio'), "Falta campo dispositivo_audio"
    assert hasattr(info, 'dispositivo_reproducao'), "Falta campo dispositivo_reproducao"
    assert info.dispositivo_audio == ""
    assert info.dispositivo_reproducao == ""

    print("✓ Seleção dual de dispositivos de áudio validada.")
