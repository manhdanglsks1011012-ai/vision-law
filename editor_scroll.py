"""Reconcile a text editor's scroll range after deferred document layout."""
import math
from PyQt6 import sip
from PyQt6.QtCore import QObject,QEvent,QTimer,Qt


class ScrollRangeSync(QObject):
    def __init__(self,view):
        super().__init__(view);self.view=view;self.running=False
        self.timer=QTimer(self);self.timer.setSingleShot(True);self.timer.setInterval(60);self.timer.timeout.connect(self.sync)
        view.document().contentsChanged.connect(self.schedule)
        view.document().documentLayout().documentSizeChanged.connect(self.schedule)
        view.viewport().installEventFilter(self)
        view.installEventFilter(self);view.verticalScrollBar().installEventFilter(self)
        self.schedule()
    def schedule(self,*_):
        if not self.running:self.timer.start()
    def sync(self):
        if self.running or sip.isdeleted(self.view):return
        view=self.view
        if not view.isVisible():return
        self.running=True
        try:
            document=view.document();layout=document.documentLayout()
            # Resolve Qt's lazy layout through the final visible paragraph before
            # trusting the document height. This does not replace the document.
            block=document.lastBlock()
            if block.isValid() and block.isVisible():layout.blockBoundingRect(block)
            height=layout.documentSize().height();viewport=view.viewport().height()
            if not math.isfinite(height) or viewport<=0:return
            maximum=max(0,math.ceil(height)-viewport);bar=view.verticalScrollBar()
            if maximum>bar.maximum():
                bar.setPageStep(viewport);bar.setRange(0,maximum)
        finally:self.running=False
    def eventFilter(self,obj,event):
        if event.type()==QEvent.Type.MouseButtonPress and obj is self.view.verticalScrollBar():self.sync()
        elif event.type()==QEvent.Type.Wheel or (event.type()==QEvent.Type.KeyPress and event.key() in (Qt.Key.Key_Down,Qt.Key.Key_PageDown,Qt.Key.Key_End)):
            bar=self.view.verticalScrollBar()
            if bar.value()>=bar.maximum()-4:self.sync()
        elif event.type() in (QEvent.Type.Resize,QEvent.Type.Show):self.schedule()
        return False
