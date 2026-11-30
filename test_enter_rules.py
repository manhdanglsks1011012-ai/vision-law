import unittest
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QTextCursor,QFont
from PyQt6.QtTest import QTest
from live_editor import LiveEditor

class EnterRulesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def editor(self,text):
        e=LiveEditor(text);self.addCleanup(e.close);return e
    def test_rule_blank_lines_do_not_grow_on_edit_undo_redo_reload(self):
        text='Before\n\n---\n\nAfter';e=self.editor(text);original=e.visibleText()
        self.assertEqual(original,'Before\n\n\n\nAfter')
        for _ in range(5):
            e.moveCursor(QTextCursor.MoveOperation.End);e.insertPlainText('!');edited=e.toPlainText()
            self.assertEqual(edited,text+'!')
            e.undo();self.assertEqual(e.visibleText(),original);self.assertEqual(e.toPlainText(),text)
            e.redo();self.assertEqual(e.toPlainText(),text+'!')
            e.setPlainText(text);self.assertEqual(e.visibleText(),original)
    def test_second_enter_keeps_empty_line_and_clears_character_format(self):
        e=self.editor('Bold');e.selectAll();e.wrap('**');e.moveCursor(QTextCursor.MoveOperation.End)
        QTest.keyClick(e,Qt.Key.Key_Return)
        self.assertGreaterEqual(e.currentCharFormat().fontWeight(),QFont.Weight.Bold)
        count=e.document().blockCount();pos=e.textCursor().position()
        QTest.keyClick(e,Qt.Key.Key_Return)
        self.assertEqual(e.document().blockCount(),count);self.assertEqual(e.textCursor().position(),pos)
        self.assertLess(e.currentCharFormat().fontWeight(),QFont.Weight.Bold)
        QTest.keyClicks(e,'Plain');self.assertEqual(e.toPlainText(),'**Bold**\nPlain')
        e.undo();self.assertEqual(e.visibleText(),'Bold\n')
    def test_manual_lists_keep_numbers_without_indentation_or_continuation(self):
        for source in ('1. One\n3. Three','- One\n- Two','5. Five','- [x] Done'):
            e=self.editor(source);self.assertEqual(e.visibleText(),source)
            from reading_view import render_markdown
            from PyQt6.QtWidgets import QTextBrowser
            view=QTextBrowser();self.addCleanup(view.close);render_markdown(view,source);self.assertEqual(view.toPlainText(),source)
            b=e.document().firstBlock()
            while b.isValid():
                self.assertIsNone(b.textList());self.assertEqual(b.blockFormat().indent(),0);b=b.next()
            e.moveCursor(QTextCursor.MoveOperation.End);QTest.keyClick(e,Qt.Key.Key_Return)
            self.assertEqual(e.visibleText(),source+'\n');self.assertEqual(e.toPlainText(),source+'\n')
    def test_toolbar_list_is_manual_and_does_not_continue(self):
        e=self.editor('Item');e.make_list(True);e.moveCursor(QTextCursor.MoveOperation.End)
        QTest.keyClick(e,Qt.Key.Key_Return);self.assertEqual(e.visibleText(),'1. Item\n');self.assertIsNone(e.textCursor().currentList())
