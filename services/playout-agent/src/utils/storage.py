"""
Storage - Sistema de persistência para configurações
"""

import json
import os
from pathlib import Path
from typing import Any, Dict, Optional


class Storage:
    """Gerenciador de persistência de configurações em JSON"""

    def __init__(self, app_name: str = "MediaPlayout") -> None:
        self.app_name = app_name
        self.config_dir = self._get_config_dir()
        self.config_dir.mkdir(parents=True, exist_ok=True)

    def _get_config_dir(self) -> Path:
        """Retorna diretório de configuração do app"""
        # Windows: AppData/Local/MediaPlayout
        # Linux/Mac: ~/.config/MediaPlayout
        if os.name == 'nt':
            base = Path(os.environ.get('LOCALAPPDATA', os.path.expanduser('~')))
        else:
            base = Path(os.path.expanduser('~/.config'))
        return base / self.app_name

    def save(self, filename: str, data: Dict[str, Any]) -> bool:
        """Salva dados em arquivo JSON (atômico + 1 backup por dia, P1-8)"""
        try:
            from src.utils.atomic_io import atomic_write_json, daily_backup
            filepath = self.config_dir / f"{filename}.json"
            try:
                daily_backup(str(filepath))  # yesterday's good copy before overwriting
            except OSError:
                pass
            atomic_write_json(str(filepath), data, indent=2)
            return True
        except Exception as e:
            from src.utils.audio_utils import safe_log
            safe_log(f"Erro ao salvar {filename}: {e}")
            return False

    def load(self, filename: str, default: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Carrega dados de arquivo JSON"""
        from src.utils.atomic_io import load_json_with_fallback
        filepath = self.config_dir / f"{filename}.json"
        if not filepath.exists() and not (filepath.parent / "backups").exists():
            return default or {}
        data = load_json_with_fallback(str(filepath))
        if data is None:
            print(f"Erro ao carregar {filename}: arquivo e backups ilegíveis")
            return default or {}
        return data

    def delete(self, filename: str) -> bool:
        """Remove arquivo de configuração"""
        try:
            filepath = self.config_dir / f"{filename}.json"
            if filepath.exists():
                filepath.unlink()
                return True
        except Exception as e:
            print(f"Erro ao deletar {filename}: {e}")
        return False

    def exists(self, filename: str) -> bool:
        """Verifica se arquivo existe"""
        return (self.config_dir / f"{filename}.json").exists()


# Instância global
storage = Storage()


# Funções helper para uso simplificado
def load_config(name: str) -> Dict[str, Any]:
    """Carrega configuração por nome"""
    return storage.load(name)


def save_config(name: str, data: Dict[str, Any]) -> bool:
    """Salva configuração por nome"""
    return storage.save(name, data)
