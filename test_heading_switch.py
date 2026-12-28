import unittest
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QTextCursor
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication
from live_editor import LiveEditor,FormattingToolbar

class HeadingSwitchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def editor(self,text):
        e=LiveEditor(text);e.show();e.setFocus();self.app.processEvents();self.addCleanup(e.close);return e
    def test_switch_active_markdown_heading_keeps_text_and_neighboring_lines(self):
        text='Before\n\n# **Câu hỏi: Đương sự gồm những ai?**\n\nAfter'
        e=self.editor(text);c=e.document().find('Câu hỏi');c.clearSelection();e.setTextCursor(c);QTest.qWait(50)
        before=e.toPlainText();visible=e.visibleText();count=e.document().blockCount()
        e.heading(3)
        self.assertIn('### **Câu hỏi: Đương sự gồm những ai?**',e.toPlainText());self.assertIn('Before',e.visibleText());self.assertIn('After',e.visibleText());self.assertEqual(e.document().blockCount(),count)
        e.undo();self.assertEqual(e.toPlainText(),before);self.assertEqual(e.visibleText(),visible)
        e.redo();self.assertIn('### **Câu hỏi:',e.toPlainText())
    def test_all_levels_and_plain_text_keep_content_and_cursor(self):
        e=self.editor('# **Question**');e.moveCursor(QTextCursor.MoveOperation.End);e.refresh_cursor_blocks();e.moveCursor(QTextCursor.MoveOperation.End)
        for level in (3,2,6,1,0,4):
            e.heading(level);QTest.qWait(35)
            self.assertIn('Question',e.visibleText());self.assertEqual(e.document().blockCount(),1)
            self.assertEqual(e.textCursor().position(),e.document().characterCount()-1)
            self.assertEqual(e.toPlainText(),('#'*level+' ' if level else '')+'**Question**')
    def test_toolbar_on_rendered_heading_does_not_remove_selected_text(self):
        e=self.editor('# **Question**\n\nAfter');c=e.document().find('Question');e.setTextCursor(c);e.refresh_cursor_blocks()
        # Clicking the heading keeps formatting rendered before selection.
        c.clearSelection();e.setTextCursor(c);e.refresh_cursor_blocks();c=e.document().find('Question');e.setTextCursor(c)
        toolbar=FormattingToolbar(e);self.addCleanup(toolbar.close)
        toolbar.headings.activated.emit(3)
        self.assertIn('Question',e.toPlainText());self.assertIn('After',e.toPlainText());self.assertIn('### ',e.toPlainText())
