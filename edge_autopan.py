"""Gentle viewport edge panning while choosing a connection endpoint."""
import math
from PyQt6 import sip
from PyQt6.QtCore import QObject,QEvent,QTimer,QPoint

class EdgeAutoPan(QObject):
    def __init__(self,board):
        super().__init__(board);self.board=board;self.position=None
        self.timer=QTimer(self);self.timer.setInterval(16);self.timer.timeout.connect(self.tick)
        board.viewport().installEventFilter(self);board.window.installEventFilter(self)
    def active(self):
        if sip.isdeleted(self.board):return False
        b=self.board;j=b.junctions;desk=getattr(b.window,'desk',None)
        return b.isVisible() and b.connections_enabled() and not (desk and desk.area.isVisible()) and bool(b.connecting or b.rewiring or (j.pending and j.armed))
    @staticmethod
    def axis(position,size):
        band=min(48,size/4)
        if position<band:return -max(1,round(12*((band-position)/band)**2))
        if position>size-1-band:return max(1,round(12*((position-(size-1-band))/band)**2))
        return 0
    def velocity(self):
        viewport=self.board.viewport()
        if self.position is None or not viewport.rect().contains(self.position):return (0,0)
        dx=self.axis(self.position.x(),viewport.width());dy=self.axis(self.position.y(),viewport.height())
        if dx and dy:dx=round(dx/math.sqrt(2));dy=round(dy/math.sqrt(2))
        return dx,dy
    def update(self,position=None):
        if position is not None:self.position=QPoint(position)
        if self.active() and any(self.velocity()):
            if not self.timer.isActive():self.timer.start()
        else:self.timer.stop()
    def stop(self):self.timer.stop();self.position=None
    def eventFilter(self,obj,event):
        if sip.isdeleted(self.board):return False
        if obj is self.board.viewport():
            if event.type()==QEvent.Type.MouseMove:self.update(event.position().toPoint())
            elif event.type() in (QEvent.Type.Leave,QEvent.Type.Hide):self.stop()
        elif event.type() in (QEvent.Type.WindowDeactivate,QEvent.Type.Hide,QEvent.Type.Close):self.stop()
        return False
    def tick(self):
        if not self.active():self.stop();return
        dx,dy=self.velocity()
        if not (dx or dy):self.timer.stop();return
        b=self.board;h,v=b.horizontalScrollBar(),b.verticalScrollBar()
        # Extend the working canvas only if its existing boundary is reached.
        rect=b.sceneRect();margin=1000/max(.01,b.transform().m11())
        left=dx<0 and h.value()<=h.minimum()+20;right=dx>0 and h.value()>=h.maximum()-20
        top=dy<0 and v.value()<=v.minimum()+20;bottom=dy>0 and v.value()>=v.maximum()-20
        if left or right or top or bottom:b.setSceneRect(rect.adjusted(-margin if left else 0,-margin if top else 0,margin if right else 0,margin if bottom else 0))
        h.setValue(h.value()+dx);v.setValue(v.value()+dy)
        if b.junctions.pending and b.junctions.armed:b.junctions.update_preview(self.position)
        elif b.rewiring:b.rewire_preview(self.position)
        elif b.connecting in b.cards:
            card=b.cards[b.connecting];b.draw_connection_preview(card.mapToScene(card.PORTS[b.source_port]),b.mapToScene(self.position))
