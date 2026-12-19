"""
═══════════════════════════════════════════════════════════════════════════════
                    AUDIO UTILS - Utilitários de Áudio com Pydub
═══════════════════════════════════════════════════════════════════════════════

Módulo de processamento de áudio usando Pydub.

Funcionalidades:
    - Análise de loudness (LUFS)
    - Detecção de silêncio
    - Normalização de áudio
    - Conversão de formatos
    - Fade in/out
    - Corte e edição
"""

import os
import threading
from typing import Any, Dict, List, Optional, Tuple

# Injeta caminhos do FFmpeg no PATH do Windows ANTES de importar o pydub para garantir detecção imediata
from src.config.paths import FFMPEG_BIN_DIR, FFMPEG_PATH, FFPROBE_PATH
if FFMPEG_BIN_DIR and FFMPEG_BIN_DIR not in os.environ.get("PATH", ""):
    os.environ["PATH"] += os.pathsep + FFMPEG_BIN_DIR

from pydub import AudioSegment
from pydub.effects import normalize
from pydub.silence import detect_nonsilent, detect_silence

# Lock global para logs sincronizados (Evita corrupção de buffer no crash fatal)
_LOG_LOCK = threading.RLock()

_FILE_LOGGER = None


def enable_file_log(path: str, max_bytes: int = 5 * 1024 * 1024, backups: int = 5):
    """P1-8: safe_log also goes to a rotating file (5 MB x 5), so a crash leaves evidence."""
    global _FILE_LOGGER
    import logging
    from logging.handlers import RotatingFileHandler

    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    logger = logging.getLogger("playout")
    logger.setLevel(logging.INFO)
    logger.propagate = False
    if not logger.handlers:
        handler = RotatingFileHandler(path, maxBytes=max_bytes, backupCount=backups, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s %(message)s"))
        logger.addHandler(handler)
    _FILE_LOGGER = logger
    return logger


def safe_log(message):
    try:
        with _LOG_LOCK:
            # Força cast para string e garante flush
            print(str(message), flush=True)
    except:
        pass
    if _FILE_LOGGER is not None:
        try:
            _FILE_LOGGER.info(str(message))
        except Exception:
            pass

# Cache global para resultados de análise com proteção de thread
_AUDIO_INFO_CACHE: Dict[str, Dict[str, Any]] = {}
_CACHE_LOCK = threading.Lock()

def _configure_ffmpeg() -> None:
    """Configura FFmpeg globalmente usando o módulo centralizado de caminhos"""
    if FFMPEG_BIN_DIR:
        AudioSegment.converter = FFMPEG_PATH
        AudioSegment.ffmpeg = FFMPEG_PATH
        AudioSegment.ffprobe = FFPROBE_PATH

        # Garante que o diretório bin está no PATH para subprocessos complexos do Pydub
        if FFMPEG_BIN_DIR not in os.environ.get("PATH", ""):
            os.environ["PATH"] += os.pathsep + FFMPEG_BIN_DIR
            print(f"[AudioUtils] Infraestrutura FFmpeg vinculada: {FFMPEG_BIN_DIR}")
    else:
        print("[AudioUtils] AVISO: FFmpeg não encontrado. Algumas funções de áudio podem falhar.")

# Configura ao importar
_configure_ffmpeg()

# ═══════════════════════════════════════════════════════════════════════════════
# ANÁLISE DE ÁUDIO
# ═══════════════════════════════════════════════════════════════════════════════

def get_audio_duration_fast(file_path: str) -> int:
    """
    Obtém a duração do áudio em ms de forma extremamente rápida usando ffprobe.
    Evita carregar o áudio completo na memória.
    """
    import json
    import subprocess

    if not file_path or not os.path.exists(file_path):
        if file_path and file_path.startswith("ai_task://"):
            return 0
        return 0

    try:
        # Usa o caminho configurado no src.config.paths
        cmd = [
            FFPROBE_PATH,
            "-v", "quiet",
            "-print_format", "json",
            "-show_format",
            file_path
        ]

        # Executa silenciosamente com encoding explícito utf-8
        result = subprocess.run(cmd, capture_output=True, text=True, check=True, encoding='utf-8', errors='replace')
        data = json.loads(result.stdout)

        duration = float(data.get('format', {}).get('duration', 0))
        return int(duration * 1000)
    except Exception:
        # Se falhar o ffprobe, tenta o método lento como fallback (cached)
        info = get_audio_info(file_path)
        return info.get('duration_ms', 0)


def get_audio_info(file_path: str, fast: bool = True) -> Dict[str, Any]:
    """
    Obtém informações detalhadas do áudio (com cache e segurança de thread).
    Se fast=True, evita carregar o áudio completo na memória (usa Mutagen/ffprobe).
    """
    if not file_path or file_path.startswith("ai_task://"):
        return {}

    # Verifica cache com trava
    with _CACHE_LOCK:
        if file_path in _AUDIO_INFO_CACHE:
            # Se já temos a info completa (não fast), retorna. 
            # Se pedimos fast e o que temos é fast, retorna também.
            cached = _AUDIO_INFO_CACHE[file_path]
            if not fast or cached.get('_fast_metadata'):
                return cached

    try:
        if fast:
            # Extração rápida via Mutagen (já implementada no utils/media.py mas vamos unificar aqui se possível)
            from src.utils.media import get_metadata
            meta = get_metadata(file_path)
            
            info = {
                'duration_ms': meta.get('duration', 0) * 1000,
                'duration_sec': float(meta.get('duration', 0)),
                'channels': 2, # Fallback comum
                'sample_width': 2,
                'frame_rate': 44100,
                'loudness': -14.0, # Valor "padrão" para metadados rápidos
                'rms': 0,
                '_fast_metadata': True
            }
        else:
            # Método pesado (Lento) - Carrega o áudio completo
            audio = AudioSegment.from_file(file_path)
            info = {
                'duration_ms': len(audio),
                'duration_sec': len(audio) / 1000.0,
                'channels': audio.channels,
                'sample_width': audio.sample_width,
                'frame_rate': audio.frame_rate,
                'loudness': audio.dBFS,
                'max_dBFS': audio.max_dBFS,
                'rms': audio.rms,
                '_fast_metadata': False
            }

        # Salva no cache com trava
        with _CACHE_LOCK:
            _AUDIO_INFO_CACHE[file_path] = info
        return info
    except Exception as e:
        safe_log(f"[AudioUtils] Erro ao analisar {file_path}: {e}")
        return {}


def analyze_audio_levels(file_path: str, chunk_ms: int = 100) -> List[Tuple[float, float]]:
    """
    Analisa os níveis de áudio (RMS) em intervalos regulares para visualização (VU Meter).
    """
    if not file_path or file_path.startswith("ai_task://") or not os.path.exists(file_path) or os.path.isdir(file_path):
        return []

    try:
        if os.path.getsize(file_path) < 100:
            safe_log(f"[AudioUtils] Arquivo muito pequeno ou corrompido: {file_path}")
            return []

        audio = AudioSegment.from_file(file_path)
        safe_log(f"[AudioUtils] Analisando: {os.path.basename(file_path)} ({len(audio)}ms)")

        # Separa canais (Mono -> Stereo Simulado para VU)
        if audio.channels == 1:
            safe_log(f"[AudioUtils] Áudio Mono detectado: {os.path.basename(file_path)}")
            left = audio
            right = audio # Duplica para o canal direito
        else:
            channels = audio.split_to_mono()
            left = channels[0]
            right = channels[1] if len(channels) > 1 else channels[0]

        duration_ms = len(audio)
        samples: List[Tuple[float, float]] = []

        # Itera em chunks
        for i in range(0, duration_ms, chunk_ms):
            chunk_l = left[i:i+chunk_ms]
            chunk_r = right[i:i+chunk_ms]

            def apply_saturation(v: float) -> float:
                if v > 0.8:
                    # Fase 2: Saturação (Top 20%). Comprime o sinal para não "colar" no topo
                    return 0.8 + (v - 0.8) * 0.2
                return v

            # RMS (root mean square) -> amplitude média
            raw_l = (chunk_l.rms / 32768.0) * 8.0
            raw_r = (chunk_r.rms / 32768.0) * 8.0

            val_l = min(1.0, apply_saturation(raw_l))
            val_r = min(1.0, apply_saturation(raw_r))

            samples.append((val_l, val_r))

        safe_log(f"[AudioUtils] Análise concluída gerando {len(samples)} samples.")
        return samples
    except Exception as e:
        safe_log(f"[AudioUtils] CRITICAL: Erro ao analisar níveis: {e}")
        return []


def detect_silence_ranges(file_path: str, min_silence_len: int = 1000,
                         silence_thresh: int = -40) -> List[Tuple[int, int]]:
    """
    Detecta intervalos de silêncio no áudio.
    """
    try:
        audio = AudioSegment.from_file(file_path)
        silences = detect_silence(
            audio,
            min_silence_len=min_silence_len,
            silence_thresh=silence_thresh
        )
        return silences
    except Exception as e:
        print(f"[AudioUtils] Erro ao detectar silêncio: {e}")
        return []


# ═══════════════════════════════════════════════════════════════════════════════
# PROCESSAMENTO DE ÁUDIO
# ═══════════════════════════════════════════════════════════════════════════════

def normalize_audio(file_path: str, output_path: Optional[str] = None,
                    target_dBFS: float = -20.0) -> Optional[str]:
    """
    Normaliza o áudio para um nível específico.
    
    Args:
        file_path: Arquivo de entrada
        output_path: Arquivo de saída (None = sobrescreve)
        target_dBFS: Nível alvo em dBFS
        
    Returns:
        Caminho do arquivo normalizado ou None se erro
    """
    try:
        audio = AudioSegment.from_file(file_path)

        # Normaliza
        normalized = normalize(audio)

        # Ajusta para o nível alvo
        change_in_dBFS = target_dBFS - normalized.dBFS
        normalized = normalized.apply_gain(change_in_dBFS)

        # Salva
        if output_path is None:
            output_path = file_path

        normalized.export(output_path, format=os.path.splitext(output_path)[1][1:])
        return output_path

    except Exception as e:
        print(f"[AudioUtils] Erro ao normalizar: {e}")
        return None


def apply_fade(file_path: str, output_path: str,
               fade_in_ms: int = 0, fade_out_ms: int = 0) -> Optional[str]:
    """
    Aplica fade in/out no áudio.
    
    Args:
        file_path: Arquivo de entrada
        output_path: Arquivo de saída
        fade_in_ms: Duração do fade in em ms
        fade_out_ms: Duração do fade out em ms
        
    Returns:
        Caminho do arquivo processado ou None se erro
    """
    try:
        audio = AudioSegment.from_file(file_path)

        if fade_in_ms > 0:
            audio = audio.fade_in(fade_in_ms)

        if fade_out_ms > 0:
            audio = audio.fade_out(fade_out_ms)

        audio.export(output_path, format=os.path.splitext(output_path)[1][1:])
        return output_path

    except Exception as e:
        print(f"[AudioUtils] Erro ao aplicar fade: {e}")
        return None


def trim_silence(file_path: str, output_path: str,
                silence_thresh: int = -40) -> Optional[str]:
    """
    Remove silêncio do início e fim do áudio.
    
    Args:
        file_path: Arquivo de entrada
        output_path: Arquivo de saída
        silence_thresh: Threshold de silêncio em dBFS
        
    Returns:
        Caminho do arquivo processado ou None se erro
    """
    try:
        audio = AudioSegment.from_file(file_path)

        # Detecta partes não-silenciosas
        nonsilent_ranges = detect_nonsilent(
            audio,
            min_silence_len=100,
            silence_thresh=silence_thresh
        )

        if not nonsilent_ranges:
            return None

        # Pega do primeiro ao último som
        start_trim = nonsilent_ranges[0][0]
        end_trim = nonsilent_ranges[-1][1]

        trimmed = audio[start_trim:end_trim]
        trimmed.export(output_path, format=os.path.splitext(output_path)[1][1:])

        return output_path

    except Exception as e:
        print(f"[AudioUtils] Erro ao remover silêncio: {e}")
        return None


# ═══════════════════════════════════════════════════════════════════════════════
# CONVERSÃO E EXPORTAÇÃO
# ═══════════════════════════════════════════════════════════════════════════════

def convert_format(file_path: str, output_path: str,
                   bitrate: str = "192k") -> Optional[str]:
    """
    Converte áudio para outro formato.
    
    Args:
        file_path: Arquivo de entrada
        output_path: Arquivo de saída (extensão define formato)
        bitrate: Bitrate de saída
        
    Returns:
        Caminho do arquivo convertido ou None se erro
    """
    try:
        audio = AudioSegment.from_file(file_path)
        format_out = os.path.splitext(output_path)[1][1:]

        audio.export(
            output_path,
            format=format_out,
            bitrate=bitrate
        )

        return output_path

    except Exception as e:
        print(f"[AudioUtils] Erro ao converter: {e}")
        return None


def extract_segment(file_path: str, output_path: str,
                   start_ms: int, end_ms: int) -> Optional[str]:
    """
    Extrai um segmento do áudio.
    
    Args:
        file_path: Arquivo de entrada
        output_path: Arquivo de saída
        start_ms: Início em ms
        end_ms: Fim em ms
        
    Returns:
        Caminho do arquivo extraído ou None se erro
    """
    try:
        audio = AudioSegment.from_file(file_path)
        segment = audio[start_ms:end_ms]

        segment.export(output_path, format=os.path.splitext(output_path)[1][1:])
        return output_path

    except Exception as e:
        print(f"[AudioUtils] Erro ao extrair segmento: {e}")
        return None
