"""Compact one-click board actions with named, accessible icon buttons."""
from PyQt6.QtCore import QSize,Qt
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import QHBoxLayout,QPushButton,QComboBox,QDoubleSpinBox
from card_visuals import COLORS,TIER_NAMES
from icons import icon
from tier_filter import TierFilter


def create_toolbar(w):
    row=QHBoxLayout();row.setContentsMargins(10,4,10,4);row.setSpacing(4)
    def button(symbol,tip,callback):
        b=QPushButton();b.setStyleSheet('padding:0;');b.setIcon(icon(symbol));b.setIconSize(QSize(20,20));b.setFixedSize(30,30);b.setToolTip(tip);b.setAccessibleName(tip);b.clicked.connect(callback);row.addWidget(b);return b
    w.find_board_button=button('search','Tìm vị trí ghi chú · Ctrl+F',w.find_on_board)
    w.tier_filter_combo=TierFilter();w.tier_filter_combo.setFixedWidth(128);w.tier_filter_combo.addItem(icon('filter'),'Tất cả cấp')
    for i,color in enumerate(COLORS,1):
        w.tier_filter_combo.addItem('T'+str(i)+' · '+TIER_NAMES[i-1]);w.tier_filter_combo.setItemData(i,QColor(color),Qt.ItemDataRole.ForegroundRole)
    w.tier_filter_combo.setToolTip('Lọc cấp ghi chú trên bảng · Không xóa ghi chú');w.tier_filter_combo.setAccessibleName('Lọc cấp ghi chú')
    w.tier_filter_combo.tiersChanged.connect(lambda levels:w.board.tiers.set_levels(levels));row.addWidget(w.tier_filter_combo)
    row.addStretch();w.board_edit_buttons=[]
    w.board_edit_buttons.append(button('folder-plus','Thêm ghi chú / thư mục / bảng vào bảng',w.add_notes_dialog))
    w.board_edit_buttons.append(button('note-plus','Tạo ghi chú mới',lambda:w.create_on_board()))
    button('fit','Xem toàn cảnh các ghi chú đang hiện',w.fit)
    w.view_only_button=button('lock','Chế độ xem · Ctrl+E · Khóa chỉnh sửa bảng',lambda checked:w.set_board_view_only(checked));w.view_only_button.setCheckable(True)
    w.view_only_button.setStyleSheet('QPushButton {padding:0;} QPushButton:checked {background:#483b65;border:1px solid #a88bfa;}')
    w.regions_button=button('flag','Khu vực · Hiện/ẩn, lọc cấp và quản lý khu vực',lambda:w.board.regions.menu(w.regions_button.mapToGlobal(w.regions_button.rect().bottomLeft())))
    w.create_region_button=button('region-plus','Tạo khu vực · Kéo vẽ và xác nhận',lambda:w.board.regions.start_create());w.board_edit_buttons.append(w.create_region_button)
    button('minus','Thu nhỏ',lambda:(w.board.set_zoom(w.board.transform().m11()/1.10),w.board.setFocus()))
    w.zoom_display=QDoubleSpinBox();w.zoom_display.setRange(1,300);w.zoom_display.setDecimals(0);w.zoom_display.setSuffix('%');w.zoom_display.setValue(100);w.zoom_display.setFixedWidth(74);w.zoom_display.setToolTip('Tỷ lệ thu phóng · Nhập 100 để về kích thước gốc')
    w.zoom_display.editingFinished.connect(lambda:(w.board.set_zoom(w.zoom_display.value()/100),w.board.setFocus()));row.addWidget(w.zoom_display)
    button('plus','Phóng to',lambda:(w.board.set_zoom(w.board.transform().m11()*1.10),w.board.setFocus()))
    return row
