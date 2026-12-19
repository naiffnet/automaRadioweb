
import os
from datetime import datetime
from unittest.mock import MagicMock, patch

import pytest

from src.backend.services.ranking_service import RankingService


@pytest.fixture
def ranking_service(tmp_path):
    with patch("src.backend.services.ranking_service.RANKING_DIR", str(tmp_path)):
        with patch("src.backend.services.ranking_service.LOGS_DIR", str(tmp_path)):
            service = RankingService()
            return service

def test_register_play_midnight_rollover_success(ranking_service):
    """
    Verifica se o RankingService lida corretamente com a virada do dia (midnight rollover)
    sem causar KeyError, resetando o ranking corretamente antes de adicionar o novo item.
    """
    
    initial_date = datetime(2023, 10, 25, 23, 59, 59)
    next_day_date = datetime(2023, 10, 26, 0, 0, 1)

    with patch("src.backend.services.ranking_service.datetime") as mock_dt:
        mock_dt.strftime = datetime.strftime
        
        # Simulamos a passagem do tempo
        def custom_now():
            custom_now.counter += 1
            if custom_now.counter <= 2:
                # 1. __init__ setup
                # 2. _load_today_cache
                return initial_date
            else:
                # 3. register_play (check rollover)
                # 4. _save_cache
                return next_day_date
        
        custom_now.counter = 0
        mock_dt.now.side_effect = custom_now
        
        # Precisamos reiniciar o serviço para pegar o mock desde o início
        ranking_service = RankingService()
        
        # Bypass na duração
        with patch.object(ranking_service, '_get_audio_duration_seconds', return_value=200.0):
            try:
                ranking_service.register_play("Test Title", "Test Artist", "test.mp3")
            except KeyError as e:
                pytest.fail(f"O teste falhou com KeyError: {e}")
            
            # Verificações
            # O item deve ter sido adicionado ao NOVO dia
            assert ranking_service._current_date == "2023-10-26"
            key = "test artist|test title"
            assert key in ranking_service._ranking
            assert ranking_service._ranking[key]['count'] == 1
