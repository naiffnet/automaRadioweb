"""
Media Utils - Funções utilitárias para manipulação de mídia
Centraliza extração de metadados e album art para evitar duplicação
"""

import os
from typing import Any, Dict, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QImage, QPixmap

# Verificação do Mutagen (centralizada)
try:
    from mutagen import File
    from mutagen.flac import FLAC
    from mutagen.id3 import ID3, POPM
    from mutagen.mp4 import MP4
    from mutagen.oggvorbis import OggVorbis
    MUTAGEN_AVAILABLE = True
except ImportError:
    MUTAGEN_AVAILABLE = False


def format_duration(seconds: int) -> str:
    """Formata segundos em MM:SS"""
    return f"{seconds // 60:02d}:{seconds % 60:02d}"


def extract_album_art_bytes(path: str) -> Optional[bytes]:
    """Extrai os bytes brutos da capa embutida (MP3 APIC/PIC, FLAC, OGG/Opus, MP4/M4A, WMA)."""
    if not MUTAGEN_AVAILABLE or not path or not os.path.isfile(path):
        return None

    try:
        audio = None
        try:
            audio = File(path)
        except Exception:
            audio = None

        tags = getattr(audio, 'tags', None) if audio is not None else None
        if tags is None and path.lower().endswith('.mp3'):
            try:
                tags = ID3(path)
            except Exception:
                tags = None

        # ID3 (MP3) - tags APIC (ID3v2.3/2.4) ou PIC (ID3v2.2)
        if tags:
            for key in tags.keys():
                if key.startswith('APIC') or key.startswith('PIC'):
                    frame = tags[key]
                    if getattr(frame, 'data', None):
                        return bytes(frame.data)

        if not audio:
            return None

        # FLAC - pictures
        if hasattr(audio, 'pictures') and audio.pictures:
            if getattr(audio.pictures[0], 'data', None):
                return bytes(audio.pictures[0].data)

        # OGG Vorbis / Opus - metadata_block_picture (FLAC Picture em base64)
        if tags:
            mbp = tags.get('metadata_block_picture') or tags.get('METADATA_BLOCK_PICTURE')
            if mbp:
                import base64
                from mutagen.flac import Picture
                raw_b64 = mbp[0] if isinstance(mbp, list) else mbp
                pic = Picture(base64.b64decode(raw_b64))
                if pic.data:
                    return bytes(pic.data)

        # M4A/MP4 - covr
        if tags:
            covr = tags.get('covr')
            if covr and len(covr) > 0:
                return bytes(covr[0])

        # WMA/ASF - WM/Picture
        if tags:
            wm_pic = tags.get('WM/Picture')
            if wm_pic and len(wm_pic) > 0:
                raw = bytes(wm_pic[0].value) if hasattr(wm_pic[0], 'value') else bytes(wm_pic[0])
                # Cabeçalho ASF WM/Picture: 1 byte type + 4 bytes size + UTF-16LE mime\0\0 + UTF-16LE desc\0\0 + image
                if len(raw) > 9:
                    idx = 5
                    for _ in range(2):
                        end = raw.find(b'\x00\x00', idx)
                        if end == -1:
                            idx = -1
                            break
                        if (end - idx) % 2 == 1:
                            end += 1
                        idx = end + 2
                    if idx > 0 and idx < len(raw):
                        return raw[idx:]
    except Exception:
        pass

    return None


