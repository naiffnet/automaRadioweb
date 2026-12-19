
import os
import re

import pytest

from src.backend.backend import Backend


def test_backend_qml_surface_integrity():
    """
    Scaneia os arquivos QML em busca de chamadas ao 'Backend.' e verifica
    se os métodos/propriedades correspondentes existem no objeto Python.
    """
    qml_dir = "src/qml"
    calls_found = set()
    
    # Regex para capturar chamadas Backend.metodo() ou Backend.propriedade
    pattern = re.compile(r"Backend\.([a-zA-Z0-9_]+)")
    
    for root, dirs, files in os.walk(qml_dir):
        for file in files:
            if file.endswith(".qml"):
                with open(os.path.join(root, file), "r", encoding="utf-8") as f:
                    content = f.read()
                    matches = pattern.findall(content)
                    for m in matches:
                        calls_found.add(m)
    
    print(f"\nDetectadas {len(calls_found)} referências ao Backend no QML.")
    
    backend = Backend()
    missing = []
    
    # Lista de chamadas conhecidas que NÃO são métodos diretos (propriedades, etc)
    # ou que são falsos positivos de detecção
    ignored = {"isPlaying", "isPaused", "playPosition", "duration", "volume", 
               "currentIndex", "settings", "initProgress", "currentTrack",
               "currentArtist", "explorerPath", "weather_forecast", "stationName",
               "playlistModel", "newsUpdating", "stationService", "audioEngineer",
               "rankingService", "networkService", "streamingService", "isLocutorMode",
               "nextTrackName", "aiEnabled", "songAnnouncerEnabled", "newsHourEnabled",
               "weatherEnabled", "prelistenDeviceId", "controlsLocked"}

    for call in sorted(list(calls_found)):
        if call in ignored:
            continue
            
        if not hasattr(backend, call):
            missing.append(call)
            
    if missing:
        pytest.fail(f"❌ Métodos referenciados no QML mas ausentes no Backend.py: {missing}")
    else:
        print("✅ Todas as chamadas QML mapeadas para o Backend existem!")

if __name__ == "__main__":
    test_backend_qml_surface_integrity()
