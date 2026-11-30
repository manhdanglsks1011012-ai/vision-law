"""A compact folder selector with an expandable hierarchy."""
from pathlib import PurePosixPath

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QComboBox, QDialog, QDialogButtonBox, QHeaderView, QLabel,
    QTreeWidget, QTreeWidgetItem, QVBoxLayout,
)

from note_sort import natural_key


class FolderCombo(QComboBox):
    def showPopup(self):
        dialog = QDialog(self)
        dialog.setWindowTitle('Chọn thư mục')
        layout = QVBoxLayout(dialog)
        tree = QTreeWidget()
        tree.setHeaderHidden(True)
        tree.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        tree.header().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        tree.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        tree.setIndentation(20)
        tree.setUniformRowHeights(True)
        tree.setStyleSheet('QTreeWidget::item { padding: 6px 4px; }')
        layout.addWidget(tree, 1)
        full_path = QLabel()
        full_path.setWordWrap(True)
        full_path.setMinimumWidth(0)
        full_path.setTextFormat(Qt.TextFormat.PlainText)
        full_path.setSizePolicy(
            full_path.sizePolicy().Policy.Ignored, full_path.sizePolicy().Policy.Preferred
        )
        layout.addWidget(full_path)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText('Chọn thư mục')
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText('Hủy')
        layout.addWidget(buttons)

        nodes = {}
        current = None
        for index in range(min(2, self.count())):
            item = QTreeWidgetItem(tree, [self.itemText(index)])
            item.setData(0, Qt.ItemDataRole.UserRole, index)
            if index == self.currentIndex():
                current = item
        indices = {self.itemData(index): index for index in range(2, self.count())}
        for path in sorted(indices, key=natural_key):
            prefix = ''
            parent = tree.invisibleRootItem()
            for part in PurePosixPath(path).parts:
                prefix = str(PurePosixPath(prefix) / part)
                if prefix not in nodes:
                    item = QTreeWidgetItem(parent, [part])
                    item.setToolTip(0, prefix)
                    nodes[prefix] = item
                parent = nodes[prefix]
            parent.setData(0, Qt.ItemDataRole.UserRole, indices[path])
            if indices[path] == self.currentIndex():
                current = parent

        def show_path(item, previous=None):
            index = item.data(0, Qt.ItemDataRole.UserRole) if item else None
            buttons.button(QDialogButtonBox.StandardButton.Ok).setEnabled(index is not None)
            full_path.setText(
                (self.itemData(index) or self.itemText(index)) if index is not None else ''
            )

        def choose():
            item = tree.currentItem()
            index = item.data(0, Qt.ItemDataRole.UserRole) if item else None
            if index is not None:
                self.setCurrentIndex(index)
                dialog.accept()

        tree.currentItemChanged.connect(show_path)
        tree.itemDoubleClicked.connect(lambda *_: choose())
        buttons.accepted.connect(choose)
        buttons.rejected.connect(dialog.reject)
        if current:
            ancestor = current.parent()
            while ancestor:
                ancestor.setExpanded(True)
                ancestor = ancestor.parent()
            tree.setCurrentItem(current)
            tree.scrollToItem(current)
        show_path(current)
        screen = self.screen().availableGeometry()
        dialog.resize(min(700, screen.width() - 40), min(520, screen.height() - 60))
        dialog.exec()
        dialog.deleteLater()
