"""
═══════════════════════════════════════════════════════════════════════════════
                      MEDIAPLAYOUT v2.0 - HEADLESS (RaaS)
═══════════════════════════════════════════════════════════════════════════════

Versão para servidor (CLI) que roda o backend e o servidor de controle remoto.
"""

import io
import os
import sys
import threading
import signal

# Adiciona o diretório src ao path
ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT_DIR)

# Força UTF-8
if sys.stdout.encoding != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

from PyQt6.QtCore import QCoreApplication, QTimer
from src.backend import Backend
from src.network.SocketServer import SocketServer
from src.utils.health_check import print_health_report
from src.utils.audio_utils import safe_log

def main():
    import argparse
    parser = argparse.ArgumentParser(description="MediaPlayout Headless Server")
    parser.add_argument("--port", type=int, help="Porta para o servidor Socket.io", default=int(os.getenv("PORT", 5000)))
    args = parser.parse_args()

    safe_log("=" * 50)
    safe_log("  MediaPlayout v2.0 - Headless Server Mode")
    safe_log("  Architecture: RaaS (Radio as a Service)")
    safe_log("=" * 50)

    # 1. Diagnóstico de Saúde
    if not print_health_report():
        safe_log("[CRITICAL] Health check failed. Exiting.")
        sys.exit(1)

    # 2. Inicializa QCoreApplication (Sem GUI)
    app = QCoreApplication(sys.argv)
    app.setApplicationName("MediaPlayout-Headless")

    # 3. Inicializa Backend Modular
    backend = Backend()
    backend.initialize() # Garante indexação e inicialização de serviços
    
    # 4. Inicializa Servidor de Controle Remoto (Socket.io)
    socket_server = SocketServer(backend, port=args.port)
    socket_server.start()

    # 5. Automação de Inicialização (Alinhamento com App Físico)
    backend.handleStartup() # Carrega playlist e inicia play se configurado

    # 6. Inicia Serviço de Agendamento (Monitor de Eventos)
    backend.scheduler.start()
    safe_log("[Main] 📅 Scheduler de eventos iniciado.")
    
    # Auto-Stream: Inicia transmissão automaticamente usando o perfil da estação
    profile = backend.station_service.getProfile()
    if profile.get("streaming", {}).get("servidor_endereco"):
        safe_log("[Main] 📡 Iniciando Streaming Automático...")
        backend.connectStreamWithGlobalHardware(profile.get("streaming"))

    # Handle termination signals
    def signal_handler(sig, frame):
        safe_log(f"\n[Terminating] Received signal {sig}. Closing services...")
        backend.close()
        socket_server.stop()
        app.quit()
        sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    safe_log(f"[Main] Headless System Ready. Controller listening on port {socket_server.port}")

    # 5. Executa Loop de Eventos do Qt
    try:
        sys.exit(app.exec())
    except Exception as e:
        safe_log(f"[Main] Critical crash: {e}")
        backend.close()
        sys.exit(1)

if __name__ == "__main__":
    main()
