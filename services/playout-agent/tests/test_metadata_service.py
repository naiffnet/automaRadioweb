import json
import os

import pytest

from src.backend.services.metadata_service import MetadataService


def test_metadata_service_basic(tmp_path):
    # Usa um arquivo temporário para o teste
    test_file = os.path.join(tmp_path, "test_metadata.json")
    service = MetadataService(data_path=test_file)
    
    path = "C:/musicas/teste.mp3"
    
    # Testa atribuição e busca
    assert service.get_rating(path) == 0
    service.set_rating(path, 5)
    assert service.get_rating(path) == 5
    
    # Testa normalização de barras
    path_win = "C:\\musicas\\teste.mp3"
    assert service.get_rating(path_win) == 5
    
    # Testa limites
    assert service.set_rating(path, 10) is False
    assert service.get_rating(path) == 5

def test_metadata_service_persistence(tmp_path):
    test_file = os.path.join(tmp_path, "test_metadata.json")
    service = MetadataService(data_path=test_file)
    
    path1 = "music1.mp3"
    path2 = "music2.mp3"
    
    service.set_rating(path1, 4)
    service.set_rating(path2, 3)
    
    # Recarrega o serviço com o mesmo arquivo
    service2 = MetadataService(data_path=test_file)
    assert service2.get_rating(path1) == 4
    assert service2.get_rating(path2) == 3

def test_metadata_service_empty(tmp_path):
    test_file = os.path.join(tmp_path, "not_exists.json")
    service = MetadataService(data_path=test_file)
    assert service.get_rating("any.mp3") == 0
