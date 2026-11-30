"""Route board undo before toolbar spin boxes consume ShortcutOverride."""
from PyQt6.QtCore import QObject,QEvent,Qt
from PyQt6.QtWidgets import QApplication,QWidget,QLineEdit,QTextEdit,QPlainTextEdit,QMenu


class BoardShortcuts(QObject):
    def __init__(self,window):
        super().__init__(window);self.window=window
        QApplication.instance().installEventFilter(self)
    def matches(self,obj,event):
        w=self.window
        if not isinstance(obj,QWidget):return False
        if QWidget.window(obj) is not w:
            parent=obj
            if isinstance(obj,QMenu):
                while isinstance(parent,QMenu):parent=parent.parentWidget()
                if parent is not w.board and not (parent and w.board.isAncestorOf(parent)):return False
            else:
                while parent is not None and parent is not w.tier_filter_combo:parent=parent.parentWidget()
                if parent is None:return False
        if QApplication.activeModalWidget() is not None:return False
        # Route by the receiving surface, not by whether any note window exists.
        # Board toolbar controls remain usable while a note window is open.
        if obj is w.desk.area or w.desk.area.isAncestorOf(obj):return False
        b=w.board
        if b.placement.source or (b.regions.frame_editor is not None and b.regions.frame_editor.draft):return False
        mods=event.modifiers()&(Qt.KeyboardModifier.ControlModifier|Qt.KeyboardModifier.ShiftModifier|Qt.KeyboardModifier.AltModifier|Qt.KeyboardModifier.MetaModifier)
        if not ((mods==Qt.KeyboardModifier.ControlModifier and event.key() in (Qt.Key.Key_Z,Qt.Key.Key_Y,Qt.Key.Key_E)) or (mods==(Qt.KeyboardModifier.ControlModifier|Qt.KeyboardModifier.ShiftModifier) and event.key()==Qt.Key.Key_Z)):return False
        # Search and inline explorer rename keep their own text undo. The zoom
        # spin box is a board camera control, so its internal line edit is routed.
        if obj is not w.zoom_display and not w.zoom_display.isAncestorOf(obj):
            if isinstance(obj,(QLineEdit,QTextEdit,QPlainTextEdit)) and not obj.isReadOnly():return False
        return bool(w.active_board)
    def eventFilter(self,obj,event):
        if event.type() not in (QEvent.Type.ShortcutOverride,QEvent.Type.KeyPress):return False
        if not self.matches(obj,event):return False
        event.accept()
        if event.type()==QEvent.Type.KeyPress:
            if isinstance(obj,QMenu):
                menu=obj
                while isinstance(menu,QMenu):
                    parent=menu.parentWidget();menu.close();menu=parent
            elif QWidget.window(obj) is not self.window:self.window.tier_filter_combo.hidePopup()
            if event.key()==Qt.Key.Key_E:
                if not event.isAutoRepeat():
                    if self.window.board.history.dragging():self.window.statusBar().showMessage('Thả chuột để chuyển Chế độ xem',3000)
                    else:self.window.set_board_view_only(not self.window.board.view_only)
                return True
            if self.window.board.view_only:self.window.statusBar().showMessage('Tắt Chế độ xem để hoàn tác hoặc làm lại bảng',3500)
            else:self.window.board.history.step(-1 if event.key()==Qt.Key.Key_Z and not event.modifiers()&Qt.KeyboardModifier.ShiftModifier else 1)
        return True
