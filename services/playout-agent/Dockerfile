# ═══════════════════════════════════════════════════════════════════════════════
#                    MEDIAPLAYOUT v2.0 - Dockerfile
# ═══════════════════════════════════════════════════════════════════════════════
# Build: docker build -t mediaplayout:2.0 .
# Run:   docker run -it --rm -e DISPLAY=$DISPLAY -v /tmp/.X11-unix:/tmp/.X11-unix mediaplayout:2.0
# ═══════════════════════════════════════════════════════════════════════════════

FROM python:3.13-slim

# Metadados
LABEL maintainer="MediaPlayout Team"
LABEL version="2.0"
LABEL description="MediaPlayout - Sistema de Automação de Rádio"

# Variáveis de ambiente
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV QT_QPA_PLATFORM=offscreen
ENV PLAYOUT_AOUT=dummy

# Instala dependências do sistema
RUN apt-get update && apt-get install -y --no-install-recommends \
    # VLC (Headless) e plugins
    vlc-bin \
    vlc-plugin-base \
    libvlc-dev \
    libvlccore-dev \
    # FFmpeg para análise de áudio
    ffmpeg \
    # Áudio
    pulseaudio \
    libasound2 \
    # Limpeza
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Diretório de trabalho
WORKDIR /app

# Copia requirements primeiro (cache de camadas)
COPY requirements.txt .

# Instala dependências Python
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# Copia o código fonte
COPY . .

# Cria diretórios necessários
RUN mkdir -p /app/data /app/logs /app/cache /app/storage/master /app/storage/private

# Expõe porta para WebSocket
EXPOSE 5000

# Health check (Headless aware)
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "from src.utils.health_check import run_diagnostic; exit(0 if run_diagnostic()['status'] != 'CRITICAL' else 1)"

# Comando padrão (Headless)
CMD ["python", "main_headless.py"]

# ═══════════════════════════════════════════════════════════════════════════════
# NOTAS:
# - Este Dockerfile é para ambiente Linux com X11
# - Para Windows, use o instalador nativo ou PyInstaller
# - Para produção, considere multi-stage build para reduzir tamanho
# ═══════════════════════════════════════════════════════════════════════════════
