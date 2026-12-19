"""
Conftest específico para testes unitários.

Este conftest mocka o PyQt6 quando não está disponível no ambiente Python
que está rodando os testes. Isso permite que testes unitários rodem em
qualquer Python, inclusive sem PyQt6 instalado (ex: CI, Python global).

Estratégia:
    - Se PyQt6 estiver instalado: testes rodam normalmente.
    - Se PyQt6 NÃO estiver: um mock completo é inserido no sys.modules
      antes de qualquer import dos módulos do projeto.
"""

import sys
from unittest.mock import MagicMock


def _create_qt_mock():
    """Cria um mock completo do PyQt6 para uso em testes sem o pacote."""
    qt_mock = MagicMock()

    # QObject deve ser uma classe real para herança funcionar
    class MockQObject:
        def __init__(self, parent=None):
            pass

    # pyqtSignal deve retornar algo que suporta .connect() e .emit()
    def mock_signal(*args, **kwargs):
        signal = MagicMock()
        signal.connect = MagicMock()
        signal.emit = MagicMock()
        signal.disconnect = MagicMock()
        return signal

    qt_mock.QtCore.QObject = MockQObject
    qt_mock.QtCore.pyqtSignal = mock_signal
    qt_mock.QtCore.pyqtSlot = lambda *a, **k: (lambda f: f)
    qt_mock.QtCore.pyqtProperty = lambda *a, **k: (lambda f: f)
    qt_mock.QtCore.QTimer = MagicMock()

    return qt_mock


# Injeta mock do PyQt6 apenas se não estiver instalado
try:
    import PyQt6
except ImportError:
    _qt_mock = _create_qt_mock()
    sys.modules["PyQt6"] = _qt_mock
    sys.modules["PyQt6.QtCore"] = _qt_mock.QtCore
    sys.modules["PyQt6.QtWidgets"] = _qt_mock
    sys.modules["PyQt6.QtGui"] = _qt_mock
    sys.modules["PyQt6.QtQml"] = _qt_mock
    sys.modules["PyQt6.QtQuick"] = _qt_mock
    # Também mocka vlc se não estiver disponível
    try:
        import vlc
    except ImportError:
        sys.modules["vlc"] = MagicMock()
    # Mocka miniaudio
    try:
        import miniaudio
    except ImportError:
        sys.modules["miniaudio"] = MagicMock()
    # Mocka piper
    try:
        import piper
    except ImportError:
        sys.modules["piper"] = MagicMock()
    # Mocka onnxruntime
    try:
        import onnxruntime
    except ImportError:
        sys.modules["onnxruntime"] = MagicMock()
    # Mocka pydub e audioop (dependências de audio_utils.py)
    try:
        import audioop
    except ImportError:
        sys.modules["audioop"] = MagicMock()
    try:
        import pyaudioop
    except ImportError:
        sys.modules["pyaudioop"] = MagicMock()
    try:
        import pydub
    except ImportError:
        _pydub_mock = MagicMock()
        _pydub_mock.AudioSegment = MagicMock()
        sys.modules["pydub"] = _pydub_mock
        sys.modules["pydub.audio_segment"] = MagicMock()
        sys.modules["pydub.utils"] = MagicMock()
    # Mocka mutagen
    try:
        import mutagen
    except ImportError:
        sys.modules["mutagen"] = MagicMock()
        sys.modules["mutagen.mp3"] = MagicMock()
        sys.modules["mutagen.flac"] = MagicMock()
        sys.modules["mutagen.id3"] = MagicMock()
