"""
═══════════════════════════════════════════════════════════════════════════════
                    PATHS CONFIG - Configuração de Caminhos
═══════════════════════════════════════════════════════════════════════════════

Centraliza a localização de binários e diretórios importantes do sistema.
"""

import os
import shutil

# Caminhos conhecidos para busca de binários (FFmpeg)
KNOWN_FFMPEG_PATHS = [
    r"C:\Users\Will\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-8.1.2-full_build\bin",
    r"C:\Users\Will\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-8.0.1-full_build\bin",
]

def get_ffmpeg_bin_dir() -> str:
    """
    Tenta encontrar o diretório dos binários do FFmpeg.
    Ordem de prioridade:
    1. PATH do sistema
    2. Busca dinâmica na pasta do Winget (v2.0)
    3. Caminhos conhecidos (fallback)
    4. Nulo (Se não encontrar)
    """
    # 1. Verifica se ffmpeg já está no PATH
    ffmpeg_cmd = shutil.which("ffmpeg")
    if ffmpeg_cmd:
        return os.path.dirname(ffmpeg_cmd)

    # 2. Busca dinâmica na pasta do Winget (resiliente a novas versões)
    try:
        local_appdata = os.environ.get("LOCALAPPDATA") or os.path.expanduser(r"~\AppData\Local")
        packages_dir = os.path.join(local_appdata, "Microsoft", "WinGet", "Packages")
        if os.path.exists(packages_dir):
            for folder in os.listdir(packages_dir):
                if folder.startswith("Gyan.FFmpeg"):
                    folder_path = os.path.join(packages_dir, folder)
                    if os.path.isdir(folder_path):
                        for sub in os.listdir(folder_path):
                            if sub.startswith("ffmpeg-"):
                                bin_path = os.path.join(folder_path, sub, "bin")
                                if os.path.exists(os.path.join(bin_path, "ffmpeg.exe")):
                                    return bin_path
    except Exception:
        pass

    # 3. Verifica caminhos conhecidos
    for path in KNOWN_FFMPEG_PATHS:
        if os.path.exists(os.path.join(path, "ffmpeg.exe")):
            return path

    return ""

def get_binary_path(name: str) -> str:
    """Retorna o caminho completo de um binário (ffmpeg, ffprobe, etc)"""
    bin_dir = get_ffmpeg_bin_dir()
    if bin_dir:
        ext = ".exe" if os.name == "nt" else ""
        full_path = os.path.join(bin_dir, f"{name}{ext}")
        if os.path.exists(full_path):
            return full_path

    # Fallback para o comando direto (confia no PATH)
    return name

# Configurações de export para outros módulos
FFMPEG_PATH = get_binary_path("ffmpeg")
FFPROBE_PATH = get_binary_path("ffprobe")
FFMPEG_BIN_DIR = get_ffmpeg_bin_dir()
