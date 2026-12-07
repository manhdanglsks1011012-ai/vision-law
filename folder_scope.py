"""Compact folder filter with a searchable tree."""
from pathlib import PurePosixPath

from PyQt6.QtCore import QPoint, Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QDialog, QHeaderView, QLineEdit, QPushButton, QSizePolicy, QTreeWidget, QTreeWidgetItem, QVBoxLayout,
)

from icons import icon
from note_sort import natural_key


SCOPE_LABELS = {
    'all': 'Mọi thư mục',
    'locked': 'Tất cả thư mục khóa',
    'unlocked': 'Tất cả thư mục không khóa',
}


class FolderScope(QPushButton):
    scopeChanged = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.paths = {}
        self.scopes = ()
        self.mode = 'all'
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self.setStyleSheet('text-align:left; padding:5px 8px;')
        self.setIcon(icon('folder'))
        self.clicked.connect(self.choose)
        self.update_label()

    def set_folders(self, paths, scopes, mode='all'):
        self.paths = paths
        self.set_scopes(scopes, mode)

    def set_scopes(self, paths, mode='all'):
        scopes = tuple(sorted({path for path in paths if path in self.paths}, key=natural_key))
        mode = 'custom' if scopes else mode if mode in SCOPE_LABELS else 'all'
        changed = (self.scopes, self.mode) != (scopes, mode)
        self.scopes, self.mode = scopes, mode
        self.update_label()
        if changed:
            self.scopeChanged.emit()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.update_label()

    def update_label(self):
        if len(self.scopes) == 1:
            title = PurePosixPath(self.scopes[0]).name
        elif self.scopes:
            title = f'{len(self.scopes)} thư mục'
        else:
            title = SCOPE_LABELS[self.mode]
        text = self.fontMetrics().elidedText(title, Qt.TextElideMode.ElideRight, max(40, self.width() - 62))
        self.setText(text + '  ▾')
        self.setToolTip('\n'.join(self.scopes) or 'Chọn thư mục để giới hạn phạm vi tìm kiếm')
        self.setAccessibleName(title)

    def choose(self):
        popup = FolderScopePopup(self)
        area = self.screen().availableGeometry()
        popup.resize(min(420, area.width()), min(340, area.height()))
        point = self.mapToGlobal(QPoint(0, self.height() + 4))
        x = min(max(point.x(), area.left()), area.right() - popup.width() + 1)
        y = point.y()
        if y + popup.height() > area.bottom() + 1:
            y = max(area.top(), self.mapToGlobal(QPoint()).y() - popup.height() - 4)
        popup.move(x, y)
        try:
            popup.exec()
        finally:
            popup.deleteLater()


class FolderScopePopup(QDialog):
    def __init__(self, button):
        super().__init__(button, Qt.WindowType.Popup)
        self.button = button
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        self.search = QLineEdit()
        self.search.setPlaceholderText('Tìm thư mục…')
        self.search.setClearButtonEnabled(True)
        layout.addWidget(self.search)
        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.header().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tree.setTextElideMode(Qt.TextElideMode.ElideRight)
        self.tree.setUniformRowHeights(True)
        self.tree.setExpandsOnDoubleClick(False)
        layout.addWidget(self.tree)

        self.presets = {}
        for mode, title in SCOPE_LABELS.items():
            row = QTreeWidgetItem(self.tree, [title])
            row.setCheckState(0, Qt.CheckState.Checked if button.mode == mode else Qt.CheckState.Unchecked)
            row.setIcon(0, icon('lock' if mode == 'locked' else 'folder'))
            self.presets[mode] = row
        self.rows = {}
        for path in sorted(button.paths, key=lambda path: tuple(natural_key(part) for part in PurePosixPath(path).parts)):
            folder = PurePosixPath(path)
            parent = self.rows.get(folder.parent.as_posix(), self.tree.invisibleRootItem())
            row = QTreeWidgetItem(parent, [folder.name])
            row.setToolTip(0, path)
            row.setIcon(0, icon('lock' if button.paths[path] else 'folder'))
            row.setCheckState(0, Qt.CheckState.Checked if path in button.scopes else Qt.CheckState.Unchecked)
            self.rows[path] = row
        self.tree.itemChanged.connect(self.apply_checked_scope)
        self.filter_folders('')
        self.search.textChanged.connect(self.filter_folders)
        self.search.setFocus()

    def filter_folders(self, text):
        query = text.strip().casefold()
        matches = [path for path in self.rows if query in path.casefold()]
        visible = set(matches)
        # Keep the parent chain visible for each match.
        for path in matches:
            visible.update(str(parent) for parent in PurePosixPath(path).parents)
        opened = {str(parent) for path, row in self.rows.items() if row.checkState(0) == Qt.CheckState.Checked
                  for parent in PurePosixPath(path).parents}
        for path, row in self.rows.items():
            row.setHidden(path not in visible)
            row.setExpanded((bool(query) and path in visible) or path in opened)
        for row in self.presets.values():
            row.setHidden(bool(query))
        first = next((self.rows[path] for path in matches if query or
                      self.rows[path].checkState(0) == Qt.CheckState.Checked), None)
        self.tree.setCurrentItem(first or (None if query else self.presets.get(self.button.mode, self.presets['all'])))

    def apply_checked_scope(self, changed, column):
        mode = next((key for key, row in self.presets.items() if row is changed), None)
        checked = Qt.CheckState.Checked
        blocked = self.tree.blockSignals(True)
        try:
            if mode and changed.checkState(0) == checked:
                for item in self.rows.values():
                    item.setCheckState(0, Qt.CheckState.Unchecked)
            else:
                mode = self.button.mode if mode else 'all'
            paths = [path for path, item in self.rows.items() if item.checkState(0) == checked]
            self.button.set_scopes(paths, mode)
            for key, row in self.presets.items():
                row.setCheckState(0, checked if key == self.button.mode else Qt.CheckState.Unchecked)
        finally:
            self.tree.blockSignals(blocked)
