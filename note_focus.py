"""Remember which editor field a note was using when it lost focus."""
from PyQt6.QtCore import QObject,QEvent,Qt
from PyQt6.QtGui import QTextCursor


class NoteFocus(QObject):
    def __init__(self,document):
        super().__init__(document);self.document=document;self.last=document.input;self.restoring=False;self.cursors={};self.pending=False
        self.fields=(document.title_field,document.summary_field,document.input,document.preview)
        for field in self.fields:field.installEventFilter(self)
    def eventFilter(self,obj,event):
        if not self.restoring:
            if event.type()==QEvent.Type.FocusOut:
                self.last=obj;cursor=obj.textCursor();self.cursors[obj]=(cursor.position(),cursor.anchor());self.pending=True
            elif event.type()==QEvent.Type.FocusIn and event.reason() in (Qt.FocusReason.MouseFocusReason,Qt.FocusReason.TabFocusReason,Qt.FocusReason.BacktabFocusReason):self.last=obj
            elif event.type()==QEvent.Type.KeyPress:self.last=obj
        return False
    def restore(self):
        doc=self.document;field=self.last
        if field in (doc.input,doc.preview):field=doc.preview if doc.source_toggle.isChecked() else doc.input
        if not field.isVisible() or not field.isEnabled():field=doc.preview if doc.source_toggle.isChecked() else doc.input
        self.restoring=True
        try:
            field.setFocus(Qt.FocusReason.OtherFocusReason)
            if self.pending and field in self.cursors:
                position,anchor=self.cursors[field];limit=field.document().characterCount()-1;cursor=field.textCursor()
                cursor.setPosition(min(anchor,limit));cursor.setPosition(min(position,limit),QTextCursor.MoveMode.KeepAnchor);field.setTextCursor(cursor)
            self.pending=False
        finally:self.restoring=False
