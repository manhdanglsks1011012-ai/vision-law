import unittest
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QTextCursor
from PyQt6.QtTest import QTest
from live_editor import LiveEditor

class PasteCleanLinesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def editor(self,text=''):
        e=LiveEditor(text);self.addCleanup(e.close);return e
    def test_shortcut_removes_only_clipboard_blank_lines_and_is_one_undo(self):
        e=self.editor('Before\n\nTARGET\n\nAfter');c=e.document().find('TARGET');e.setTextCursor(c);before=e.toPlainText()
        QApplication.clipboard().setText('\r\nA\r\n\t \r\n  indented B  \r\n\u00a0\r\nC\r\n\r\n')
        QTest.keyClick(e,Qt.Key.Key_V,Qt.KeyboardModifier.ControlModifier|Qt.KeyboardModifier.ShiftModifier)
        self.assertEqual(e.visibleText(),'Before\n\nA\n  indented B  \nC\n\nAfter')
        pasted=e.toPlainText();e.undo();self.assertEqual(e.toPlainText(),before);e.redo();self.assertEqual(e.toPlainText(),pasted)
    def test_normal_ctrl_v_keeps_blank_lines(self):
        e=self.editor();QApplication.clipboard().setText('A\n\n\nB')
        QTest.keyClick(e,Qt.Key.Key_V,Qt.KeyboardModifier.ControlModifier);self.assertEqual(e.visibleText(),'A\n\n\nB')
    def test_all_blank_clipboard_keeps_selection_unchanged(self):
        e=self.editor('Keep this');e.selectAll();QApplication.clipboard().setText('\n \n\t\n')
        QTest.keyClick(e,Qt.Key.Key_V,Qt.KeyboardModifier.ControlModifier|Qt.KeyboardModifier.ShiftModifier)
        self.assertEqual(e.toPlainText(),'Keep this');self.assertEqual(e.textCursor().selectedText(),'Keep this')

    def test_plain_paste_formats_every_inserted_paragraph_immediately_and_after_redo(self):
        e=self.editor('Before\n\nAfter');c=e.textCursor();c.movePosition(QTextCursor.MoveOperation.Start);e.setTextCursor(c)
        QApplication.clipboard().setText('First line\n\nSecond long paragraph spanning multiple visual lines.\nThird line\n')
        QTest.keyClick(e,Qt.Key.Key_V,Qt.KeyboardModifier.ControlModifier|Qt.KeyboardModifier.ShiftModifier)
        def check():
            b=e.document().firstBlock()
            for _ in range(3):
                self.assertEqual(b.blockFormat().lineHeight(),115);self.assertAlmostEqual(b.blockFormat().bottomMargin(),10.4);b=b.next()
        check();source=e.toPlainText();position=e.textCursor().position();e.undo();self.assertEqual(e.toPlainText(),'Before\n\nAfter');e.redo();self.assertEqual(e.toPlainText(),source);self.assertEqual(e.textCursor().position(),position);check()
