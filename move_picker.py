"""Explicit folder destinations; no explorer hover or drag mutations."""
from pathlib import Path
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QDialog,QVBoxLayout,QLabel,QLineEdit,QTreeWidget,QTreeWidgetItem,QDialogButtonBox
from icons import icon
from note_sort import natural_key

class MovePicker(QDialog):
    def __init__(self,window,source):
        super().__init__(window);self.window=window;self.sources=[source] if isinstance(source,str) else list(source);source=self.sources[0];self.source=source
        self.setWindowTitle('Di chuyển đến thư mục');self.resize(600,520)
        layout=QVBoxLayout(self);layout.setContentsMargins(18,18,18,18);layout.setSpacing(12)
        title=QLabel('Di chuyển “'+Path(source).name+'”' if len(self.sources)==1 else f'Di chuyển {len(self.sources)} ghi chú');title.setWordWrap(True);layout.addWidget(title)
        self.search=QLineEdit();self.search.setPlaceholderText('Tìm thư mục…');self.search.setClearButtonEnabled(True);layout.addWidget(self.search)
        self.tree=QTreeWidget();self.tree.setHeaderHidden(True);self.tree.setIndentation(22);layout.addWidget(self.tree,1)
        self.items={};root=QTreeWidgetItem(self.tree,['Gốc vault']);root.setData(0,Qt.ItemDataRole.UserRole,'');root.setIcon(0,icon('folder'));self.items['']=root
        for folder in sorted(window.vault.folders(),key=natural_key):
            if window.vault.is_locked(folder) or folder==source or folder.startswith(source+'/'):continue
            parent=str(Path(folder).parent);parent='' if parent=='.' else parent
            item=QTreeWidgetItem(self.items.get(parent,root),[Path(folder).name]);item.setData(0,Qt.ItemDataRole.UserRole,folder);item.setIcon(0,icon('folder'));item.setToolTip(0,folder);self.items[folder]=item
        self.destination=QLabel();self.destination.setWordWrap(True);self.destination.setStyleSheet('color:#aaa4b2;');layout.addWidget(self.destination)
        self.buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel|QDialogButtonBox.StandardButton.Ok)
        self.confirm=self.buttons.button(QDialogButtonBox.StandardButton.Ok);self.confirm.setText('Di chuyển');self.buttons.button(QDialogButtonBox.StandardButton.Cancel).setText('Hủy')
        self.buttons.accepted.connect(self.accept);self.buttons.rejected.connect(self.reject);layout.addWidget(self.buttons)
        self.tree.currentItemChanged.connect(self.update_destination);self.search.textChanged.connect(self.filter)
        parent=str(Path(source).parent);parent='' if parent=='.' else parent
        self.tree.setCurrentItem(self.items.get(parent,root));root.setExpanded(True);self.tree.scrollToItem(self.tree.currentItem());self.update_destination()
        self.search.setFocus()
    def folder(self):
        item=self.tree.currentItem();return item.data(0,Qt.ItemDataRole.UserRole) if item else ''
    def valid(self):
        item=self.tree.currentItem()
        if item is None or item.isHidden():return False
        destinations = set()
        for source in self.sources:
            destination = str(Path(self.folder()) / Path(source).name)
            if destination in destinations:
                return False
            destinations.add(destination)
            if destination != source and (self.window.vault.root / destination).exists():
                return False
        return destinations != set(self.sources)
    def update_destination(self,*_):
        valid=self.valid();self.confirm.setEnabled(valid)
        self.destination.setText(('Đến: ' if valid else 'Chọn thư mục khác; thư mục này đã có tệp cùng tên.\n')+(self.folder() or 'Gốc vault'))
    def filter(self,text):
        query=text.strip().casefold();visible={''}
        for folder in self.items:
            if query in folder.casefold():
                visible.add(folder);parent=Path(folder).parent
                while str(parent)!='.':visible.add(str(parent));parent=parent.parent
        for folder,item in self.items.items():
            item.setHidden(folder not in visible)
            if query and folder in visible:item.setExpanded(True)
        self.update_destination()
    def accept(self):
        if self.valid():super().accept()
