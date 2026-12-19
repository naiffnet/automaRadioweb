import csv
import os
import sys
from datetime import datetime

# Adiciona a raiz do projeto ao sys.path
sys.path.append(os.getcwd())

from src.backend.services.history_service import HistoryService


def test_history_persistence():
    print("Iniciando teste de persistência de histórico...")
    
    # Limpa logs existentes para o teste
    if os.path.exists("logs/playback_history.csv"):
        os.remove("logs/playback_history.csv")
        
    service = HistoryService()
    
    # 1. Testa adição de entrada
    service.add_entry(
        title="Musica Teste",
        artist="Artista IA",
        path="C:/Musicas/teste.mp3",
        isrc="BR-XYZ-26-00001",
        album="Album de Teste"
    )
    
    if os.path.exists("logs/playback_history.csv"):
        print("✅ Arquivo CSV criado com sucesso.")
    else:
        print("❌ FALHA: Arquivo CSV não foi criado.")
        return False
        
    # 2. Verifica conteúdo do CSV
    with open("logs/playback_history.csv", mode='r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        row = next(reader)
        if row['isrc'] == "BR-XYZ-26-00001":
            print("✅ ISRC gravado corretamente no CSV.")
        else:
            print(f"❌ FALHA: ISRC incorreto no CSV ({row['isrc']})")
            return False
            
    # 3. Testa Exportação
    export_path = "logs/test_export_ecad.csv"
    if os.path.exists(export_path):
        os.remove(export_path)
        
    success = service.export_ecad_report(export_path)
    if success and os.path.exists(export_path):
        print("✅ Exportação de relatório concluída com sucesso.")
    else:
        print("❌ FALHA: Erro ao exportar relatório.")
        return False
        
    print("✨ Sistema de Histórico e Relatórios VALIDADO!")
    return True

if __name__ == "__main__":
    if test_history_persistence():
        sys.exit(0)
    else:
        sys.exit(1)
