"""Notícia IA demorava ~2 min para entrar e a tela mostrava "NO AR" errado (15/12/2026).

1. O tratamento da voz (compressor do pydub, amostra por amostra em Python)
   rodava na thread da tela: numa locução de 3 min, ~90 s de app travado.
2. Um segundo clique no mesmo item gerava a mesma voz de novo (e tocaria duas vezes).
3. Enquanto a voz era gerada, o Deck 1 dizia "NO AR" com a faixa anterior tocando.
"""

import math
import threading
import time
from array import array

from pydub import AudioSegment, effects
from PyQt6.QtCore import QCoreApplication, QObject, pyqtSignal

from src.audio.engineer import fast_compress
from src.backend.mixins.decks import PREPARING_TEXT, build_deck_info
from src.backend.services.ai_service import AIService
from src.modules.ai_voice.services.voice_service import VoiceEngine


def _app():
    return QCoreApplication.instance() or QCoreApplication([])


def _voice_like(seconds, sr=22050):
    """Senoide com volume variando (fala alta e baixa), 16 bits mono."""
    n = int(seconds * sr)
    samples = array("h", (
        int(30000 * (0.15 + 0.85 * abs(math.sin(i / sr * 1.3))) * math.sin(2 * math.pi * 220 * i / sr))
        for i in range(n)
    ))
    return AudioSegment(samples.tobytes(), frame_rate=sr, sample_width=2, channels=1)


def test_fast_compress_matches_pydub_loudness():
    audio = _voice_like(3)
    ref = effects.compress_dynamic_range(audio, threshold=-16.0, ratio=3.0, attack=5.0, release=50.0)
    out = fast_compress(audio, threshold=-16.0, ratio=3.0, attack=5.0, release=50.0)
    assert len(out) == len(audio)
    assert out.frame_rate == audio.frame_rate and out.sample_width == audio.sample_width
    # Reduz o pico como o do pydub (diferença pequena de nível)
    assert out.dBFS < audio.dBFS
    assert abs(out.dBFS - ref.dBFS) < 1.5
    assert abs(out.max_dBFS - ref.max_dBFS) < 1.5


def test_fast_compress_handles_three_minutes_quickly():
    audio = _voice_like(1).apply_gain(0) * 180  # 3 min
    t0 = time.perf_counter()
    out = fast_compress(audio)
    assert len(out) == len(audio)
    assert time.perf_counter() - t0 < 5.0


class _Engineer:
    def __init__(self):
        self.thread = None

    def enhance_ai_voice(self, path, pitch=1.0):
        self.thread = threading.get_ident()
        return True


class _Cache:
    def save(self, key, voice_id, path, category):
        return path + ".cached"


def test_voice_post_processing_runs_off_the_gui_thread():
    app = _app()
    eng = VoiceEngine.__new__(VoiceEngine)
    QObject.__init__(eng)
    eng.audio_engineer = _Engineer()
    eng.cache = _Cache()
    eng._is_synthesizing = True
    eng._pending_queue = []
    eng._mainThreadCall.connect(eng._exec_main_call)
    got = []
    eng.synthesisComplete.connect(lambda p, c: got.append((p, c, threading.get_ident())))

    eng._on_synthesis_complete("voz.wav", "texto", "locutor1", "noticias", 1.0, 1.0)
    # Volta na hora: a tela não espera o tratamento
    assert got == []
    deadline = time.time() + 5
    while not got and time.time() < deadline:
        app.processEvents()
        time.sleep(0.01)

    gui = threading.get_ident()
    assert got and got[0][:2] == ("voz.wav.cached", "noticias")
    assert got[0][2] == gui                       # sinal entregue na thread da tela
    assert eng.audio_engineer.thread != gui       # tratamento fora dela
    assert eng._is_synthesizing is False


class _Voice(QObject):
    synthesisComplete = pyqtSignal(str, str)
    synthesisError = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.calls = []

    def synthesize(self, text, voice, category, speed_override=0.0):
        self.calls.append((text, category))


class _News:
    def generateScript(self):
        return "Boletim de notícias."


class _Settings:
    def get(self, key, default=None):
        return default


def _service():
    _app()
    svc = AIService.__new__(AIService)
    QObject.__init__(svc)
    svc.voice_engine = _Voice()
    svc.settings = _Settings()
    svc.news_hour = _News()
    svc.song_announcer = type("S", (), {"voiceId": "locutor1"})()
    svc.playlist = type("P", (), {"items": [{}, {}, {}]})()
    svc._pending_idx = -1
    svc._current_category = ""
    svc._preparing = None
    svc._setup_connections()
    return svc


def test_second_click_does_not_generate_the_same_voice_twice():
    svc = _service()
    changes = []
    svc.preparingChanged.connect(lambda: changes.append(svc.preparing_index()))

    assert svc.process_manual_task("ai_task://news", 1) is True
    assert svc.process_manual_task("ai_task://news", 1) is True
    assert len(svc.voice_engine.calls) == 1
    assert svc.preparing_index() == 1

    ready = []
    svc.announcementReady.connect(lambda p, c: ready.append((p, c)))
    # Voz de outra categoria (anúncio de música) não encerra a espera da notícia
    svc.voice_engine.synthesisComplete.emit("anuncio.wav", "songs")
    assert svc.preparing_index() == 1
    svc.voice_engine.synthesisComplete.emit("noticia.wav", "noticias")
    assert svc.preparing_index() == -1
    assert ready[-1] == ("noticia.wav", "noticias")
    assert changes == [1, -1]

    # Depois de pronta, um novo pedido gera de novo
    svc.process_manual_task("ai_task://news", 1)
    assert len(svc.voice_engine.calls) == 2


def test_synthesis_error_clears_the_waiting_state():
    svc = _service()
    svc.process_manual_task("ai_task://news", 2)
    assert svc.preparing_index() == 2
    svc.voice_engine.synthesisError.emit("falhou")
    assert svc.preparing_index() == -1


def test_deck_says_the_voice_is_still_being_generated():
    item = {"type": "ai_task", "path": "ai_task://news", "title": "Giro de Notícias"}
    waiting = build_deck_info(1, item, preparing=True)
    assert waiting["preparing"] is True and waiting["artist"] == PREPARING_TEXT
    ready = build_deck_info(1, item)
    assert ready["preparing"] is False and ready["artist"] == "Voz gerada"
