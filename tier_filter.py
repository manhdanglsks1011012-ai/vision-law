"""Checkable tier picker that stays open for multiple selections."""
from PyQt6.QtCore import Qt,QEvent,pyqtSignal
from PyQt6.QtWidgets import QComboBox,QStylePainter,QStyleOptionComboBox,QStyle

class TierFilter(QComboBox):
    tiersChanged=pyqtSignal(list)
    def __init__(self):
        super().__init__();self.summary='Tất cả cấp'
        self.view().viewport().installEventFilter(self);self.view().installEventFilter(self)
    def selection(self):
        return [i for i in range(1,self.count()) if self.itemData(i,Qt.ItemDataRole.CheckStateRole)==Qt.CheckState.Checked]
    def set_selection(self,levels):
        blocked=self.blockSignals(True)
        for i in range(self.count()):
            state=(len(levels)==10 if i==0 else i in levels)
            self.setItemData(i,Qt.CheckState.Checked if state else Qt.CheckState.Unchecked,Qt.ItemDataRole.CheckStateRole)
        self.setCurrentIndex(levels[0] if len(levels)==1 else 0)
        self.summary='Tất cả cấp' if len(levels)==10 else ', '.join('T'+str(i) for i in levels) if levels else 'Không chọn cấp'
        self.setToolTip('Lọc cấp ghi chú: '+self.summary+'\nTích nhiều cấp; Esc để đóng')
        self.blockSignals(blocked);self.update()
    def toggle(self,row):
        if not 0<=row<self.count():return
        levels=self.selection()
        if row==0:levels=[] if len(levels)==10 else list(range(1,11))
        elif row in levels:levels.remove(row)
        else:levels.append(row)
        self.tiersChanged.emit(sorted(levels))
    def eventFilter(self,obj,event):
        # Never ask QComboBox for its lazily-owned view during child teardown.
        # Destroy/ChildRemoved events can arrive after its popup is half deleted.
        if event.type() not in (QEvent.Type.MouseButtonPress,QEvent.Type.MouseButtonRelease,QEvent.Type.MouseButtonDblClick,QEvent.Type.KeyPress):return False
        if obj is self.view().viewport() and event.type() in (QEvent.Type.MouseButtonPress,QEvent.Type.MouseButtonRelease,QEvent.Type.MouseButtonDblClick) and event.button()==Qt.MouseButton.LeftButton:
            index=self.view().indexAt(event.position().toPoint())
            if event.type()==QEvent.Type.MouseButtonRelease and index.isValid():self.toggle(index.row())
            return True
        if obj is self.view() and event.type()==QEvent.Type.KeyPress and event.key() in (Qt.Key.Key_Space,Qt.Key.Key_Return,Qt.Key.Key_Enter):
            self.toggle(self.view().currentIndex().row());return True
        return super().eventFilter(obj,event)
    def paintEvent(self,event):
        painter=QStylePainter(self);option=QStyleOptionComboBox();self.initStyleOption(option)
        option.currentText=self.fontMetrics().elidedText(self.summary,Qt.TextElideMode.ElideRight,max(10,self.width()-35))
        painter.drawComplexControl(QStyle.ComplexControl.CC_ComboBox,option);painter.drawControl(QStyle.ControlElement.CE_ComboBoxLabel,option)
