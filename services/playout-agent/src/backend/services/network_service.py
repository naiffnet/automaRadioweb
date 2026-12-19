import socket
import threading
import time

import requests
from PyQt6.QtCore import QObject, pyqtProperty, pyqtSignal, pyqtSlot


class NetworkService(QObject):
    """
    Serviço para monitorar a qualidade e o status da conexão com a internet.
    Essencial para garantir a estabilidade do streaming.
    """
    
    statusChanged = pyqtSignal(bool)
    pingUpdated = pyqtSignal(int)
    qualityChanged = pyqtSignal(str) # 'excellent', 'good', 'fair', 'poor', 'offline'

    def __init__(self, parent=None):
        super().__init__(parent)
        self._is_online = False
        self._current_ping = 0
        self._connection_quality = "offline"
        self._monitoring = False
        self._monitor_thread = None
        
        # Servidores de referência para teste
        self._ref_hosts = ["8.8.8.8", "1.1.1.1"] # Google, Cloudflare
        self._ping_url = "http://www.google.com"
        
        self.start_monitoring()

    @pyqtProperty(bool, notify=statusChanged)
    def isOnline(self):
        return self._is_online

    @pyqtProperty(int, notify=pingUpdated)
    def currentPing(self):
        return self._current_ping

    @pyqtProperty(str, notify=qualityChanged)
    def connectionQuality(self):
        return self._connection_quality

    def start_monitoring(self):
        """Inicia o loop de monitoramento em background"""
        if self._monitoring:
            return
        
        self._monitoring = True
        self._monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self._monitor_thread.start()

    def stop_monitoring(self):
        """Para o monitoramento"""
        self._monitoring = False

    def _monitor_loop(self):
        """Loop contínuo de verificação"""
        try:
            while self._monitoring:
                self.check_now()
                # Intervalo maior quando online, menor quando offline para detectar volta rápido
                time.sleep(10 if self._is_online else 3)
        except RuntimeError:
            # Silencia o erro se o objeto for destruído durante o encerramento do app
            pass

    @pyqtSlot()
    def check_now(self):
        """Executa uma verificação imediata"""
        try:
            online = self._check_connectivity()
            
            if online != self._is_online:
                self._is_online = online
                self.statusChanged.emit(self._is_online)
                
            if self._is_online:
                self._current_ping = self._measure_latency()
                self.pingUpdated.emit(self._current_ping)
                self._update_quality()
            else:
                self._current_ping = 0
                self._connection_quality = "offline"
                self.qualityChanged.emit(self._connection_quality)
        except RuntimeError:
            self._monitoring = False

    def _check_connectivity(self):
        """Verifica se há acesso básico à internet via socket"""
        for host in self._ref_hosts:
            try:
                # Tenta conectar na porta 53 (DNS) que geralmente está aberta
                socket.setdefaulttimeout(2)
                socket.socket(socket.AF_INET, socket.SOCK_STREAM).connect((host, 53))
                return True
            except Exception:
                continue
        return False

    def _measure_latency(self):
        """Mede a latência (ping) aproximada via requisição HTTP leve"""
        try:
            start_time = time.time()
            requests.get(self._ping_url, timeout=3)
            end_time = time.time()
            return int((end_time - start_time) * 1000)
        except Exception:
            return 999

    def _update_quality(self):
        """Define a qualidade baseada no ping"""
        p = self._current_ping
        old_q = self._connection_quality
        
        if p < 100:
            self._connection_quality = "excellent"
        elif p < 250:
            self._connection_quality = "good"
        elif p < 500:
            self._connection_quality = "fair"
        else:
            self._connection_quality = "poor"
            
        if old_q != self._connection_quality:
            self.qualityChanged.emit(self._connection_quality)

    @pyqtSlot(str, result=int)
    def test_custom_host(self, host_url):
        """Testa o ping para um host específico (ex: servidor de stream)"""
        try:
            # Limpa a URL para pegar apenas o domínio
            clean_host = host_url.replace("http://", "").replace("https://", "").split(":")[0].split("/")[0]
            if not clean_host:
                return -1
                
            start_time = time.time()
            socket.create_connection((clean_host, 80), timeout=3)
            end_time = time.time()
            return int((end_time - start_time) * 1000)
        except Exception as e:
            print(f"[NetworkService] Erro ao testar host {host_url}: {e}")
            return -1
