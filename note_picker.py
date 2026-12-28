"""Choose vault notes using searchable titles, folder scope and explicit checks."""
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QAbstractItemView, QCheckBox, QComboBox, QDialog, QDialogButtonBox,
    QHeaderView, QHBoxLayout, QLabel, QLineEdit, QPushButton, QSizePolicy,
    QTreeWidget, QTreeWidgetItem, QVBoxLayout,
)

from card_visuals import details
from icons import icon
from note_sort import natural_key
from folder_picker import FolderCombo


class PickerItem(QTreeWidgetItem):
    def __lt__(self, other):
        tree = self.treeWidget()
        column = tree.sortColumn() if tree else 0
        return natural_key(self.text(column)) < natural_key(other.text(column))


class NotePicker(QDialog):
    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.board_to_insert=None
        self.board_card_to_insert=None
        self.setWindowTitle('Thêm ghi chú / thư mục / bảng')
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        help_text = QLabel(
            'Chọn thư mục và tích ghi chú cần thêm. Để chèn toàn bộ sơ đồ khác, chọn “Chèn bảng khác…”.'
        )
        help_text.setWordWrap(True)
        layout.addWidget(help_text)
        self.search = QLineEdit()
        self.search.setPlaceholderText('Tìm tiêu đề, tên tệp hoặc đường dẫn…')
        self.search.setClearButtonEnabled(True)
        layout.addWidget(self.search)

        row = QHBoxLayout()
        row.addWidget(QLabel('Thư mục'))
        self.folder = FolderCombo()
        # Long legal folder paths must not become the dialog's minimum width.
        self.folder.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.folder.setMinimumContentsLength(16)
        self.folder.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self.folder.setMinimumWidth(100)
        self.populate_folders()
        row.addWidget(self.folder, 1)
        self.recursive = QCheckBox('Gồm thư mục con')
        self.recursive.setChecked(True)
        row.addWidget(self.recursive)
        layout.addLayout(row)
        self.exclude_existing = QCheckBox('Chỉ hiện ghi chú chưa có trên bảng')
        layout.addWidget(self.exclude_existing)

        self.listing = QTreeWidget()
        self.listing.setHeaderLabels(['Ghi chú', 'Thư mục', 'Trạng thái'])
        self.listing.setRootIsDecorated(False)
        self.listing.setAlternatingRowColors(True)
        self.listing.setStyleSheet(
            'QTreeWidget { alternate-background-color:#29272e; color:#dedbe5; }'
        )
        self.listing.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.listing.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        self.listing.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.listing.header().setStretchLastSection(False)
        self.listing.setColumnWidth(1, 210)
        self.listing.setColumnWidth(2, 120)
        self.populate()
        self.listing.setSortingEnabled(True)
        self.listing.sortItems(0, Qt.SortOrder.AscendingOrder)
        layout.addWidget(self.listing, 1)
        self.empty = QLabel('Không có ghi chú phù hợp. Hãy đổi bộ lọc.')
        layout.addWidget(self.empty)

        actions = QHBoxLayout()
        self.insert_board_button=QPushButton('Chèn sơ đồ bảng…')
        card_button=QPushButton('Thêm thẻ bảng…')
        card_button.clicked.connect(lambda:self.choose_board(as_card=True));actions.addWidget(card_button)
        self.insert_board_button.clicked.connect(lambda:self.choose_board());actions.addWidget(self.insert_board_button)
        for label, callback in (
            ('Chọn tất cả kết quả', self.select_visible),
            ('Bỏ chọn', self.clear_checks),
            ('Tích các dòng đang chọn', self.check_highlighted),
        ):
            button = QPushButton(label)
            button.clicked.connect(callback)
            actions.addWidget(button)
        actions.addStretch()
        layout.addLayout(actions)
        self.count = QLabel()
        layout.addWidget(self.count)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText('Hủy')
        self.add_button = buttons.addButton(
            'Thêm vào bảng', QDialogButtonBox.ButtonRole.AcceptRole
        )
        self.add_button.setObjectName('primary')
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self.search.textChanged.connect(self.apply_filters)
        self.folder.currentIndexChanged.connect(self.apply_filters)
        self.recursive.toggled.connect(self.apply_filters)
        self.exclude_existing.toggled.connect(self.apply_filters)
        self.listing.itemChanged.connect(self.update_count)
        self.apply_filters()
        available = self.screen().availableGeometry()
        self.resize(min(900, available.width() - 40), min(620, available.height() - 60))

    def choose_board(self, *, as_card=False):
        from board_insert import BoardInsertPicker
        picker=BoardInsertPicker(self.window, as_card=True) if as_card else BoardInsertPicker(self.window)
        try:
            if picker.exec()==QDialog.DialogCode.Accepted:
                if as_card:self.board_card_to_insert=picker.selected_id()
                else:self.board_to_insert=picker.selected_id()
                self.accept()
        finally:picker.deleteLater()

    def populate_folders(self):
        self.folder.clear()
        self.folder.addItem('Toàn bộ vault', None)
        self.folder.addItem('Gốc vault', '')
        for name in self.window.vault.folders():
            if self.window.vault.is_locked(name):continue
            self.folder.addItem(Path(name).name, name)
            self.folder.setItemData(self.folder.count() - 1, name, Qt.ItemDataRole.ToolTipRole)

    def populate(self):
        self.rows = {}
        self.index = {}
        for name in self.window.names:
            if self.window.vault.is_locked(name):continue
            text, _ = self.window.vault.read(name)
            title, _ = details(text, name)
            doc = self.window.documents.get(name)
            if doc:
                title = doc.title_field.text()
            parent = Path(name).parent.as_posix()
            parent = '' if parent == '.' else parent
            present = name in self.window.board.cards
            item = PickerItem([
                title, parent or 'Gốc vault', 'Đã có trên bảng' if present else 'Chưa thêm'
            ])
            item.setData(0, Qt.ItemDataRole.UserRole, name)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(0, Qt.CheckState.Unchecked)
            item.setIcon(0, icon('note'))
            for col in range(3):
                item.setToolTip(col, name)
            self.listing.addTopLevelItem(item)
            self.rows[name] = item
            self.index[name] = (title, parent, present)

    def refresh_names(self, mapped):
        chosen = {mapped(name) for name in self.selected_names()}
        scope = self.folder.currentData()
        blocked = self.listing.blockSignals(True)
        self.listing.clear()
        self.populate()
        self.listing.blockSignals(blocked)
        blocked = self.folder.blockSignals(True)
        self.populate_folders()
        if scope is not None:
            self.folder.setCurrentIndex(max(0, self.folder.findData(mapped(scope))))
        self.folder.blockSignals(blocked)
        self.apply_filters()
        for name in chosen:
            if name in self.rows and not self.rows[name].isHidden():
                self.rows[name].setCheckState(0, Qt.CheckState.Checked)
        self.update_count()

    def apply_filters(self, *_):
        query = self.search.text().strip().casefold()
        scope = self.folder.currentData()
        recursive = self.recursive.isChecked()
        self.recursive.setEnabled(scope is not None)
        self.folder.setToolTip(scope or self.folder.currentText())
        blocked = self.listing.blockSignals(True)
        for name, item in self.rows.items():
            title, parent, present = self.index[name]
            in_scope = (
                scope is None or parent == scope
                or (recursive and (not scope or parent.startswith(scope + '/')))
            )
            visible = (
                in_scope and query in (title + ' ' + name).casefold()
                and not (self.exclude_existing.isChecked() and present)
            )
            if not visible:
                item.setSelected(False)
                item.setCheckState(0, Qt.CheckState.Unchecked)
            item.setHidden(not visible)
        self.listing.blockSignals(blocked)
        self.update_count()

    def selected_names(self):
        return [
            item.data(0, Qt.ItemDataRole.UserRole)
            for item in self.rows.values()
            if not item.isHidden() and item.checkState(0) == Qt.CheckState.Checked
        ]

    def set_checks(self, items, state):
        blocked = self.listing.blockSignals(True)
        for item in items:
            item.setCheckState(0, state)
        self.listing.blockSignals(blocked)
        self.update_count()

    def select_visible(self):
        self.set_checks(
            [item for item in self.rows.values() if not item.isHidden()],
            Qt.CheckState.Checked,
        )

    def clear_checks(self):
        self.set_checks(self.rows.values(), Qt.CheckState.Unchecked)
        self.listing.clearSelection()

    def check_highlighted(self):
        self.set_checks(
            [item for item in self.listing.selectedItems() if not item.isHidden()],
            Qt.CheckState.Checked,
        )

    def update_count(self, *_):
        visible = sum(not item.isHidden() for item in self.rows.values())
        selected = len(self.selected_names())
        self.count.setText(f'{selected} đã tích / {visible} kết quả')
        self.empty.setVisible(visible == 0)
        self.add_button.setEnabled(selected > 0)
        self.add_button.setText(f'Thêm {selected} ghi chú' if selected else 'Thêm vào bảng')
