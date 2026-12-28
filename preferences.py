from pathlib import PurePosixPath

from PyQt6.QtCore import QSettings, Qt
from PyQt6.QtGui import QKeySequence
from PyQt6.QtWidgets import (QDialog, QFormLayout, QComboBox, QSpinBox, QCheckBox,
    QDialogButtonBox, QKeySequenceEdit, QMessageBox, QSizePolicy, QTabWidget, QVBoxLayout, QWidget)
from folder_picker import FolderCombo

DEFAULT_KEYS={'new':'Ctrl+N', 'folder':'Ctrl+Shift+N', 'search':'Ctrl+Shift+F', 'vault':'Ctrl+O', 'settings':'Ctrl+,'}
class Preferences:
    def __init__(self):
        from test_profile import root
        base=root()
        if base:
            base.mkdir(parents=True,exist_ok=True)
            self.store=QSettings(str(base/'settings.ini'),QSettings.Format.IniFormat)
        else:self.store=QSettings('VisionLaw', 'VisionLaw')
    def get(self, key, default):
        return self.store.value(key, default, type=type(default))
    def set(self,key,value): self.store.setValue(key,value)

class SettingsDialog(QDialog):
    def __init__(self, window):
        super().__init__(window)
        self.setWindowTitle('Cài đặt — Vision law')
        self.window=window
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(12)
        tabs = QTabWidget()
        layout.addWidget(tabs, 1)

        editor = self.add_page(tabs, 'Soạn thảo')
        self.location=FolderCombo()
        self.location.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.location.setMinimumContentsLength(12)
        self.location.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self.location.addItem('Thư mục gốc vault','')
        self.location.addItem('Thư mục đang chọn','@selected')
        if window.vault:
            for folder in window.vault.folders():
                self.location.addItem(PurePosixPath(folder).name, folder)
        index=self.location.findData(window.vault_pref('new_folder',''))
        self.location.setCurrentIndex(max(0,index))
        def update_location_tooltip():
            path = self.location.currentData()
            self.location.setToolTip(path if path not in (None, '', '@selected') else self.location.currentText())
        self.location.currentIndexChanged.connect(update_location_tooltip)
        update_location_tooltip()
        editor.addRow('Vị trí ghi chú mới',self.location)
        self.size=QSpinBox(); self.size.setRange(12,24); self.size.setValue(window.prefs.get('editor_size',15))
        self.size.setFixedWidth(80)
        editor.addRow('Cỡ chữ soạn thảo',self.size)
        self.autosave=QCheckBox('Tự lưu sau 2 giây ngừng nhập')
        self.autosave.setToolTip('Nhấn Ctrl+S để lưu ngay.')
        self.autosave.setChecked(window.prefs.get('autosave',True)); editor.addRow(self.autosave)

        board = self.add_page(tabs, 'Bảng')
        self.grid=QCheckBox('Hiện lưới chấm'); self.grid.setChecked(window.prefs.get('grid',True)); board.addRow(self.grid)
        self.triple_click=QCheckBox('Nhấp 3 lần vào đường ống để bỏ liên kết')
        self.triple_click.setChecked(window.prefs.get('triple_click_unlink',True))
        board.addRow(self.triple_click)

        shortcuts = self.add_page(tabs, 'Phím tắt')
        self.keys={}
        for key,label in [('new','Tạo ghi chú'),('folder','Tạo thư mục'),('search','Tìm kiếm'),('vault','Đổi vault'),('settings','Cài đặt')]:
            field=QKeySequenceEdit(QKeySequence(window.prefs.get('key_'+key,DEFAULT_KEYS[key])))
            field.setMaximumWidth(230)
            self.keys[key]=field; shortcuts.addRow(label,field)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Save|QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Save).setText('Lưu cài đặt')
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText('Hủy')
        buttons.accepted.connect(self.commit); buttons.rejected.connect(self.reject); layout.addWidget(buttons)
        self.resize(480, 305)

    @staticmethod
    def add_page(tabs, title):
        page = QWidget()
        form = QFormLayout(page)
        form.setContentsMargins(14, 14, 14, 14)
        form.setSpacing(9)
        form.setFormAlignment(Qt.AlignmentFlag.AlignTop)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        tabs.addTab(page, title)
        return form

    def commit(self):
        keys={k:f.keySequence().toString() for k,f in self.keys.items()}
        if any(not v for v in keys.values()) or len(set(keys.values()))!=len(keys) or any(key in keys.values() for key in ('Ctrl+S','Ctrl+Z','Ctrl+Y')):
            QMessageBox.warning(self,'Phím tắt','Phím tắt phải khác nhau, không trống và không dùng Ctrl+S, Ctrl+Z hoặc Ctrl+Y.'); return
        w=self.window
        w.set_vault_pref('new_folder',self.location.currentData())
        for key,value in [('editor_size',self.size.value()),('autosave',self.autosave.isChecked()),('grid',self.grid.isChecked()),('triple_click_unlink',self.triple_click.isChecked())]: w.prefs.set(key,value)
        for key,value in keys.items(): w.prefs.set('key_'+key,value)
        w.board.cancel_edge_click()
        w.apply_shortcuts(); w.board.viewport().update(); self.accept()
