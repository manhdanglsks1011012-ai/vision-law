"""Visibility-driven pipe animation; pause when its movement cannot be seen."""
from PyQt6.QtCore import QObject,QEvent
from PyQt6.QtWidgets import QApplication
from PyQt6 import sip

class PowerFlow(QObject):
    def __init__(self,board):
        super().__init__(board);self.board=board
        board.installEventFilter(self);board.window.installEventFilter(self)
        QApplication.instance().applicationStateChanged.connect(self.sync)
    def target(self):
        b=self.board
        item=b.junctions.items.get(getattr(b,'_branch_identity',None)) if getattr(b,'_branch_hover',False) else b._edge_map.get(b.hovered_connection)
        return item if item is not None and not sip.isdeleted(item) and item.isVisible() else None
    def allowed(self):
        b=self.board
        return (b.isVisible() and b.window.isActiveWindow() and not b.window.isMinimized()
                and not (hasattr(b.window,'desk') and b.window.desk.area.isVisible())
                and not getattr(b.overview,'active',False) and b.transform().m11()>=.30
                and bool(b.edges or b.junctions.items))
    def sync(self,*_):
        self.board.flow_timer.setInterval(200 if self.board.transform().m11()<.5 else 125)
        if self.allowed():
            if not self.board.flow_timer.isActive():self.board.flow_timer.start()
        else:self.board.flow_timer.stop()
    def eventFilter(self,obj,event):
        if event.type() in (QEvent.Type.Hide,QEvent.Type.WindowDeactivate):self.board.flow_timer.stop()
        elif event.type() in (QEvent.Type.Show,QEvent.Type.WindowActivate,QEvent.Type.WindowStateChange):self.sync()
        return False
