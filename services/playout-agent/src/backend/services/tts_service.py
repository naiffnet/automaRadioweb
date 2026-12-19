"""
═══════════════════════════════════════════════════════════════════════════════
                    TTS SERVICE - Text-to-Speech com Vozes Neurais
═══════════════════════════════════════════════════════════════════════════════

Serviço de síntese de voz usando Microsoft Edge TTS (vozes neurais).
Oferece 3 vozes brasileiras de alta qualidade para locuções de rádio.
"""

import asyncio
import hashlib
import os
import tempfile
from typing import Dict, List, Optional

from PyQt6.QtCore import QObject, QThread, pyqtProperty, pyqtSignal, pyqtSlot

# Tenta importar edge_tts, com fallback gracioso
try:
    import edge_tts
    EDGE_TTS_AVAILABLE = True
except ImportError:
    EDGE_TTS_AVAILABLE = False
    print("[TTSService] AVISO: edge-tts não instalado. Execute: pip install edge-tts")


class TTSWorker(QThread):
    """Worker thread para geração assíncrona de TTS"""

    finished = pyqtSignal(str)  # Caminho do arquivo gerado
    error = pyqtSignal(str)     # Mensagem de erro
    progress = pyqtSignal(str)  # Status de progresso

    def __init__(self, text: str, voice: str, output_path: str):
        super().__init__()
        self.text = text
        self.voice = voice
        self.output_path = output_path

    def run(self):
        """Executa a geração de TTS em thread separada"""
        try:
            self.progress.emit("Conectando ao serviço de voz...")

            async def generate():
                # SSML com prosódia para voz mais natural e fluente
                ssml_text = (
                    f'<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="pt-BR">'
                    f'<voice name="{self.voice}">'
                    f'<prosody rate="-5%" pitch="-2Hz">'
                    f'{self.text}'
                    f'</prosody></voice></speak>'
                )
                communicate = edge_tts.Communicate(ssml_text, self.voice)
                await communicate.save(self.output_path)

            # Cria novo event loop para esta thread
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(generate())
            loop.close()

            self.progress.emit("Áudio gerado com sucesso!")
            self.finished.emit(self.output_path)

        except Exception as e:
            self.error.emit(f"Erro ao gerar áudio: {str(e)}")


