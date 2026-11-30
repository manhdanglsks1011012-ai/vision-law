"""A wrapping, content-sized summary field with the former text-field API."""
import math
from PyQt6.QtCore import Qt,QMargins,pyqtSignal
from PyQt6.QtGui import QTextCursor,QTextOption
from PyQt6.QtWidgets import QTextEdit

class SummaryEdit(QTextEdit):
    editingFinished=pyqtSignal()
    def __init__(self,text='',parent=None):
        super().__init__(parent);self._margins=QMargins();self.setAcceptRichText(False)
        self.setWordWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere);self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff);self.document().setDocumentMargin(0)
        self.textChanged.connect(self.fit_height);self.document().documentLayout().documentSizeChanged.connect(self.fit_height);self.setText(text)
    def text(self):return self.toPlainText()
    def setText(self,text):self.setPlainText(text);self.fit_height()
    def setTextMargins(self,left,top,right,bottom):
        self._margins=QMargins(left,top,right,bottom);self.setViewportMargins(self._margins);self.fit_height()
    def textMargins(self):return self._margins
    def cursorPosition(self):return self.textCursor().position()
    def setCursorPosition(self,position):
        c=self.textCursor();c.setPosition(min(max(0,position),self.document().characterCount()-1));self.setTextCursor(c)
    def fit_height(self,*_):
        document=self.document();last=document.lastBlock()
        content=document.documentLayout().blockBoundingRect(last).bottom() if last.isValid() else self.fontMetrics().height()
        inset=max(0,self.height()-self.viewport().height())
        height=max(self.fontMetrics().height()+inset+2,math.ceil(content)+inset+2)
        if self.height()!=height:self.setFixedHeight(height)
    def resizeEvent(self,event):super().resizeEvent(event);self.fit_height()
    def focusOutEvent(self,event):super().focusOutEvent(event);self.editingFinished.emit()
