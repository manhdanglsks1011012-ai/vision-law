"""Remember which editor field a note was using when it lost focus."""
from PyQt6.QtCore import QObject,QEvent,Qt,QTimer
from PyQt6.QtGui import QTextCursor


class NoteFocus(QObject):
    def __init__(self,document):
        super().__init__(document);self.document=document;self.last=document.input;self.restoring=False;self.cursors={};self.pending=False
        self.fields=(document.title_field,document.summary_field,document.input,document.preview)
        self.suspended=False;self.scroll_lock=False;self.scrolls={}
        self.restore_timer=QTimer(self);self.restore_timer.setSingleShot(True);self.restore_timer.setInterval(60);self.restore_timer.timeout.connect(self.finish_scroll_restore)
        document.installEventFilter(self)
        for field in self.fields:
            field.installEventFilter(self);field.viewport().installEventFilter(self)
            field.horizontalScrollBar().installEventFilter(self);field.verticalScrollBar().installEventFilter(self)
            self.scrolls[field]=(field.horizontalScrollBar().value(),field.verticalScrollBar().value())
            field.horizontalScrollBar().valueChanged.connect(lambda _,f=field:self.remember_scroll(f))
            field.verticalScrollBar().valueChanged.connect(lambda _,f=field:self.remember_scroll(f))
    def remember_scroll(self,field):
        if not self.suspended and not self.scroll_lock and field.isVisible():
            self.scrolls[field]=(field.horizontalScrollBar().value(),field.verticalScrollBar().value())
    def apply_scrolls(self):
        if self.suspended:return
        for field,(x,y) in self.scrolls.items():
            if not field.isVisible():continue
            sync=getattr(field,'scroll_sync',None)
            if sync is not None:sync.sync()
            field.horizontalScrollBar().setValue(x);field.verticalScrollBar().setValue(y)
    def finish_scroll_restore(self):
        self.apply_scrolls();self.scroll_lock=False
    def eventFilter(self,obj,event):
        if obj is self.document:
            if event.type()==QEvent.Type.Hide:
                self.suspended=True;self.restore_timer.stop();self.scroll_lock=False
            return False
        if event.type() in (QEvent.Type.Wheel,QEvent.Type.MouseButtonPress,QEvent.Type.KeyPress):
            self.restore_timer.stop();self.scroll_lock=False
        if obj in self.fields and not self.restoring:
            if event.type()==QEvent.Type.FocusOut:
                self.last=obj;cursor=obj.textCursor();self.cursors[obj]=(cursor.position(),cursor.anchor());self.pending=True
            elif event.type()==QEvent.Type.FocusIn and event.reason() in (Qt.FocusReason.MouseFocusReason,Qt.FocusReason.TabFocusReason,Qt.FocusReason.BacktabFocusReason):self.last=obj
            elif event.type()==QEvent.Type.KeyPress:self.last=obj
        return False
    def restore(self):
        doc=self.document;field=self.last
        if field in (doc.input,doc.preview):field=doc.preview if doc.source_toggle.isChecked() else doc.input
        if not field.isVisible() or not field.isEnabled():field=doc.preview if doc.source_toggle.isChecked() else doc.input
        self.restoring=True;self.suspended=False;self.scroll_lock=True
        try:
            field.setFocus(Qt.FocusReason.OtherFocusReason)
            if self.pending and field in self.cursors:
                position,anchor=self.cursors[field];limit=field.document().characterCount()-1;cursor=field.textCursor()
                cursor.setPosition(min(anchor,limit));cursor.setPosition(min(position,limit),QTextCursor.MoveMode.KeepAnchor);field.setTextCursor(cursor)
            self.pending=False
            self.apply_scrolls();self.restore_timer.start()
        finally:self.restoring=False
