"""
═══════════════════════════════════════════════════════════════════════════════
                    PLAYLIST MODEL - Modelo QML Tipado
═══════════════════════════════════════════════════════════════════════════════

Modelo de alta performance para a Playlist, herdando de QAbstractListModel.
"""

from typing import Any, Dict, List, Optional

from PyQt6.QtCore import QAbstractListModel, QModelIndex, Qt, pyqtSlot


class PlaylistModel(QAbstractListModel):
    """Modelo de dados para integração eficiente com QML ListView"""

    # Roles para acesso no QML
    TitleRole = Qt.ItemDataRole.UserRole + 1
    ArtistRole = Qt.ItemDataRole.UserRole + 2
    DurationRole = Qt.ItemDataRole.UserRole + 3
    PathRole = Qt.ItemDataRole.UserRole + 4
    StartTimeRole = Qt.ItemDataRole.UserRole + 5
    EndTimeRole = Qt.ItemDataRole.UserRole + 6
    CoverPathRole = Qt.ItemDataRole.UserRole + 7
    LoudnessRole = Qt.ItemDataRole.UserRole + 8
    IsRandomRole = Qt.ItemDataRole.UserRole + 9
    IsCurrentRole = Qt.ItemDataRole.UserRole + 10
    IsAiTaskRole = Qt.ItemDataRole.UserRole + 11
    RatingRole = Qt.ItemDataRole.UserRole + 12
    IsRankingRole = Qt.ItemDataRole.UserRole + 13
    CategoryRole = Qt.ItemDataRole.UserRole + 14
    FixedTimeRole = Qt.ItemDataRole.UserRole + 15  # P3-2: 'HH:MM:SS' or ''
    TimingModeRole = Qt.ItemDataRole.UserRole + 16  # P3-2: 'hard' | 'soft' | ''
    PreviewTextRole = Qt.ItemDataRole.UserRole + 17  # roteiro das tarefas de IA

    def __init__(self, parent: Optional[Any] = None) -> None:
        super().__init__(parent)
        self._items: List[Dict[str, Any]] = []
        self._current_index: int = -1

    def set_items(self, items: List[Dict[str, Any]], current_index: int = -1) -> None:
        """Atualiza a lista completa de itens"""
        self.beginResetModel()
        self._items = items
        self._current_index = current_index
        self.endResetModel()

    def update_current_index(self, index: int) -> None:
        """Atualiza o índice atual sem resetar todo o modelo"""
        old_idx = self._current_index
        self._current_index = index

        # Notifica mudanças APENAS nos itens afetados
        if 0 <= old_idx < len(self._items):
            self.dataChanged.emit(self.index(old_idx), self.index(old_idx), [self.IsCurrentRole])
        if 0 <= index < len(self._items):
            self.dataChanged.emit(self.index(index), self.index(index), [self.IsCurrentRole])

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return len(self._items)

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        if not index.isValid() or not (0 <= index.row() < len(self._items)):
            return None

        item = self._items[index.row()]

        if role == self.TitleRole: return item.get('title', "")
        if role == self.ArtistRole: return item.get('artist', "")
        if role == self.DurationRole: return item.get('duration', "")
        if role == self.PathRole: return item.get('path', "")
        if role == self.StartTimeRole: return item.get('startTime', "")
        if role == self.EndTimeRole: return item.get('endTime', "")
        if role == self.CoverPathRole: return item.get('coverPath', "")
        if role == self.LoudnessRole: return item.get('loudness', 0.0)
        if role == self.IsRandomRole: return item.get('isRandom', False)
        if role == self.IsCurrentRole: return index.row() == self._current_index
        if role == self.IsAiTaskRole: return item.get('isAiTask', False)
        if role == self.RatingRole: return item.get('rating', 0)
        if role == self.IsRankingRole: return item.get('isRanking', False)
        if role == self.CategoryRole: return item.get('category', "musica")
        if role == self.FixedTimeRole: return item.get('fixedTime', "")
        if role == self.TimingModeRole: return item.get('timingMode', "")
        if role == self.PreviewTextRole: return item.get('previewText', "")

        return None

    def roleNames(self) -> Dict[int, bytes]:
        return {
            self.TitleRole: b"title",
            self.ArtistRole: b"artist",
            self.DurationRole: b"duration",
            self.PathRole: b"path",
            self.StartTimeRole: b"startTime",
            self.EndTimeRole: b"endTime",
            self.CoverPathRole: b"coverPath",
            self.LoudnessRole: b"loudness",
            self.IsRandomRole: b"isRandom",
            self.IsCurrentRole: b"isCurrent",
            self.IsAiTaskRole: b"isAiTask",
            self.RatingRole: b"rating",
            self.IsRankingRole: b"isRanking",
            self.CategoryRole: b"category",
            self.FixedTimeRole: b"fixedTime",
            self.TimingModeRole: b"timingMode",
            self.PreviewTextRole: b"previewText"
        }

    @pyqtSlot(int, result='QVariant')
    def get(self, row: int) -> Dict[str, Any]:
        """Permite acessar dados de uma linha via JS no QML"""
        if 0 <= row < len(self._items):
            return self._items[row]
        return {}
