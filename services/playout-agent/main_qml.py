"""
═══════════════════════════════════════════════════════════════════════════════
                          MEDIAPLAYOUT v2.0 - QML VERSION
═══════════════════════════════════════════════════════════════════════════════
"""

import os
import sys
import threading
import faulthandler

# Estabilidade total
faulthandler.enable()

# Sem um excepthook próprio, o PyQt6 ABORTA o processo em qualquer exceção dentro de um slot
# (ex.: clique num botão). Numa rádio no ar isso derruba a transmissão: registramos e seguimos.
import traceback as _tb
def _keep_on_air(exc_type, exc, tb):
    msg = "".join(_tb.format_exception(exc_type, exc, tb))
    sys.stderr.write("[ERRO NÃO TRATADO — app mantido no ar]\n" + msg)
    try:
        os.makedirs(os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs"), exist_ok=True)
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs", "erros_nao_tratados.log"), "a", encoding="utf-8") as f:
            import datetime as _dt
            f.write(f"\n=== {_dt.datetime.now():%Y-%m-%d %H:%M:%S} ===\n{msg}")
    except Exception:
        pass
sys.excepthook = _keep_on_air

# Adiciona o diretório src ao path
ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT_DIR)

from PyQt6.QtCore import QUrl, Qt, qInstallMessageHandler, QtMsgType, QObject, pyqtSignal, pyqtProperty, pyqtSlot
from PyQt6.QtQml import QQmlApplicationEngine
from PyQt6.QtWidgets import QApplication

# Mixins do BackendProxy (v2.0 Modular)
from src.qml.proxy.base_proxy import BaseProxyMixin
from src.qml.proxy.media_proxy import MediaProxyMixin
from src.qml.proxy.audio_proxy import AudioProxyMixin
from src.qml.proxy.ai_proxy import AiProxyMixin
from src.qml.proxy.ui_proxy import UiProxyMixin
from src.utils.audio_utils import safe_log

class BackendProxy(QObject, BaseProxyMixin, MediaProxyMixin, AudioProxyMixin, AiProxyMixin, UiProxyMixin):
    """
    Proxy dinâmico modularizado (RaaS System v2.0).
    Herda sinais, propriedades e slots de mixins especializados para facilitar a manutenção.
    """
    def __init__(self, initial_remote_url=None):
        super().__init__()
        self._mode = "local"
        self._local_backend = None
        self._remote_client = None
        self._active_inst = None
        self._remote_url = initial_remote_url
        
        if self._remote_url:
            self.switchToRemote(self._remote_url)
        else:
            self.switchToLocal()

    @pyqtProperty(int, notify=BaseProxyMixin.initProgressChanged)
    def initProgress(self): return getattr(self._active_inst, "initProgress", 100)

def _start_web_server(backend, port):
    """Inicia o servidor web Socket.IO em background (thread separada)."""
    try:
        from src.network.SocketServer import SocketServer
        server = SocketServer(backend, port=port)
        server.start()
        safe_log("=" * 50)
        if server.host in ("127.0.0.1", "localhost", "::1"):
            safe_log("  📡 Painel Web ativo (somente nesta máquina):")
            safe_log(f"  → http://127.0.0.1:{port}")
            safe_log("  Para acessar pelo celular: defina REMOTE_CONTROL_TOKEN e SOCKET_HOST=0.0.0.0")
        else:
            safe_log("  📡 Painel Web ativo! Acesse pelo celular (token obrigatório):")
            safe_log(f"  → http://{_get_local_ip()}:{port}/?token=<REMOTE_CONTROL_TOKEN>")
        safe_log("=" * 50)
        return server
    except Exception as e:
        safe_log(f"[Main] Aviso: Servidor web não iniciado: {e}")
        return None

def _get_local_ip():
    """Retorna o IP local da máquina na rede."""
    import socket
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

def main():
    global app, engine, backend_inst
    
    # Truque do Windows para exibir o ícone correto na barra de tarefas (evita agrupar sob o ícone do Python)
    import sys
    if sys.platform == "win32":
        import ctypes
        try:
            myappid = "willo.mediaplayout.radio.v2"
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)
        except Exception as e:
            print(f"[Main] Erro ao registrar AppUserModelID no Windows: {e}")

    import argparse
    parser = argparse.ArgumentParser(description="MediaPlayout Client")
    parser.add_argument("--remote", type=str, help="IP/URL do servidor remoto", default=None)
    parser.add_argument("--port", type=int, help="Porta do servidor web local (padrão: 5000)", default=5000)
    parser.add_argument("--no-server", action="store_true", help="Desativa o servidor web remoto")
    args, unknown = parser.parse_known_args()

    # P1-8: persistent rotating log next to the app data
    try:
        from src.utils.audio_utils import enable_file_log
        enable_file_log(os.path.join(ROOT_DIR, "data", "logs", "playout.log"))
    except Exception as e:
        print(f"[Main] Log em arquivo indisponível: {e}")

    app = QApplication([sys.argv[0]] + unknown)
    from PyQt6.QtWidgets import QStyleFactory
    app.setStyle(QStyleFactory.create("Fusion"))
    app.setApplicationName("MediaPlayout")

    # Define o ícone da aplicação
    icon_path = os.path.join(ROOT_DIR, "app_icon.png")
    if os.path.exists(icon_path):
        from PyQt6.QtGui import QIcon
        app.setWindowIcon(QIcon(icon_path))

    remote_url = args.remote or os.getenv("REMOTE_URL")
    
    # Usa o Proxy em vez de uma instância fixa
    backend_inst = BackendProxy(remote_url)

    engine = QQmlApplicationEngine()
    engine.rootContext().setContextProperty("Backend", backend_inst)

    # Caminhos de importação (src/qml fora: com ele o menu Arquivo/Configurações some)
    from src.utils.qml_paths import configure_qml_engine
    main_qml = configure_qml_engine(engine, ROOT_DIR)
    safe_log(f"[Main] Stage: Loading QML...")
    
    engine.load(QUrl.fromLocalFile(main_qml))

    if not engine.rootObjects():
        safe_log("[Main ERR] Falha ao carregar objetos QML.")
        sys.exit(1)

    # CONEXÃO DEPOIS DO LOAD (Evita conflito de thread durante introspecção inicial)
    if remote_url:
        safe_log(f"[Main] Stage: Interface pronta. Conectando ao servidor...")
        backend_inst.connect_to_server(remote_url)

    # Inicia servidor web em paralelo (apenas no modo local, sem --no-server)
    web_server = None
    if not remote_url and not args.no_server:
        real_backend = getattr(backend_inst, "_local_backend", None)
        if real_backend:
            web_server = _start_web_server(real_backend, args.port)

    def on_quit():
        backend_inst.close()
        if web_server:
            try:
                web_server.stop()
            except Exception:
                pass

    app.aboutToQuit.connect(on_quit)
    sys.exit(app.exec())

if __name__ == "__main__":
    main()

