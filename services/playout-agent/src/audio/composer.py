"""
Composição de locuções (Previsão do tempo / Hora certa):
[vinheta antes] + voz sobre um fundo musical abaixado + [vinheta depois].

Chaves (prefixo = "weather" ou "timecheck"):
  <p>VinhetaBefore, <p>VinhetaAfter  arquivo ou pasta (sorteia um)
  <p>BedPath                         pasta (ou arquivo) de fundos
  <p>BedVolume                       0-100, volume do fundo por baixo da voz (padrão 25)
"""
import math
import os
import random

AUDIO_EXT = (".mp3", ".wav", ".ogg", ".flac", ".m4a")
BED_LEAD_MS = 700    # fundo entra antes da voz
BED_TAIL_MS = 1200   # e sai depois dela, com fade


def _pick(path: str) -> str:
    """Arquivo, ou um sorteado da pasta; vazio se não houver."""
    if not path: return ""
    if os.path.isfile(path): return path
    if os.path.isdir(path):
        files = [os.path.join(r, f) for r, _, fs in os.walk(path) for f in fs if f.lower().endswith(AUDIO_EXT)]  # inclui subpastas
        return random.choice(files) if files else ""
    return ""


def has_composition(get, prefix: str) -> bool:
    return any(get(f"{prefix}{k}", "") for k in ("VinhetaBefore", "VinhetaAfter", "BedPath"))


def compose(voice_path: str, get, prefix: str) -> str:
    """Devolve o caminho do áudio composto (ou o da voz, se não houver nada a compor)."""
    if not has_composition(get, prefix): return voice_path
    from pydub import AudioSegment, effects

    voice = AudioSegment.from_file(voice_path)
    bed_file = _pick(get(f"{prefix}BedPath", ""))
    if bed_file:
        vol = max(1, min(100, int(get(f"{prefix}BedVolume", 25) or 25)))
        total = BED_LEAD_MS + len(voice) + BED_TAIL_MS
        # Lê só o trecho necessário do fundo (decodificar a música inteira levava ~1 min)
        bed = effects.normalize(AudioSegment.from_file(bed_file, start_second=0, duration=total / 1000 + 1))
        while len(bed) < total: bed += bed          # fundo curto: repete
        bed = (bed[:total] + 20 * math.log10(vol / 100)).fade_in(300).fade_out(BED_TAIL_MS)
        voice = bed.overlay(voice, position=BED_LEAD_MS)

    out = AudioSegment.empty()
    for key, seg in (("VinhetaBefore", None), (None, voice), ("VinhetaAfter", None)):
        f = _pick(get(f"{prefix}{key}", "")) if key else ""
        if seg is not None: out += seg
        elif f: out += AudioSegment.from_file(f)

    dst = os.path.splitext(voice_path)[0] + f"_{prefix}_mix.wav"
    out.export(dst, format="wav")
    return dst
