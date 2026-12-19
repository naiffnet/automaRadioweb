"""
═══════════════════════════════════════════════════════════════════════════════
                    CACHE MANAGER - Gerenciador de Cache TTS
═══════════════════════════════════════════════════════════════════════════════

Gerencia o cache de arquivos de áudio TTS para evitar regeneração.
"""

import hashlib
import json
import time
from pathlib import Path
from typing import Dict, Optional


class CacheManager:
    """
    Gerenciador de cache para arquivos de áudio TTS.
    
    Estrutura do cache:
    cache/tts/
    ├── songs/          # Narrações de músicas
    ├── news/           # Notícias geradas
    ├── weather/        # Previsões do tempo
    ├── custom/         # Vinhetas personalizadas
    └── index.json      # Índice de cache
    """

    def __init__(self, cache_dir: str = "data/cache/tts"):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)

        # Subdiretórios
        self.dirs = {
            'songs': self.cache_dir / 'songs',
            'news': self.cache_dir / 'news',
            'news_manual': self.cache_dir / 'news', # Map as 'news' but keep key
            'weather': self.cache_dir / 'weather',
            'custom': self.cache_dir / 'custom',
        }
        for d in self.dirs.values():
            d.mkdir(exist_ok=True)

        # Índice de cache
        self.index_path = self.cache_dir / 'index.json'
        self.index: Dict[str, dict] = self._load_index()

        print(f"[CacheManager] Inicializado em: {self.cache_dir}")
        print(f"[CacheManager] {len(self.index)} itens em cache")

    def _load_index(self) -> dict:
        """Carrega o índice de cache do disco"""
        if self.index_path.exists():
            try:
                with open(self.index_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                return {}
        return {}

    def _save_index(self) -> None:
        """Salva o índice de cache no disco"""
        with open(self.index_path, 'w', encoding='utf-8') as f:
            json.dump(self.index, f, indent=2, ensure_ascii=False)

    def _generate_key(self, text: str, voice: str) -> str:
        """Gera uma chave única para o cache"""
        content = f"{voice}:{text}"
        return hashlib.md5(content.encode()).hexdigest()

    def get(self, text: str, voice: str, category: str = 'custom') -> Optional[str]:
        """
        Busca um arquivo de áudio no cache.
        
        Args:
            text: Texto que foi sintetizado
            voice: ID da voz usada
            category: Categoria do cache (songs, news, weather, custom)
            
        Returns:
            Caminho do arquivo se existir, None caso contrário
        """
        key = self._generate_key(text, voice)

        if key in self.index:
            cache_entry = self.index[key]
            file_path = Path(cache_entry['path'])

            if file_path.exists():
                # Atualiza último acesso
                self.index[key]['last_access'] = time.time()
                self._save_index()
                return str(file_path)
            else:
                # Arquivo não existe mais, remove do índice
                del self.index[key]
                self._save_index()

        return None

    def save(self, text: str, voice: str, audio_path: str, category: str = 'custom') -> str:
        """
        Salva um arquivo de áudio no cache.
        
        Args:
            text: Texto sintetizado
            voice: ID da voz usada
            audio_path: Caminho do arquivo de áudio gerado
            category: Categoria do cache
            
        Returns:
            Caminho final do arquivo no cache
        """
        key = self._generate_key(text, voice)

        # Define caminho no cache
        category_dir = self.dirs.get(category, self.dirs['custom'])
        extension = Path(audio_path).suffix or '.wav'
        cache_path = category_dir / f"{key}{extension}"

        # Move ou copia o arquivo
        if Path(audio_path).exists():
            import shutil
            shutil.copy2(audio_path, cache_path)

        # Atualiza índice
        self.index[key] = {
            'text': text[:100] + '...' if len(text) > 100 else text,
            'voice': voice,
            'category': category,
            'path': str(cache_path),
            'created': time.time(),
            'last_access': time.time(),
        }
        self._save_index()

        print(f"[CacheManager] Salvo: {key[:8]}... ({category})")
        return str(cache_path)

    def exists(self, text: str, voice: str) -> bool:
        """Verifica se um texto já está em cache"""
        return self.get(text, voice) is not None

    def clear_category(self, category: str) -> int:
        """Limpa todos os arquivos de uma categoria"""
        count = 0
        category_dir = self.dirs.get(category)

        if category_dir and category_dir.exists():
            for f in category_dir.iterdir():
                if f.is_file() and f.suffix in ['.wav', '.mp3']:
                    f.unlink()
                    count += 1

        # Remove do índice
        keys_to_remove = [k for k, v in self.index.items() if v.get('category') == category]
        for k in keys_to_remove:
            del self.index[k]
        self._save_index()

        print(f"[CacheManager] Limpo {count} arquivos de '{category}'")
        return count

    def clear_all(self) -> int:
        """Limpa todo o cache"""
        total = 0
        for category in self.dirs:
            total += self.clear_category(category)
        return total

    def get_stats(self) -> dict:
        """Retorna estatísticas do cache"""
        stats = {
            'total_items': len(self.index),
            'by_category': {},
            'total_size_mb': 0,
        }

        for category, category_dir in self.dirs.items():
            files = list(category_dir.glob('*.wav')) + list(category_dir.glob('*.mp3'))
            size = sum(f.stat().st_size for f in files)
            stats['by_category'][category] = {
                'count': len(files),
                'size_mb': round(size / (1024 * 1024), 2)
            }
            stats['total_size_mb'] += stats['by_category'][category]['size_mb']

        return stats
