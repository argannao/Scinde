"""Modèle de liste générique (liste de dict) exposé au QML."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import Property, QAbstractListModel, QByteArray, QModelIndex, Qt, Signal


class DictListModel(QAbstractListModel):
    countChanged = Signal()

    def __init__(self, roles: list[str], parent=None):
        super().__init__(parent)
        self._roles = {Qt.UserRole + 1 + i: name for i, name in enumerate(roles)}
        self._ids = {name: rid for rid, name in self._roles.items()}
        self._items: list[dict[str, Any]] = []

    # -- API Qt ----------------------------------------------------------------
    def roleNames(self):
        return {rid: QByteArray(name.encode()) for rid, name in self._roles.items()}

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self._items)

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid() or not 0 <= index.row() < len(self._items):
            return None
        name = self._roles.get(role)
        return self._items[index.row()].get(name) if name else None

    def _count(self) -> int:
        return len(self._items)

    count = Property(int, _count, notify=countChanged)

    # -- API Python ------------------------------------------------------------
    def items(self) -> list[dict[str, Any]]:
        return self._items

    def set_items(self, items: list[dict[str, Any]]) -> None:
        self.beginResetModel()
        self._items = [dict(i) for i in items]
        self.endResetModel()
        self.countChanged.emit()

    def append(self, item: dict[str, Any]) -> None:
        self.insert(len(self._items), item)

    def insert(self, row: int, item: dict[str, Any]) -> None:
        self.beginInsertRows(QModelIndex(), row, row)
        self._items.insert(row, dict(item))
        self.endInsertRows()
        self.countChanged.emit()

    def remove(self, row: int) -> None:
        if 0 <= row < len(self._items):
            self.beginRemoveRows(QModelIndex(), row, row)
            del self._items[row]
            self.endRemoveRows()
            self.countChanged.emit()

    def find(self, key: str, value: Any) -> int:
        return next((i for i, it in enumerate(self._items) if it.get(key) == value), -1)

    def update(self, row: int, changes: dict[str, Any]) -> None:
        if not 0 <= row < len(self._items):
            return
        item = self._items[row]
        changed = [k for k, v in changes.items() if item.get(k) != v]
        if not changed:
            return
        item.update({k: changes[k] for k in changed})
        idx = self.index(row)
        self.dataChanged.emit(idx, idx, [self._ids[k] for k in changed if k in self._ids])
