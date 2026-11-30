import unittest
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QTextCursor
from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
from live_editor import LiveEditor
from word_selection import select_words

class WordSelectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def test_unicode_forward_reverse_punctuation_and_combining_marks(self):
        e=LiveEditor('Trong thời hạn, nghĩa vụ được xác định.');text=e.visibleText()
        for anchor,end,expected in [(2,8,'Trong thời'),(8,2,'Trong thời'),(6,10,'thời'),(6,15,'thời hạn,'),(16,23,'nghĩa vụ')]:
            with self.subTest(anchor=anchor,end=end):
                select_words(e,anchor,end);self.assertEqual(e.textCursor().selectedText(),expected)
                self.assertEqual(e.textCursor().position()>e.textCursor().anchor(),end>anchor)
        self.assertEqual(e.toPlainText(),text)
        e=LiveEditor('a\u0301nh sáng');select_words(e,1,3);self.assertEqual(e.textCursor().selectedText(),'a\u0301nh')
    def test_mouse_drag_selects_whole_words_and_click_stays_caret(self):
        e=LiveEditor('Trong thời hạn làm việc');e.resize(600,250);e.show();self.addCleanup(e.close);self.app.processEvents()
        def point(position):c=QTextCursor(e.document());c.setPosition(position);return e.cursorRect(c).center()
        QTest.mousePress(e.viewport(),Qt.MouseButton.LeftButton,pos=point(2));QTest.mouseMove(e.viewport(),point(8),20);QTest.mouseRelease(e.viewport(),Qt.MouseButton.LeftButton,pos=point(8))
        self.assertEqual(e.textCursor().selectedText(),'Trong thời')
        QTest.mouseClick(e.viewport(),Qt.MouseButton.LeftButton,pos=point(3));self.assertFalse(e.textCursor().hasSelection());self.assertEqual(e.textCursor().position(),3)
    def test_highlight_uses_the_expanded_selection(self):
        e=LiveEditor('hello world');e.resize(600,250);e.show();self.addCleanup(e.close);e.set_highlight_mode(True);self.app.processEvents()
        def point(position):c=QTextCursor(e.document());c.setPosition(position);return e.cursorRect(c).center()
        QTest.mousePress(e.viewport(),Qt.MouseButton.LeftButton,pos=point(2));QTest.mouseMove(e.viewport(),point(8),20);QTest.mouseRelease(e.viewport(),Qt.MouseButton.LeftButton,pos=point(8))
        self.assertEqual(e.toPlainText(),'==hello world==')
