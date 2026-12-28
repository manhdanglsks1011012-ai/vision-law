"""Compact searchable note opener; opening never inserts cards into a board."""
from pathlib import Path
from PyQt6.QtCore import Qt,QEvent
from PyQt6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QLineEdit,QLabel,QCheckBox,QComboBox,QSizePolicy,QTreeWidget,QHeaderView,QAbstractItemView,QDialogButtonBox)
from folder_picker import FolderCombo
from note_picker import PickerItem
from card_visuals import details
from icons import icon

class NoteOpenPicker(QDialog):
    def __init__(self,window,names=None, *, board_search=False, remember_scope=True):
        super().__init__(window);self.window=window;self.setWindowTitle('Mở ghi chú');self.setModal(True)
        self.board_search = board_search
        layout=QVBoxLayout(self);layout.setSpacing(10)
        self.search=QLineEdit();self.search.setPlaceholderText('Tìm ghi chú theo tiêu đề hoặc tên tệp…');self.search.setClearButtonEnabled(True);self.search.installEventFilter(self);layout.addWidget(self.search)
        row=QHBoxLayout();row.addWidget(QLabel('Thư mục'))
        self.folder=FolderCombo();self.folder.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon);self.folder.setMinimumContentsLength(12);self.folder.setMinimumWidth(80);self.folder.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed)
        row.addWidget(self.folder,1);self.recursive=QCheckBox('Gồm thư mục con');self.recursive.setChecked(True);row.addWidget(self.recursive);layout.addLayout(row)
        self.only_open=QCheckBox('Chỉ hiện ghi chú đang mở');layout.addWidget(self.only_open)
        self.listing=QTreeWidget();self.listing.setHeaderLabels(['Ghi chú','Thư mục','Trạng thái']);self.listing.setRootIsDecorated(False);self.listing.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection);self.listing.setTextElideMode(Qt.TextElideMode.ElideRight);self.listing.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        header=self.listing.header();header.setStretchLastSection(False);header.setSectionResizeMode(0,QHeaderView.ResizeMode.Stretch);header.resizeSection(1,180);header.resizeSection(2,95)
        self.rows={};self.index={}
        for name in (window.names if names is None else names):
            if not self.board_search and window.vault.is_locked(name):continue
            card=window.board.cards.get(name) if names is not None else None
            title,summary=(card.title,card.summary) if card else details(window.vault.read(name)[0],name)
            doc=window.documents.get(name)
            if doc:title,summary=doc.title_field.text(),doc.summary_field.text()
            folder=Path(name).parent.as_posix();folder='' if folder=='.' else folder
            item=PickerItem([title,folder or 'Gốc vault','Đang mở' if doc else '']);item.setIcon(0,icon('note'));item.setData(0,Qt.ItemDataRole.UserRole,name)
            for col in range(3):item.setToolTip(col,title+'\n'+name)
            self.listing.addTopLevelItem(item);self.rows[name]=item;self.index[name]=(title,folder,summary,bool(doc))
        self.populate_folders()
        if remember_scope and not self.board_search:
            filters = window.vault_pref('note_open_filters', {})
            self.folder.setCurrentIndex(max(0,self.folder.findData(filters.get('folder'))))
            self.recursive.setChecked(filters.get('recursive',True))
            self.only_open.setChecked(filters.get('only_open',False))
        self.listing.setSortingEnabled(True);self.listing.sortItems(0,Qt.SortOrder.AscendingOrder);layout.addWidget(self.listing,1)
        self.info=QLabel();self.info.setTextFormat(Qt.TextFormat.PlainText);layout.addWidget(self.info)
        self.summary=QLabel();self.summary.setTextFormat(Qt.TextFormat.PlainText);self.summary.setWordWrap(True);self.summary.setMaximumHeight(55);self.summary.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed);layout.addWidget(self.summary)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Open|QDialogButtonBox.StandardButton.Cancel);self.open_button=buttons.button(QDialogButtonBox.StandardButton.Open);self.open_button.setText('Mở ghi chú');self.open_button.setDefault(True);buttons.button(QDialogButtonBox.StandardButton.Cancel).setText('Hủy')
        buttons.accepted.connect(self.accept);buttons.rejected.connect(self.reject);layout.addWidget(buttons)
        self.search.textChanged.connect(self.apply_filters);self.folder.currentIndexChanged.connect(self.apply_filters);self.recursive.toggled.connect(self.apply_filters);self.only_open.toggled.connect(self.apply_filters)
        if remember_scope and not self.board_search:
            self.folder.currentIndexChanged.connect(self.remember_filters)
            self.recursive.toggled.connect(self.remember_filters)
            self.only_open.toggled.connect(self.remember_filters)
        self.listing.currentItemChanged.connect(self.update_selection);self.listing.itemActivated.connect(lambda *_:self.accept());self.search.returnPressed.connect(self.accept)
        self.apply_filters();available=self.screen().availableGeometry();self.resize(min(760,available.width()-40),min(540,available.height()-60));self.search.setFocus()

    def remember_filters(self,*_):
        self.window.set_vault_pref('note_open_filters',{
            'folder':self.folder.currentData(),
            'recursive':self.recursive.isChecked(),
            'only_open':self.only_open.isChecked(),
        })

    def populate_folders(self):
        self.folder.clear()
        self.folder.addItem('Toàn bộ bảng' if self.board_search else 'Toàn bộ vault', None)
        self.folder.addItem('Gốc vault', '')
        if self.board_search:
            folders = {
                parent.as_posix()
                for name in self.rows
                for parent in Path(name).parents
                if parent != Path('.')
            }
        else:
            folders = {name for name in self.window.vault.folders()
                       if not self.window.vault.is_locked(name)}
        for name in sorted(folders, key=str.casefold):
            self.folder.addItem(Path(name).name, name)
            self.folder.setItemData(self.folder.count() - 1, name, Qt.ItemDataRole.ToolTipRole)

    def refresh_names(self,mapped):
        selected=self.selected_name();scope=self.folder.currentData()
        updated={}
        for old,item in self.rows.items():
            name=mapped(old);title,folder,summary,opened=self.index[old]
            doc=self.window.documents.get(name)
            if doc:title,summary=doc.title_field.text(),doc.summary_field.text()
            folder=Path(name).parent.as_posix();folder='' if folder=='.' else folder
            item.setText(0,title);item.setText(1,folder or 'Gốc vault');item.setData(0,Qt.ItemDataRole.UserRole,name)
            for col in range(3):item.setToolTip(col,title+'\n'+name)
            updated[name]=(item,(title,folder,summary,opened))
        self.rows={name:value[0] for name,value in updated.items()};self.index={name:value[1] for name,value in updated.items()}
        blocked=self.folder.blockSignals(True)
        self.populate_folders()
        if scope is not None:self.folder.setCurrentIndex(max(0,self.folder.findData(mapped(scope) if scope else '')))
        self.folder.blockSignals(blocked)
        if selected and mapped(selected) in self.rows:self.listing.setCurrentItem(self.rows[mapped(selected)])
        self.apply_filters()
    def selected_name(self):
        item=self.listing.currentItem()
        return item.data(0,Qt.ItemDataRole.UserRole) if item and not item.isHidden() else None
    def apply_filters(self,*_):
        scope=self.folder.currentData();query=self.search.text().strip().casefold();visible=[]
        for name,item in self.rows.items():
            title,folder,summary,opened=self.index[name]
            matches=scope is None or folder==scope or (self.recursive.isChecked() and (scope=='' or folder.startswith(scope+'/')))
            matches=matches and (not self.only_open.isChecked() or opened) and query in (title+' '+name).casefold()
            item.setHidden(not matches)
            if matches:visible.append(item)
        if self.selected_name() is None:
            first=next((self.listing.topLevelItem(i) for i in range(self.listing.topLevelItemCount()) if not self.listing.topLevelItem(i).isHidden()),None)
            self.listing.setCurrentItem(first)
        self.info.setText(str(len(visible))+' ghi chú · Enter để mở' if visible else 'Không có ghi chú phù hợp. Hãy đổi bộ lọc.')
        self.update_selection()
    def update_selection(self,*_):
        name=self.selected_name();self.open_button.setEnabled(name is not None);self.summary.setText(self.index[name][2] if name else '')
    def accept(self):
        if self.selected_name() is not None:super().accept()
    def eventFilter(self,obj,event):
        if obj is self.search and event.type()==QEvent.Type.KeyPress and event.key() in (Qt.Key.Key_Down,Qt.Key.Key_Up):
            self.listing.setFocus();return True
        return super().eventFilter(obj,event)
