"""Show native trash entries for this vault, plus older vault-local entries."""
from pathlib import Path
from datetime import datetime
from PyQt6.QtCore import Qt,QEvent
from PyQt6.QtWidgets import QDialog,QVBoxLayout,QHBoxLayout,QLabel,QLineEdit,QTreeWidget,QTreeWidgetItem,QPushButton,QMessageBox,QAbstractItemView,QHeaderView
from trash import entries,stored_path,restore,purge

class TrashDialog(QDialog):
    def __init__(self,window):
        super().__init__(window);self.window=window;self.vault=window.vault;self.setWindowTitle('Thùng rác — '+self.vault.root.name);self.resize(850,510);self.setWindowModality(Qt.WindowModality.WindowModal)
        layout=QVBoxLayout(self);label=QLabel('Thùng rác của máy — chỉ hiện các mục thuộc vault này. Các mục cũ trong thùng rác riêng vẫn được liệt kê để khôi phục.');label.setWordWrap(True);layout.addWidget(label)
        self.search=QLineEdit();self.search.setPlaceholderText('Tìm theo tên hoặc thư mục gốc…');self.search.textChanged.connect(self.filter);layout.addWidget(self.search)
        self.list=QTreeWidget();self.list.setHeaderLabels(['Tên','Vị trí gốc','Loại','Ngày xóa','Nơi lưu']);self.list.setRootIsDecorated(False);self.list.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection);self.list.header().setSectionResizeMode(0,QHeaderView.ResizeMode.Stretch);self.list.header().setSectionResizeMode(1,QHeaderView.ResizeMode.Stretch);self.list.setColumnWidth(3,150);layout.addWidget(self.list,1)
        self.count=QLabel();layout.addWidget(self.count)
        row=QHBoxLayout();self.restore_button=QPushButton('Khôi phục');self.restore_button.clicked.connect(self.restore_selected);row.addWidget(self.restore_button)
        self.delete_button=QPushButton('Xóa vĩnh viễn…');self.delete_button.clicked.connect(self.delete_selected);row.addWidget(self.delete_button)
        self.empty_button=QPushButton('Dọn mục của vault…');self.empty_button.clicked.connect(self.empty);row.addWidget(self.empty_button);row.addStretch();native=QPushButton('Mở thùng rác máy');native.clicked.connect(self.open_native);row.addWidget(native);refresh=QPushButton('Làm mới');refresh.clicked.connect(self.refresh);row.addWidget(refresh);close=QPushButton('Đóng');close.clicked.connect(self.close);row.addWidget(close);layout.addLayout(row)
        self.list.itemSelectionChanged.connect(self.selection_changed);self.refresh()
    def changeEvent(self,event):
        super().changeEvent(event)
        if event.type()==QEvent.Type.ActivationChange and self.isActiveWindow() and hasattr(self,'count'):self.refresh()
    def open_native(self):
        import sys
        from PyQt6.QtCore import QUrl
        from PyQt6.QtGui import QDesktopServices
        url='shell:RecycleBinFolder' if sys.platform=='win32' else 'trash:///'
        if not QDesktopServices.openUrl(QUrl(url)):QMessageBox.information(self,'Thùng rác','Hãy mở Thùng rác từ trình quản lý tệp của máy.')
    def refresh(self):
        self.list.clear();self.items=entries(self.vault)
        for entry in reversed(self.items):
            original=Path(entry['original'])
            try:
                path=stored_path(self.vault,entry);kind='Thư mục' if path.is_dir() else 'Ghi chú' if path.suffix=='.md' else 'Bảng' if path.suffix=='.vlaw' else 'Tệp'
            except ValueError:kind='Không hợp lệ'
            try:date=datetime.fromisoformat(entry['time']).astimezone().strftime('%d/%m/%Y %H:%M')
            except (ValueError,KeyError):date='—'
            item=QTreeWidgetItem([original.name,str(original.parent) if original.parent!=Path('.') else 'Gốc vault',kind,date,'Máy tính' if entry.get('backend')=='system' else 'Vault (cũ)']);item.setData(0,Qt.ItemDataRole.UserRole,entry['id']);item.setToolTip(0,entry['original']);self.list.addTopLevelItem(item)
        self.empty_button.setEnabled(bool(self.items));self.filter();self.selection_changed()
    def filter(self,*_):
        query=self.search.text().casefold();visible=0
        for i in range(self.list.topLevelItemCount()):
            item=self.list.topLevelItem(i);show=query in (item.text(0)+' '+item.text(1)).casefold();item.setHidden(not show);visible+=int(show)
        self.count.setText(str(visible)+' / '+str(len(self.items))+' mục' if self.items else 'Thùng rác đang trống.');self.selection_changed()
    def selected_ids(self):return [item.data(0,Qt.ItemDataRole.UserRole) for item in self.list.selectedItems() if not item.isHidden()]
    def selection_changed(self):
        enabled=bool(self.selected_ids());self.restore_button.setEnabled(enabled);self.delete_button.setEnabled(enabled)
    def restore_selected(self):
        ids=self.selected_ids()
        if not ids or not self.window.save_layout():return
        errors=[];changed=False
        for identity in ids:
            try:restore(self.vault,identity);changed=True
            except Exception as error:errors.append(str(error))
        if changed:self.window.reload(preserve_documents=True);self.vault=self.window.vault
        self.refresh()
        if errors:QMessageBox.warning(self,'Có mục chưa khôi phục được','\n'.join(errors))
    def confirm_purge(self,ids):
        if not ids:return
        answer=QMessageBox.warning(self,'Xóa vĩnh viễn',f'Xóa vĩnh viễn {len(ids)} mục khỏi thùng rác của vault? Không thể khôi phục các mục này bằng Vision law.',QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)
        if answer!=QMessageBox.StandardButton.Yes:return
        errors=[]
        for identity in ids:
            try:purge(self.vault,identity)
            except Exception as error:errors.append(str(error))
        self.refresh()
        if errors:QMessageBox.warning(self,'Có mục chưa xóa được','\n'.join(errors))
    def delete_selected(self):self.confirm_purge(self.selected_ids())
    def empty(self):self.confirm_purge([item['id'] for item in self.items])
