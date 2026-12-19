"""
═══════════════════════════════════════════════════════════════════════════════
                    WHATSAPP READER - Leitor de Mensagens
═══════════════════════════════════════════════════════════════════════════════

Módulo que processa mensagens de ouvintes e gera scripts de locução.
"""

import random
from datetime import datetime
from typing import Dict, List, Optional

from PyQt6.QtCore import QObject, pyqtProperty, pyqtSignal, pyqtSlot

from ..filters.profanity_filter import ProfanityFilter
from ..filters.spam_filter import SpamFilter


class WhatsAppReader(QObject):
    """
    Gerencia a fila de mensagens do WhatsApp e gera locuções.
    """

    messageReceived = pyqtSignal(dict)  # Nova mensagem (UI)
    scriptReady = pyqtSignal(str)      # Roteiro pronto
    queueChanged = pyqtSignal()        # Fila alterada

    def __init__(self, settings_svc=None, parent: Optional[QObject] = None):
        super().__init__(parent)
        self.settings = settings_svc
        self._enabled = True
        self._auto_read = False
        self._queue: List[Dict] = []
        self._read_messages: List[Dict] = []

        self._profanity_filter = ProfanityFilter()
        self._spam_filter = SpamFilter()

        station_name = self.settings.get("stationName", "MediaPlayout") if self.settings else "MediaPlayout"

        self.TEMPLATES = [
            f"Mensagem carinhosa de ouvinte na {station_name}. {{name}} diz: {{message}}",
            "O {name} mandou avisar: {message}",
            f"Participação do nosso ouvinte {{name}} aqui na {station_name}: {{message}}",
            "Olha só o que o {name} escreveu pra gente: {message}",
            "Tem recado do {name} na área: {message}",
        ]

        print("[WhatsAppReader] Inicializado")

    @pyqtProperty(bool)
    def enabled(self) -> bool: return self._enabled

    @enabled.setter
    def enabled(self, v: bool): self._enabled = v

    @pyqtProperty(int, notify=queueChanged)
    def queueCount(self) -> int: return len(self._queue)

    @pyqtSlot(str, str)
    def receiveMessage(self, name: str, message: str) -> bool:
        """
        Recebe uma mensagem (simulação ou via API).
        Retorna True se passar nos filtros.
        """
        if not self._enabled:
            return False

        # 1. Filtro de Palavrões
        if not self._profanity_filter.is_safe(message):
            print(f"[WhatsAppReader] MENSAGEM BLOQUEADA: Palavrão detectado de {name}")
            return False

        # 2. Filtro de Spam/Pegadinha
        is_safe, issues = self._spam_filter.check(message)
        if not is_safe:
            print(f"[WhatsAppReader] MENSAGEM SUSPEITA ({', '.join(issues)}) de {name}")
            # Se for só "curta", podemos deixar passar se o nome for ok,
            # mas vamos ser rigorosos por enquanto.
            return False

        # 3. Adiciona na fila
        msg_data = {
            "id": len(self._queue) + len(self._read_messages) + 1,
            "name": name,
            "message": message,
            "timestamp": datetime.now().strftime("%H:%M"),
            "safe": True
        }

        self._queue.append(msg_data)
        self.messageReceived.emit(msg_data)
        self.queueChanged.emit()
        return True

    @pyqtSlot(result=str)
    def getNextScript(self) -> str:
        """
        Pega a próxima mensagem da fila e gera o script de locução.
        """
        if not self._queue:
            return ""

        msg = self._queue.pop(0)
        self._read_messages.append(msg)
        self.queueChanged.emit()

        template = random.choice(self.TEMPLATES)
        script = template.format(name=msg['name'], message=msg['message'])

        self.scriptReady.emit(script)
        return script

    @pyqtSlot()
    def clearQueue(self):
        """Limpa a fila de mensagens"""
        self._queue.clear()
        self.queueChanged.emit()

    @pyqtSlot(result=list)
    def getQueue(self) -> List[Dict]:
        """Retorna a fila atual (para UI)"""
        return self._queue

    @pyqtSlot(result=str)
    def generateTestMessage(self) -> str:
        """Gera uma mensagem de teste para demonstração"""
        names = ["Will", "Maria", "João", "Ana", "Carlos", "Lucia"]
        messages = [
            "Toca aquela do Roberto Carlos!",
            "Manda um abraço pra toda a galera de São Paulo.",
            "A rádio está nota 10 hoje!",
            "Quero oferecer a próxima música para minha esposa.",
            "Um salve para o pessoal do trabalho ouvindo a rádio."
        ]
        name = random.choice(names)
        msg = random.choice(messages)
        self.receiveMessage(name, msg)
        return f"{name}: {msg}"
