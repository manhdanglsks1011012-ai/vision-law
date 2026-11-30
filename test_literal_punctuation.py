import unittest
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QTextCursor
from PyQt6.QtTest import QTest
from live_editor import LiveEditor

class LiteralPunctuationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def test_slow_punctuation_does_not_insert_visible_escapes_or_move_cursor(self):
        for text in ('[abc]', 'a*b', 'a_b', 'a|b', 'a'+chr(92)+'b', '`', ']'):
            e=LiveEditor('');e.show();e.setFocus();self.app.processEvents()
            try:
                for character in text:
                    QTest.keyClicks(e,character);QTest.qWait(40)
                    self.assertEqual(e.textCursor().position(),e.document().characterCount()-1)
                self.assertEqual(e.visibleText(),text)
                source=e.toPlainText();e.setPlainText(source)
                self.assertEqual(e.visibleText(),text)
            finally:e.close()
    def test_returning_to_literal_line_keeps_it_literal(self):
        e=LiveEditor(r'\[abc\]'+'\n\n**bold**');e.show();e.setFocus();self.app.processEvents()
        try:
            c=QTextCursor(e.document());c.setPosition(2);e.setTextCursor(c);QTest.qWait(50)
            self.assertEqual(e.document().firstBlock().text(),'[abc]')
            self.assertEqual(e.textCursor().position(),2)
        finally:e.close()
