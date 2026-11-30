"""Table size grid whose hover selection ends at the grid boundary."""
from PyQt6.QtCore import QEvent
from PyQt6.QtWidgets import QTableWidget

class TableSizePicker(QTableWidget):
    def clear_hover(self):
        self.clearSelection();self.setCurrentCell(-1,-1);self.setToolTip('Chọn số hàng × cột')
    def leaveEvent(self,event):
        self.clear_hover();super().leaveEvent(event)
    def viewportEvent(self,event):
        if event.type()==QEvent.Type.Leave:self.clear_hover()
        return super().viewportEvent(event)
    def mouseMoveEvent(self,event):
        super().mouseMoveEvent(event)
        if not self.indexAt(event.position().toPoint()).isValid():self.clear_hover()
