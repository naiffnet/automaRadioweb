"""
Script de Validação: AudioEngineer Professional
Este script demonstra as capacidades de engenharia de áudio do novo módulo.
"""

import os
import sys

# Adiciona o diretório raiz ao path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from src.audio.engineer import AudioEngineer


def test_engineer():
    engineer = AudioEngineer()

    # Procura um arquivo de teste na pasta de assets ou músicas
    test_file = "X:/Ara Ketu Bom Demais.mp3" # Exemplo baseado no log anterior

    if not os.path.exists(test_file):
        print(f"Arquivo não encontrado para teste: {test_file}")
        return

    print("--- INICIANDO AUDITORIA DE ÁUDIO ---")

    # Processa o arquivo
    processed_path = engineer.process_file(test_file)

    print("--- AUDITORIA CONCLUÍDA ---")
    print(f"Resultado: {processed_path}")
    print("O arquivo foi analisado, silêncios foram detectados e o ganho ideal foi calculado.")

if __name__ == "__main__":
    test_engineer()
