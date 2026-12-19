"""
═══════════════════════════════════════════════════════════════════════════════
                    SONG ANNOUNCER - Anunciador de Músicas
═══════════════════════════════════════════════════════════════════════════════

Módulo que gera locuções para anunciar músicas antes de tocar.
"""

import random
from dataclasses import dataclass
from typing import List, Optional

from PyQt6.QtCore import QObject, pyqtProperty, pyqtSignal, pyqtSlot


@dataclass
class AnnouncementConfig:
    """Configuração do anunciador"""
    enabled: bool = True
    voice_id: str = "locutor1"
    frequency: int = 1  # A cada X músicas
    style: str = "natural"  # natural, formal, energetic


class SongAnnouncer(QObject):
    """
    Gera locuções para anunciar músicas.
    
    Templates dinâmicos com variações para evitar repetição.
    """

    # Signals
    announcementReady = pyqtSignal(str)  # Texto gerado
    configChanged = pyqtSignal()

    # Templates por estilo
    TEMPLATES = {
        "natural": [
            "Você vai ouvir agora {artist} com a música {title}",
            "E agora, {artist} cantando {title}",
            "A próxima é {title}, na voz de {artist}",
            "Vem aí {artist} com {title}",
            "Preparados? {artist} com a música {title}",
            "Direto pra você, {artist} e a música {title}",
            "Agora é hora de {artist} com {title}",
            "Mais uma pra você! {artist} cantando {title}",
        ],
        "formal": [
            "A seguir, {artist} interpretando {title}",
            "Ouça agora {title}, na voz de {artist}",
            "Apresentamos {artist} com a canção {title}",
            "Em seguida, a música {title} com {artist}",
            "Você ouve agora {artist} e sua música {title}",
        ],
        "energetic": [
            "Aí vem bomba! {artist} com {title}!",
            "Segura que lá vem! {artist} mandando {title}!",
            "É hora de agitar! {artist} com {title}!",
            "Prepara o coração! {title} com {artist}!",
            "Aumenta o som! {artist} chegando com {title}!",
            "Bora dançar! {artist} e {title}!",
        ],
        "romantic": [
            "Pra quem está apaixonado, {artist} com {title}",
            "Dedique essa pra alguém especial: {artist} cantando {title}",
            "Hora de romance com {artist} e a música {title}",
            "Pro seu amor, {title} na voz de {artist}",
        ],
        "flashback": [
            "Hora da saudade! {artist} com o clássico {title}",
            "Voltando no tempo com {artist} e {title}",
            "Lembra dessa? {artist} cantando {title}",
            "Direto do túnel do tempo, {artist} com {title}",
        ],
    }

    # Introduções opcionais
    @property
    def INTROS(self):
        station_name = self.settings.get("stationName", "MediaPlayout") if self.settings else "MediaPlayout"
        return [
            "",  # Sem intro
            f"Atenção ouvintes da {station_name}! ",
            "Olha só quem chegou! ",
            f"E não para aqui na {station_name}! ",
            "Mais uma pérola! ",
        ]

    # Complementos opcionais
    OUTROS = [
        "",  # Sem complemento
        " Aproveite!",
        " Só sucesso!",
        " Curta aí!",
        " Pra você!",
    ]

    def __init__(self, settings_svc=None, parent: Optional[QObject] = None):
        super().__init__(parent)
        self.settings = settings_svc
        self._config = AnnouncementConfig()
        
        # Carrega configurações iniciais
        if self.settings:
            self._config.enabled = self.settings.get("songAnnouncerEnabled", True)
            self._config.voice_id = self.settings.get("songAnnouncerVoice", "locutor1")
            self._config.frequency = self.settings.get("songAnnouncerFrequency", 3)
            self._config.style = self.settings.get("songAnnouncerStyle", "natural")

        self._song_count = 0  # Contador para frequência
        self._last_template = -1  # Evita repetir template

        print("[SongAnnouncer] Inicializado")

    @pyqtProperty(bool, notify=configChanged)
    def enabled(self) -> bool:
        return self._config.enabled

    @enabled.setter
    def enabled(self, value: bool) -> None:
        self._config.enabled = value
        self.configChanged.emit()

    @pyqtProperty(str, notify=configChanged)
    def voiceId(self) -> str:
        return self._config.voice_id

    @voiceId.setter
    def voiceId(self, value: str) -> None:
        self._config.voice_id = value
        self.configChanged.emit()

    @pyqtProperty(int, notify=configChanged)
    def frequency(self) -> int:
        return self._config.frequency

    @frequency.setter
    def frequency(self, value: int) -> None:
        self._config.frequency = max(1, value)
        self.configChanged.emit()

    @pyqtProperty(str, notify=configChanged)
    def style(self) -> str:
        return self._config.style

    @style.setter
    def style(self, value: str) -> None:
        if value in self.TEMPLATES:
            self._config.style = value
            self.configChanged.emit()

    @pyqtSlot(result=list)
    def getStyles(self) -> List[str]:
        """Retorna estilos disponíveis"""
        return list(self.TEMPLATES.keys())

    @pyqtSlot(str, str, result=str)
    def generate(self, artist: str, title: str) -> str:
        """
        Gera texto de locução para uma música.
        
        Args:
            artist: Nome do artista
            title: Título da música
            
        Returns:
            Texto de locução formatado
        """
        if not self._config.enabled:
            return ""

        # Verifica frequência
        self._song_count += 1
        if self._song_count % self._config.frequency != 0:
            return ""

        # Obtém templates do estilo
        templates = self.TEMPLATES.get(self._config.style, self.TEMPLATES["natural"])

        # Seleciona template diferente do anterior
        available = list(range(len(templates)))
        if self._last_template in available and len(available) > 1:
            available.remove(self._last_template)

        template_idx = random.choice(available)
        self._last_template = template_idx
        template = templates[template_idx]

        # Formata o texto
        text = template.format(artist=artist, title=title)

        # Adiciona intro e complemento aleatórios
        if random.random() < 0.3:  # 30% de chance
            text = random.choice(self.INTROS) + text
        if random.random() < 0.2:  # 20% de chance
            text = text + random.choice(self.OUTROS)

        print(f"[SongAnnouncer] Gerado: {text[:50]}...")
        self.announcementReady.emit(text)
        return text

    @pyqtSlot(str, str, str, result=str)
    def generateWithStyle(self, artist: str, title: str, style: str) -> str:
        """Gera locução com estilo específico"""
        old_style = self._config.style
        self._config.style = style
        result = self.generate(artist, title)
        self._config.style = old_style
        return result

    @pyqtSlot()
    def reset(self) -> None:
        """Reseta contador de músicas"""
        self._song_count = 0

    @pyqtSlot(result=dict)
    def getConfig(self) -> dict:
        """Retorna configuração atual"""
        return {
            "enabled": self._config.enabled,
            "voice_id": self._config.voice_id,
            "frequency": self._config.frequency,
            "style": self._config.style,
        }

    @pyqtSlot(dict)
    def setConfig(self, config: dict) -> None:
        """Define configuração"""
        if "enabled" in config:
            self._config.enabled = config["enabled"]
        if "voice_id" in config:
            self._config.voice_id = config["voice_id"]
        if "frequency" in config:
            self._config.frequency = max(1, config["frequency"])
        if "style" in config:
            if config["style"] in self.TEMPLATES:
                self._config.style = config["style"]
        self.configChanged.emit()
