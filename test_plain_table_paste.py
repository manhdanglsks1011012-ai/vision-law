import unittest
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt,QMimeData
from PyQt6.QtGui import QTextCursor,QFont
from PyQt6.QtTest import QTest
from live_editor import LiveEditor

class PlainTablePasteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def paste(self,editor,mime):
        QApplication.clipboard().setMimeData(mime);QTest.keyClick(editor,Qt.Key.Key_V,Qt.KeyboardModifier.ControlModifier|Qt.KeyboardModifier.ShiftModifier)
    def test_markdown_and_tsv_create_editable_table_and_atomic_undo(self):
        for text in ('| Tên | Mô tả |\n|---|---|\n| A | Nội dung |','Tên\tMô tả\nA\tNội dung'):
            with self.subTest(text=text):
                e=LiveEditor('Before');e.moveCursor(QTextCursor.MoveOperation.End);before=e.toPlainText();mime=QMimeData();mime.setText(text)
                try:
                    self.paste(e,mime);self.assertEqual(len(e.tables()),1);table=e.tables()[0];self.assertEqual((table.rows(),table.columns()),(2,2));self.assertIn('Nội dung',e.visibleText())
                    source=e.toPlainText();e.undo();self.assertEqual(e.toPlainText(),before);self.assertFalse(e.tables());e.redo();self.assertEqual(e.toPlainText(),source);self.assertEqual(len(e.tables()),1)
                    e.setPlainText(source);self.assertEqual(len(e.tables()),1)
                finally:e.close()
    def test_html_fallback_strips_styling_and_keeps_empty_cells(self):
        e=LiveEditor();mime=QMimeData();mime.setText('Tên\nGiá trị\nA')
        mime.setHtml('<table style="background:red"><tr><th>Tên</th><th>Giá trị</th></tr><tr><td><b>A</b></td><td></td></tr></table>')
        try:
            self.paste(e,mime);table=e.tables()[0];self.assertEqual((table.rows(),table.columns()),(2,2))
            c=table.cellAt(1,0).firstCursorPosition();c.movePosition(QTextCursor.MoveOperation.NextCharacter,QTextCursor.MoveMode.KeepAnchor)
            self.assertLess(c.charFormat().fontWeight(),QFont.Weight.Bold);self.assertEqual(table.format().width().rawValue(),100)
        finally:e.close()
    def test_empty_tsv_row_is_preserved(self):
        e=LiveEditor();mime=QMimeData();mime.setText('A\tB\n\t\nC\tD')
        try:self.paste(e,mime);self.assertEqual(e.tables()[0].rows(),3)
        finally:e.close()
