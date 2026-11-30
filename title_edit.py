"""A single logical note title with visual word wrapping and Enter-to-rename."""
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QTextCursor
from summary_edit import SummaryEdit

class TitleEdit(SummaryEdit):
    def __init__(self,text='',parent=None):
        super().__init__(text,parent);self.setTabChangesFocus(True)
    @staticmethod
    def single_line(text):return str(text).replace('\r\n',' ').replace('\r',' ').replace('\n',' ').replace('\u2028',' ').replace('\u2029',' ')
    def setPlainText(self,text):super().setPlainText(self.single_line(text))
    def insertPlainText(self,text):super().insertPlainText(self.single_line(text))
    def insertFromMimeData(self,source):
        if source.hasText():self.insertPlainText(source.text())
    def selectedText(self):return self.textCursor().selectedText()
    def setSelection(self,start,length):
        cursor=self.textCursor();limit=self.document().characterCount()-1;cursor.setPosition(max(0,min(start,limit)));cursor.setPosition(max(0,min(start+length,limit)),QTextCursor.MoveMode.KeepAnchor);self.setTextCursor(cursor)
    def keyPressEvent(self,event):
        if event.key() in (Qt.Key.Key_Return,Qt.Key.Key_Enter):self.editingFinished.emit();event.accept();return
        super().keyPressEvent(event)
