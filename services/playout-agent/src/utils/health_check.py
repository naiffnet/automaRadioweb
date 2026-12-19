"""
═══════════════════════════════════════════════════════════════════════════════
                    SYSTEM HEALTH - Diagnóstico do Sistema
═══════════════════════════════════════════════════════════════════════════════

Valida dependências críticas para o funcionamento do MediaPlayout.
"""

import os
import shutil
from typing import Any, Dict, Tuple

from src.config.paths import FFMPEG_PATH, FFPROBE_PATH
from src.utils.audio_utils import safe_log


def check_vlc() -> Tuple[bool, str]:
    """Verifica se o runtime do VLC está disponível"""
    try:
        import vlc
        instance = vlc.Instance()
        if instance:
            return True, "VLC Runtime detectado e operante."
        return False, "Falha ao instanciar o VLC."
    except ImportError:
        return False, "Módulo 'python-vlc' não encontrado."
    except Exception as e:
        return False, f"Erro ao carregar VLC: {e}"

def check_ffmpeg() -> Tuple[bool, str]:
    """Verifica se o FFmpeg/ffprobe estão configurados"""
    if os.path.exists(FFMPEG_PATH) and os.path.exists(FFPROBE_PATH):
        return True, f"FFmpeg detectado em: {os.path.dirname(FFMPEG_PATH)}"

    # Fallback: verifica no PATH
    if shutil.which("ffmpeg") and shutil.which("ffprobe"):
        return True, "FFmpeg detectado no PATH do sistema."

    return False, "FFmpeg/ffprobe não encontrados. Análise de áudio desabilitada."

def check_miniaudio() -> Tuple[bool, str]:
    """Verifica se o motor Miniaudio está disponível"""
    try:
        import miniaudio
        return True, "Miniaudio (Aux Player) pronto para uso."
    except ImportError:
        return False, "Módulo 'miniaudio' não encontrado."
    except Exception as e:
        return False, f"Erro ao carregar Miniaudio: {e}"

def run_diagnostic() -> Dict[str, Any]:
    """Executa um diagnóstico completo e retorna um relatório"""
    vlc_ok, vlc_msg = check_vlc()
    ffmpeg_ok, ffmpeg_msg = check_ffmpeg()
    miniaudio_ok, miniaudio_msg = check_miniaudio()

    results = {
        "status": "OK" if vlc_ok and ffmpeg_ok else "WARNING" if vlc_ok else "CRITICAL",
        "timestamp": os.getlogin(),
        "checks": {
            "vlc": {"ok": vlc_ok, "message": vlc_msg},
            "ffmpeg": {"ok": ffmpeg_ok, "message": ffmpeg_msg},
            "miniaudio": {"ok": miniaudio_ok, "message": miniaudio_msg},
        },
        "critical_failures": not vlc_ok
    }

    return results

def print_health_report():
    """Imprime um relatório formatado no console"""
    report = run_diagnostic()

    safe_log("\n" + "="*60)
    safe_log("         DIAGNÓSTICO DE SAÚDE DO SISTEMA (MediaPlayout)")
    safe_log("="*60)

    for key, data in report["checks"].items():
        symbol = "✅" if data["ok"] else "❌" if key == "vlc" else "⚠️"
        safe_log(f" {symbol} {key.upper()}: {data['message']}")

    if report["critical_failures"]:
        safe_log("\n" + "!"*60)
        safe_log("  ERRO CRÍTICO: O sistema não pode iniciar sem o VLC.")
        safe_log("  Certifique-se de que o VLC (64-bit) está instalado.")
        safe_log("!"*60)

    safe_log("="*60 + "\n")

    return not report["critical_failures"]
