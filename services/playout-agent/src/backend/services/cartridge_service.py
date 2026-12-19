"""
═══════════════════════════════════════════════════════════════════════════════
                    CARTRIDGE SERVICE - Serviço de Cartucheira (P2-7)
═══════════════════════════════════════════════════════════════════════════════

Gerencia os slots da cartucheira (múltiplas páginas × 12 slots, F1-F12),
desacoplado do Backend. Persiste configurações em JSON (escrita atômica)
com retrocompatibilidade para o formato legado de página única.
"""

import json
import os
from typing import Any, Dict, List, Optional

from PyQt6.QtCore import QObject, pyqtSignal

from src.utils.atomic_io import atomic_write_json

SLOTS_PER_PAGE = 12
DEFAULT_PAGE_COUNT = 5


def _empty_page() -> List[Dict[str, str]]:
    return [{"path": "", "name": "", "color": "#cc0000"} for _ in range(SLOTS_PER_PAGE)]


class CartridgeService(QObject):
    """Serviço responsável pelos slots e páginas da cartucheira."""

    changed = pyqtSignal()
    pageChanged = pyqtSignal(int)

    def __init__(
        self,
        data_path: str = "data/cartridge.json",
        page_count: int = DEFAULT_PAGE_COUNT,
        parent: Optional[QObject] = None,
    ) -> None:
        super().__init__(parent)
        self._data_path = data_path
        self._page_count = max(1, int(page_count))
        self._current_page = 0
        self._pages: List[List[Dict[str, str]]] = [_empty_page() for _ in range(self._page_count)]
        self._page_names: List[str] = [f"Página {i + 1}" for i in range(self._page_count)]
        self._load()

    def set_data_path(self, new_path: str):
        """Altera o arquivo de dados e recarrega os slots."""
        print(f"[CartridgeService] Mudando base de dados para: {new_path}")
        self._data_path = new_path
        self._current_page = 0
        self._pages = [_empty_page() for _ in range(self._page_count)]
        self._page_names = [f"Página {i + 1}" for i in range(self._page_count)]
        self._load()
        self.changed.emit()

    # ── Páginas ───────────────────────────────────────────
    @property
    def current_page(self) -> int:
        return self._current_page

    @property
    def page_count(self) -> int:
        return self._page_count

    @property
    def page_names(self) -> List[str]:
        return list(self._page_names)

    def set_page(self, page: int) -> bool:
        if 0 <= page < self._page_count:
            if page != self._current_page:
                self._current_page = page
                self._save()
                self.pageChanged.emit(page)
                self.changed.emit()
            return True
        return False

    def set_page_name(self, page: int, name: str) -> None:
        if 0 <= page < self._page_count and name:
            self._page_names[page] = str(name)
            self._save()
            self.changed.emit()

    # ── Persistência ──────────────────────────────────────
    def _load(self) -> None:
        """Carrega páginas/slots salvos do JSON (com migração do formato legado)."""
        try:
            if os.path.exists(self._data_path):
                with open(self._data_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if "pages" in data and isinstance(data["pages"], list):
                    raw_pages = data["pages"]
                    for p_idx in range(min(len(raw_pages), self._page_count)):
                        page_slots = raw_pages[p_idx]
                        if isinstance(page_slots, list):
                            for i, s in enumerate(page_slots[:SLOTS_PER_PAGE]):
                                if isinstance(s, dict):
                                    self._pages[p_idx][i] = {
                                        "path": s.get("path", ""),
                                        "name": s.get("name", ""),
                                        "color": s.get("color", "#cc0000"),
                                    }
                    names = data.get("page_names")
                    if isinstance(names, list):
                        for i in range(min(len(names), self._page_count)):
                            if names[i]:
                                self._page_names[i] = str(names[i])
                    cur = int(data.get("current_page", 0))
                    if 0 <= cur < self._page_count:
                        self._current_page = cur
                elif "slots" in data and isinstance(data["slots"], list):
                    # Retrocompatibilidade com formato antigo (1 página)
                    for i, s in enumerate(data["slots"][:SLOTS_PER_PAGE]):
                        if isinstance(s, dict):
                            self._pages[0][i] = {
                                "path": s.get("path", ""),
                                "name": s.get("name", ""),
                                "color": s.get("color", "#cc0000"),
                            }
                loaded = sum(1 for p in self._pages for s in p if s["path"])
                print(f"[CartridgeService] {loaded} slots carregados em {self._page_count} páginas.")
        except Exception as e:
            print(f"[CartridgeService] Erro ao carregar: {e}")

    def _save(self) -> None:
        """Salva páginas e slots em JSON de forma atômica."""
        try:
            data = {
                "current_page": self._current_page,
                "page_names": self._page_names,
                "pages": self._pages,
                # Mantém chave 'slots' espelhando a página 0 para leitores legados
                "slots": self._pages[0],
            }
            atomic_write_json(self._data_path, data)
        except Exception as e:
            print(f"[CartridgeService] Erro ao salvar: {e}")

    # ── Propriedades ──────────────────────────────────────
    @property
    def names(self) -> List[str]:
        """Retorna a lista de nomes dos slots da página atual."""
        return [s["name"] for s in self._pages[self._current_page]]

    def get_slots_info(self, page: Optional[int] = None) -> List[Dict[str, Any]]:
        """Retorna informações completas dos slots da página solicitada (ou atual)."""
        p = self._current_page if page is None else max(0, min(self._page_count - 1, page))
        slots = self._pages[p]
        return [
            {
                "slotIndex": i,
                "page": p,
                "slotName": slots[i]["name"],
                "slotColor": slots[i]["color"],
                "slotKey": f"F{i + 1}",
                "path": slots[i]["path"],
            }
            for i in range(SLOTS_PER_PAGE)
        ]

    def get_all_paths(self) -> List[str]:
        """Retorna todos os caminhos carregados em todas as páginas."""
        return [s["path"] for p in self._pages for s in p if s["path"]]

    # ── Operações ─────────────────────────────────────────
    def load(self, index: int, path: str, page: Optional[int] = None) -> None:
        """Carrega um arquivo em um slot específico."""
        p = self._current_page if page is None else page
        if 0 <= p < self._page_count and 0 <= index < SLOTS_PER_PAGE:
            if path.startswith("file:///"):
                path = path[8:]
            self._pages[p][index]["path"] = path
            self._pages[p][index]["name"] = os.path.basename(path)
            self._save()
            self.changed.emit()

    def get_path(self, index: int, page: Optional[int] = None) -> str:
        """Retorna o caminho do arquivo em um slot."""
        p = self._current_page if page is None else page
        if 0 <= p < self._page_count and 0 <= index < SLOTS_PER_PAGE:
            return self._pages[p][index]["path"]
        return ""

    def clear(self, index: int, page: Optional[int] = None) -> None:
        """Limpa o conteúdo de um slot."""
        p = self._current_page if page is None else page
        if 0 <= p < self._page_count and 0 <= index < SLOTS_PER_PAGE:
            self._pages[p][index] = {"path": "", "name": "", "color": "#cc0000"}
            self._save()
            self.changed.emit()

    def set_color(self, index: int, color: str, page: Optional[int] = None) -> None:
        """Define uma cor customizada (HEX) para o slot."""
        p = self._current_page if page is None else page
        if 0 <= p < self._page_count and 0 <= index < SLOTS_PER_PAGE:
            self._pages[p][index]["color"] = color
            self._save()
            self.changed.emit()

    def get_color(self, index: int, page: Optional[int] = None) -> str:
        """Retorna a cor configurada para o slot."""
        p = self._current_page if page is None else page
        if 0 <= p < self._page_count and 0 <= index < SLOTS_PER_PAGE:
            return self._pages[p][index]["color"]
        return "#cc0000"
