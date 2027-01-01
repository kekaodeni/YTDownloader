"""Presentation-only state and incremental models shared by the QML views."""
from __future__ import annotations

from PySide6.QtCore import QAbstractListModel, QModelIndex, QObject, Property, Qt, Signal, Slot
from PySide6.QtQml import QQmlPropertyMap


class ViewState(QObject):
    changed = Signal()

    def __init__(self, parent=None, **values):
        super().__init__(parent)
        self._state = values
        self._fields = None

    @Property(QObject, constant=True)
    def fields(self):
        """QML tracks each key separately; Python callers keep snapshot semantics."""
        if self._fields is None:
            self._fields = QQmlPropertyMap.create(self)
            self._fields.insert(self._state)
        return self._fields

    @Property('QVariantMap', notify=changed)
    def state(self):
        return dict(self._state)

    def update(self, **values):
        delta = {key: value for key, value in values.items()
                 if key not in self._state or self._state[key] != value}
        if delta:
            self._state.update(delta)
            if self._fields is not None:
                # One consistent update, including when a binding reads a second
                # key in response to a change of the first one.
                self._fields.insert(delta)
            self.changed.emit()


class RowModel(QAbstractListModel):
    ItemRole = Qt.ItemDataRole.UserRole + 1
    countChanged = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.rows: list[dict] = []

    @Property(int, notify=countChanged)
    def count(self):
        return len(self.rows)

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.rows)

    def roleNames(self):
        return {self.ItemRole: b'item'}

    @Slot(int, result='QVariantMap')
    def get(self, index):
        return dict(self.rows[index]) if 0 <= index < len(self.rows) else {}

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if index.isValid() and 0 <= index.row() < len(self.rows) and role == self.ItemRole:
            return dict(self.rows[index.row()])
        return None

    def update_at(self, index, row):
        """Publish a replacement for a row whose position is already known."""
        previous = self.rows[index]
        if previous['id'] != row['id']:
            raise ValueError('Updating a row cannot change its identity')
        if previous != row:
            self.rows[index] = row
            self.dataChanged.emit(self.index(index), self.index(index), [self.ItemRole])

    def prepend_many(self, rows):
        """A run of new identities in display order, without resetting selection."""
        if rows:
            self.beginInsertRows(QModelIndex(), 0, len(rows) - 1)
            self.rows[:0] = rows
            self.endInsertRows()
            self.countChanged.emit()

    def put(self, row, *, prepend=False):
        key = row['id']
        for index, old in enumerate(self.rows):
            if old['id'] == key:
                self.update_at(index, row)
                return index, old
        index = 0 if prepend else len(self.rows)
        self.beginInsertRows(QModelIndex(), index, index)
        self.rows.insert(index, row)
        self.endInsertRows()
        self.countChanged.emit()
        return index, None

    def move(self, current, position):
        if current == position:
            return
        destination = position if current > position else position + 1
        self.beginMoveRows(QModelIndex(), current, current, QModelIndex(), destination)
        self.rows.insert(position, self.rows.pop(current))
        self.endMoveRows()

    def remove(self, key):
        for index, row in enumerate(self.rows):
            if row['id'] == key:
                self.beginRemoveRows(QModelIndex(), index, index)
                self.rows.pop(index)
                self.endRemoveRows()
                self.countChanged.emit()
                return

    def remove_many(self, keys):
        """Remove contiguous runs back to front without resetting surviving delegates."""
        stop = len(self.rows)
        changed = False
        while stop:
            if self.rows[stop - 1]['id'] not in keys:
                stop -= 1
                continue
            start = stop - 1
            while start and self.rows[start - 1]['id'] in keys:
                start -= 1
            self.beginRemoveRows(QModelIndex(), start, stop - 1)
            del self.rows[start:stop]
            self.endRemoveRows()
            changed = True
            stop = start
        if changed:
            self.countChanged.emit()

    def replace(self, rows):
        # Keep delegate identity and selection on refresh; no reset for progress.
        valid = {row['id'] for row in rows}
        removed = {row['id'] for row in self.rows} - valid
        if removed:
            self.remove_many(removed)
        # Insert new runs in place. Initial loads, prepends and ordinary
        # refreshes stay linear without invalidating persistent selection.
        existing = {row['id'] for row in self.rows}
        position = 0
        while position < len(rows):
            row = rows[position]
            if row['id'] not in existing:
                end = position + 1
                while end < len(rows) and rows[end]['id'] not in existing:
                    end += 1
                self.beginInsertRows(QModelIndex(), position, end - 1)
                self.rows[position:position] = rows[position:end]
                self.endInsertRows()
                self.countChanged.emit()
                position = end
                continue
            if self.rows[position]['id'] != row['id']:
                current = next(i for i in range(position + 1, len(self.rows))
                               if self.rows[i]['id'] == row['id'])
                self.move(current, position)
            self.update_at(position, row)
            position += 1
