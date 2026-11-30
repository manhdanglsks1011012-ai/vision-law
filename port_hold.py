"""Screen-sized hold progress ring for adding a connection at an occupied port."""
from PyQt6.QtCore import Qt,QTimer,QElapsedTimer,QRectF
from PyQt6.QtGui import QPainter,QPen,QColor,QFont
from PyQt6.QtWidgets import QWidget

class PortHoldRing(QWidget):
    def __init__(self,board):
        super().__init__(board.viewport());self.board=board;self.hit=None;self.ready=False;self.clock=QElapsedTimer();self.duration=3000
        self.resize(64,64);self.setStyleSheet('background:transparent;');self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents);self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        self.timer=QTimer(self);self.timer.setInterval(30);self.timer.timeout.connect(self.tick)
        self.finish_timer=QTimer(self);self.finish_timer.setSingleShot(True);self.finish_timer.timeout.connect(self.stop)
        self.hide()
    @property
    def progress(self):return min(1.,self.clock.elapsed()/max(1,self.duration)) if self.clock.isValid() else 0.
    def start(self,hit,duration):
        self.finish_timer.stop();self.hit=hit;self.duration=duration;self.ready=False;self.clock.start();self.tick();self.show();self.raise_();self.timer.start()
    def tick(self):
        if isinstance(self.hit,dict):
            pos=self.board.junctions.point(self.hit)
            if pos is None:self.stop();return
            point=self.board.mapFromScene(pos);self.move(point.x()-self.width()//2,point.y()-self.height()//2);self.update()
        elif self.hit and self.hit[0] in self.board.cards:
            card=self.board.cards[self.hit[0]];point=self.board.mapFromScene(card.mapToScene(card.PORTS[self.hit[1]]))
            self.move(point.x()-self.width()//2,point.y()-self.height()//2);self.update()
        else:self.stop()
    def complete(self):
        self.timer.stop();self.ready=True;self.update();self.finish_timer.start(350)
    def stop(self):
        self.timer.stop();self.finish_timer.stop();self.hit=None;self.hide()
    def paintEvent(self,event):
        painter=QPainter(self);painter.setRenderHint(QPainter.RenderHint.Antialiasing);rect=QRectF(8,8,48,48)
        painter.setPen(QPen(QColor('#42384e'),5));painter.setBrush(QColor(30,27,36,195));painter.drawEllipse(rect)
        color=QColor('#80dba8' if self.ready else '#b596ff');pen=QPen(color,5);pen.setCapStyle(Qt.PenCapStyle.RoundCap);painter.setPen(pen)
        painter.drawArc(rect,90*16,-int(360*16*(1 if self.ready else self.progress)))
        painter.setFont(QFont('Sans Serif',13,QFont.Weight.Bold));painter.drawText(rect,Qt.AlignmentFlag.AlignCenter,'✓' if self.ready else '+')