class TTSService(QObject):
    """
    Serviço de Text-to-Speech com 3 vozes neurais brasileiras.
    
    Vozes disponíveis:
    - locutor1: Antonio (masculino, grave, formal)
    - locutor2: Francisca (feminino, natural, versátil)  
    - locutor3: Fabio (masculino, jovem, enérgico)
    """

    # Signals
    audioGenerated = pyqtSignal(str)  # Emite caminho do arquivo gerado
    audioError = pyqtSignal(str)      # Emite mensagem de erro
    statusChanged = pyqtSignal(str)   # Emite status de progresso
    voicesChanged = pyqtSignal()      # Notifica mudança nas vozes

    # Vozes pré-configuradas para rádio brasileira
    VOICES: Dict[str, Dict[str, str]] = {
        "locutor1": {
            "id": "pt-BR-AntonioNeural",
            "name": "Antonio",
            "description": "Masculino • Grave • Formal",
            "gender": "male"
        },
        "locutor2": {
            "id": "pt-BR-FranciscaNeural",
            "name": "Francisca",
            "description": "Feminino • Natural • Versátil",
            "gender": "female"
        },
        "locutor3": {
            "id": "pt-BR-FabioNeural",
            "name": "Fabio",
            "description": "Masculino • Jovem • Enérgico",
            "gender": "male"
        }
    }

    def __init__(self, parent: Optional[QObject] = None):
        super().__init__(parent)

        # Diretório para arquivos TTS gerados
        self._output_dir = os.path.join(tempfile.gettempdir(), "mediaplayout_tts")
        os.makedirs(self._output_dir, exist_ok=True)

        # Worker atual (para cancelamento)
        self._current_worker: Optional[TTSWorker] = None

        # Status
        self._is_generating = False
        self._last_generated_file = ""

        print(f"[TTSService] Inicializado. Diretório de saída: {self._output_dir}")
        print(f"[TTSService] edge-tts disponível: {EDGE_TTS_AVAILABLE}")

    @pyqtProperty(bool, constant=True)
    def isAvailable(self) -> bool:
        """Retorna se o serviço TTS está disponível"""
        return EDGE_TTS_AVAILABLE

    @pyqtProperty(bool, notify=statusChanged)
    def isGenerating(self) -> bool:
        """Retorna se está gerando áudio no momento"""
        return self._is_generating

    @pyqtProperty(str, notify=audioGenerated)
    def lastGeneratedFile(self) -> str:
        """Retorna o caminho do último arquivo gerado"""
        return self._last_generated_file

    @pyqtSlot(result=list)
    def getVoices(self) -> List[Dict[str, str]]:
        """Retorna lista de vozes disponíveis para o QML"""
        voices = []
        for key, voice in self.VOICES.items():
            voices.append({
                "key": key,
                "id": voice["id"],
                "name": voice["name"],
                "description": voice["description"],
                "gender": voice["gender"]
            })
        return voices

    @pyqtSlot(str, str)
    def generate(self, text: str, voice_key: str = "locutor1") -> None:
        """
        Gera áudio TTS de forma assíncrona.
        
        Args:
            text: Texto a ser convertido em voz
            voice_key: Chave da voz (locutor1, locutor2, locutor3)
        """
        if not EDGE_TTS_AVAILABLE:
            self.audioError.emit("edge-tts não está instalado. Execute: pip install edge-tts")
            return

        if not text.strip():
            self.audioError.emit("Texto vazio. Digite algo para converter em voz.")
            return

        if self._is_generating:
            self.audioError.emit("Já existe uma geração em andamento. Aguarde...")
            return

        # Obtém configuração da voz
        voice_config = self.VOICES.get(voice_key, self.VOICES["locutor1"])
        voice_id = voice_config["id"]

        # Gera nome único para o arquivo
        text_hash = hashlib.md5(text.encode()).hexdigest()[:8]
        filename = f"tts_{voice_key}_{text_hash}.mp3"
        output_path = os.path.join(self._output_dir, filename)

        # Se já existe, retorna o cache
        if os.path.exists(output_path):
            print(f"[TTSService] Usando cache: {filename}")
            self._last_generated_file = output_path
            self.audioGenerated.emit(output_path)
            return

        # Inicia geração em thread separada
        self._is_generating = True
        self.statusChanged.emit("Gerando áudio...")

        self._current_worker = TTSWorker(text, voice_id, output_path)
        self._current_worker.finished.connect(self._on_generation_finished)
        self._current_worker.error.connect(self._on_generation_error)
        self._current_worker.progress.connect(self._on_progress)
        self._current_worker.start()

        print(f"[TTSService] Gerando: '{text[:50]}...' com voz {voice_config['name']}")

    @pyqtSlot(str, str, result=str)
    def generateSync(self, text: str, voice_key: str = "locutor1") -> str:
        """
        Gera áudio TTS de forma síncrona (bloqueia até completar).
        Útil para uso direto no player.
        
        Returns:
            Caminho do arquivo gerado ou string vazia em caso de erro
        """
        if not EDGE_TTS_AVAILABLE:
            print("[TTSService] edge-tts não disponível")
            return ""

        if not text.strip():
            return ""

        voice_config = self.VOICES.get(voice_key, self.VOICES["locutor1"])
        voice_id = voice_config["id"]

        text_hash = hashlib.md5(text.encode()).hexdigest()[:8]
        filename = f"tts_{voice_key}_{text_hash}.mp3"
        output_path = os.path.join(self._output_dir, filename)

        # Usa cache se existir
        if os.path.exists(output_path):
            return output_path

        try:
            async def generate():
                # SSML com prosódia para voz mais natural e fluente
                ssml_text = (
                    f'<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="pt-BR">'
                    f'<voice name="{voice_id}">'
                    f'<prosody rate="-5%" pitch="-2Hz">'
                    f'{text}'
                    f'</prosody></voice></speak>'
                )
                communicate = edge_tts.Communicate(ssml_text, voice_id)
                await communicate.save(output_path)

            asyncio.run(generate())
            return output_path

        except Exception as e:
            print(f"[TTSService] Erro: {e}")
            return ""

    @pyqtSlot()
    def cancel(self) -> None:
        """Cancela a geração atual"""
        if self._current_worker and self._current_worker.isRunning():
            self._current_worker.terminate()
            self._current_worker.wait()
            self._is_generating = False
            self.statusChanged.emit("Geração cancelada")

    @pyqtSlot()
    def clearCache(self) -> None:
        """Limpa todos os arquivos TTS em cache"""
        try:
            for f in os.listdir(self._output_dir):
                if f.endswith('.mp3'):
                    os.remove(os.path.join(self._output_dir, f))
            print("[TTSService] Cache limpo")
        except Exception as e:
            print(f"[TTSService] Erro ao limpar cache: {e}")

    def _on_generation_finished(self, path: str) -> None:
        """Callback quando a geração termina com sucesso"""
        self._is_generating = False
        self._last_generated_file = path
        self.statusChanged.emit("Pronto!")
        self.audioGenerated.emit(path)
        print(f"[TTSService] Áudio gerado: {path}")

    def _on_generation_error(self, message: str) -> None:
        """Callback quando ocorre erro na geração"""
        self._is_generating = False
        self.statusChanged.emit("Erro")
        self.audioError.emit(message)
        print(f"[TTSService] Erro: {message}")

    def _on_progress(self, message: str) -> None:
        """Callback para atualizações de progresso"""
        self.statusChanged.emit(message)
