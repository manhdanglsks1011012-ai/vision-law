"""Choose vault notes using searchable titles and explicit folder scope."""
from pathlib import Path
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QLabel,QLineEdit,
    QComboBox,QCheckBox,QTreeWidget,QTreeWidgetItem,QAbstractItemView,QPushButton,QDialogButtonBox,QHeaderView)
from card_visuals import details
from icons import icon

class NotePicker(QDialog):
    def __init__(self,window):
        super().__init__(window);self.window=window;self.setWindowTitle('Thêm ghi chú / thư mục vào bảng');self.resize(800,570)
        layout=QVBoxLayout(self);layout.setSpacing(10)
        layout.addWidget(QLabel('Lọc thư mục, chọn các ghi chú rồi thêm vào bảng. Dùng Ctrl / Shift để chọn nhiều.'))
        self.search=QLineEdit();self.search.setPlaceholderText('Tìm tiêu đề, tên tệp hoặc đường dẫn…');self.search.setClearButtonEnabled(True);layout.addWidget(self.search)
        row=QHBoxLayout();row.addWidget(QLabel('Thư mục'))
        self.folder=QComboBox();self.folder.addItem('Toàn bộ vault',None);self.folder.addItem('Gốc vault','')
        for name in window.vault.folders():self.folder.addItem(name,name)
        row.addWidget(self.folder,1)
        self.recursive=QCheckBox('Gồm thư mục con');self.recursive.setChecked(True);row.addWidget(self.recursive);layout.addLayout(row)
        self.exclude_existing=QCheckBox('Chỉ hiện ghi chú chưa có trên bảng');layout.addWidget(self.exclude_existing)
        self.listing=QTreeWidget();self.listing.setHeaderLabels(['Ghi chú','Thư mục','Trạng thái']);self.listing.setRootIsDecorated(False);self.listing.setAlternatingRowColors(True);self.listing.setStyleSheet('QTreeWidget { alternate-background-color:#29272e; color:#dedbe5; }')
        self.listing.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection);self.listing.setSortingEnabled(True)
        self.listing.header().setSectionResizeMode(0,QHeaderView.ResizeMode.Stretch);self.listing.setColumnWidth(1,250);self.listing.setColumnWidth(2,105)
        self.populate()
        self.listing.sortItems(0,Qt.SortOrder.AscendingOrder);layout.addWidget(self.listing,1)
        self.empty=QLabel('Không có ghi chú phù hợp. Hãy đổi bộ lọc.');layout.addWidget(self.empty)
        actions=QHBoxLayout();all_button=QPushButton('Chọn tất cả kết quả');all_button.clicked.connect(self.select_visible);actions.addWidget(all_button)
        clear=QPushButton('Bỏ chọn');clear.clicked.connect(self.listing.clearSelection);actions.addWidget(clear);actions.addStretch();self.count=QLabel();actions.addWidget(self.count);layout.addLayout(actions)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel);buttons.button(QDialogButtonBox.StandardButton.Cancel).setText('Hủy')
        self.add_button=buttons.addButton('Thêm vào bảng',QDialogButtonBox.ButtonRole.AcceptRole);self.add_button.setObjectName('primary')
        buttons.accepted.connect(self.accept);buttons.rejected.connect(self.reject);layout.addWidget(buttons)
        self.search.textChanged.connect(self.apply_filters);self.folder.currentIndexChanged.connect(self.apply_filters);self.recursive.toggled.connect(self.apply_filters);self.exclude_existing.toggled.connect(self.apply_filters)
        self.listing.itemSelectionChanged.connect(self.update_count);self.apply_filters()
    def populate(self):
        window=self.window
        self.rows={};self.index={}
        for name in window.names:
            text,_=window.vault.read(name);title,_=details(text,name)
            doc=window.documents.get(name)
            if doc:title=doc.title_field.text()
            parent=Path(name).parent.as_posix();parent='' if parent=='.' else parent
            present=name in window.board.cards
            item=QTreeWidgetItem([title,parent or 'Gốc vault','Đã có trên bảng' if present else 'Chưa thêm']);item.setData(0,Qt.ItemDataRole.UserRole,name);item.setIcon(0,icon('note'))
            for col in range(3):item.setToolTip(col,name)
            self.listing.addTopLevelItem(item);self.rows[name]=item;self.index[name]=(title,parent,present)
    def refresh_names(self,mapped):
        chosen={mapped(name) for name in self.selected_names()};scope=self.folder.currentData()
        blocked=self.listing.blockSignals(True);self.listing.clear();self.populate();self.listing.blockSignals(blocked)
        blocked=self.folder.blockSignals(True);self.folder.clear();self.folder.addItem('Toàn bộ vault',None);self.folder.addItem('Gốc vault','')
        for name in self.window.vault.folders():self.folder.addItem(name,name)
        if scope is not None:self.folder.setCurrentIndex(max(0,self.folder.findData(mapped(scope))))
        self.folder.blockSignals(blocked);self.apply_filters()
        for name in chosen:
            if name in self.rows and not self.rows[name].isHidden():self.rows[name].setSelected(True)
        self.update_count()
    def apply_filters(self,*_):
        query=self.search.text().strip().casefold();scope=self.folder.currentData();recursive=self.recursive.isChecked()
        self.recursive.setEnabled(scope is not None)
        for name,item in self.rows.items():
            title,parent,present=self.index[name]
            in_scope=scope is None or parent==scope or (recursive and (not scope or parent.startswith(scope+'/')))
            visible=in_scope and query in (title+' '+name).casefold() and not (self.exclude_existing.isChecked() and present)
            if not visible:item.setSelected(False)
            item.setHidden(not visible)
        self.update_count()
    def selected_names(self):
        return [item.data(0,Qt.ItemDataRole.UserRole) for item in self.listing.selectedItems() if not item.isHidden()]
    def select_visible(self):
        for item in self.rows.values():
            if not item.isHidden():item.setSelected(True)
    def update_count(self):
        visible=sum(not item.isHidden() for item in self.rows.values());selected=len(self.selected_names())
        self.count.setText(str(selected)+' đã chọn / '+str(visible)+' kết quả');self.empty.setVisible(visible==0)
        self.add_button.setEnabled(selected>0)
        self.add_button.setText('Thêm '+str(selected)+' ghi chú' if selected else 'Thêm vào bảng')