def extract_cover_to_file(path: str, cache_dir: str, size: int = 160) -> str:
    """Extrai a capa embutida de um arquivo de áudio para cache PNG e retorna o caminho normalizado."""
    if not path or not os.path.isfile(path):
        return ""
    import hashlib
    try:
        mtime_ns = os.stat(path).st_mtime_ns
    except OSError:
        mtime_ns = 0
    key = f"{path}|{mtime_ns}|{size}".encode("utf-8", errors="ignore")
    path_hash = hashlib.md5(key).hexdigest()[:16]
    cache_file = os.path.join(cache_dir, f"{path_hash}.png")
    if os.path.isfile(cache_file) and os.path.getsize(cache_file) > 0:
        return cache_file.replace("\\", "/")

    image_data = extract_album_art_bytes(path)
    if not image_data:
        # Fallback opcional: thumbnail sidecar com o mesmo nome da faixa (ex.: musica.jpg / musica.png)
        stem, _ = os.path.splitext(path)
        for ext in (".jpg", ".jpeg", ".png", ".webp"):
            sidecar = stem + ext
            if os.path.isfile(sidecar):
                try:
                    with open(sidecar, "rb") as sf:
                        image_data = sf.read()
                    break
                except OSError:
                    pass
    if not image_data:
        return ""

    try:
        os.makedirs(cache_dir, exist_ok=True)
        img = QImage()
        if img.loadFromData(image_data):
            scaled = img.scaled(
                size, size,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            if scaled.save(cache_file, "PNG"):
                return cache_file.replace("\\", "/")
    except Exception:
        pass

    return ""


def extract_album_art(path: str, size: int = 100) -> Optional[QPixmap]:
    """
    Extrai album art de um arquivo de áudio.
    """
    image_data = extract_album_art_bytes(path)
    if not image_data:
        return None
    try:
        img = QImage()
        if img.loadFromData(image_data):
            return QPixmap.fromImage(img).scaled(
                size, size,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
    except Exception:
        pass  # Silenciar erros de extração

    return None


def get_metadata(path: str) -> Dict[str, Any]:
    """
    Extrai metadados completos de um arquivo de áudio.
    """
    # Valores padrão
    result: Dict[str, Any] = {
        'title': os.path.basename(path).rsplit(".", 1)[0],
        'artist': '',
        'album': '',
        'genre': '',
        'year': '',
        'isrc': '',
        'copyright': '',
        'duration': 0,
        'duration_str': '--:--',
        'filename': os.path.basename(path)
    }

    if not MUTAGEN_AVAILABLE:
        return result

    try:
        audio = None
        try:
            audio = File(path, easy=True)
        except Exception:
            audio = None
        if audio is None and path.lower().endswith('.mp3'):
            try:
                from mutagen.easyid3 import EasyID3
                audio = EasyID3(path)
            except Exception:
                audio = None
        if audio:
            def get_tag(key: str, default: str = '') -> str:
                val = audio.get(key)
                return str(val[0]) if val and len(val) > 0 else default

            result['title'] = get_tag('title', result['title'])
            result['artist'] = get_tag('artist', '')
            result['album'] = get_tag('album', '')
            result['genre'] = get_tag('genre', '')
            result['year'] = get_tag('date', '')
            result['isrc'] = get_tag('isrc', '')
            result['copyright'] = get_tag('copyright', '')

            # Smart Fallback: Se artista estiver vazio, tenta extrair do nome do arquivo (v7.7)
            if not result['artist']:
                filename = result['title'] # rsplit já tirou a extensão
                # Prioriza " - " (espaço hífen espaço) depois apenas "-"
                if " - " in filename:
                    parts = filename.split(" - ", 1)
                    result['artist'] = parts[0].strip()
                    result['title'] = parts[1].strip()
                elif "-" in filename:
                    parts = filename.split("-", 1)
                    result['artist'] = parts[0].strip()
                    result['title'] = parts[1].strip()

            # Duração
            if hasattr(audio, 'info') and hasattr(audio.info, 'length'):
                secs = int(audio.info.length)
                result['duration'] = secs
                result['duration_str'] = format_duration(secs)
    except Exception:
        pass

    return result


def get_tag_value(path: str, tag_name: str) -> str | None:
    """
    Obtém valor de uma tag específica de um arquivo de áudio.
    Útil para buscas.
    
    Args:
        path: Caminho do arquivo de áudio
        tag_name: Nome da tag (artist, title, album, etc.)
    
    Returns:
        Valor da tag em lowercase ou None se não encontrar
    """
    if not MUTAGEN_AVAILABLE:
        return None

    try:
        audio = None
        try:
            audio = File(path, easy=True)
        except Exception:
            audio = None
        if audio is None and path.lower().endswith('.mp3'):
            try:
                from mutagen.easyid3 import EasyID3
                audio = EasyID3(path)
            except Exception:
                audio = None
        if audio:
            val = audio.get(tag_name)
            if val and len(val) > 0:
                return str(val[0]).lower()
    except Exception:
        pass

    return None


def set_file_rating(path: str, rating: int) -> bool:
    """
    Grava a nota (1-5) diretamente nos metadados do arquivo de áudio.
    
    MP3 -> Frame POPM (Popularimeter) - Padrão Windows/ID3.
    FLAC/OGG -> Campo RATING (1-5 ou 0-100).
    M4A -> Atributo 'rate'.
    
    Args:
        path: Caminho do arquivo
        rating: Nota de 1 a 5 (0 para remover/nenhuma)
    """
    if not MUTAGEN_AVAILABLE or not os.path.exists(path):
        return False

    if not (0 <= rating <= 5):
        return False

    try:
        # 1. Tratamento para MP3 (ID3v2) - O mais complexo e comum
        if path.lower().endswith('.mp3'):
            from mutagen.id3 import ID3, POPM
            audio = ID3(path)
            # Mapeamento do Windows para POPM (0-255)
            # 1 estrela = 1, 2 = 64, 3 = 128, 4 = 196, 5 = 255
            map_mp3 = {0: 0, 1: 1, 2: 64, 3: 128, 4: 196, 5: 255}
            val = map_mp3.get(rating, 0)
            
            # Adiciona ou atualiza o frame POPM
            # O email 'no@email' é um placeholder comum usado pelo Windows Media Player
            audio.delall('POPM')
            if val > 0:
                audio.add(POPM(email='no@email', rating=val))
            audio.save()
            return True

        # 2. Tratamento para FLAC/OGB (Vorbis Comments)
        elif path.lower().endswith(('.flac', '.ogg')):
            audio = File(path)
            if audio is None: return False
            
            # Padrão RATING costuma ser 1-5 ou 20-100 (múltiplos de 20)
            # Usaremos o padrão simples 1-5 para maior compatibilidade
            if rating > 0:
                audio['RATING'] = str(rating)
            else:
                if 'RATING' in audio: del audio['RATING']
            audio.save()
            return True

        # 3. Tratamento para M4A (MP4)
        elif path.lower().endswith(('.m4a', '.mp4')):
            from mutagen.mp4 import MP4
            audio = MP4(path)
            # M4A usa tags específicas ou campos customizados
            if rating > 0:
                # Alguns players usam tags customizadas no MP4
                if audio.tags is None: audio.add_tags()
                audio.tags['rate'] = [rating]
            else:
                if audio.tags and 'rate' in audio.tags: del audio.tags['rate']
            audio.save()
            return True

    except Exception as e:
        from src.utils.audio_utils import safe_log
        safe_log(f"[MediaUtils] Erro ao gravar rating no arquivo {os.path.basename(path)}: {e}")
        return False

    return False
