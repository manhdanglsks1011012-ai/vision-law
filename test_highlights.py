import unittest
from PyQt6.QtWidgets import QApplication,QTextEdit
from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
from PyQt6.QtGui import QTextCursor
from live_editor import LiveEditor,FormattingToolbar
from footnotes import fragment
from reading_view import render_markdown

class HighlightTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def highlighted(self,doc):
        c=QTextCursor(doc);c.setPosition(1)
        f=c.charFormat().background()
        return f.color().alpha()>0 and f.color().name()=='#665522'
    def test_render_paths_and_roundtrip(self):
        e=LiveEditor('==hello==')
        self.assertTrue(self.highlighted(e.document()))
        doc=QTextEdit();doc.textCursor().insertFragment(fragment('==hello=='))
        self.assertTrue(self.highlighted(doc.document()))
        render_markdown(doc,'==hello==');self.assertTrue(self.highlighted(doc.document()))
        e._dirty=True;self.assertEqual(e.toPlainText(),'==hello==')
    def test_toolbar_toggle_and_undo(self):
        e=LiveEditor('hello');e.selectAll();e.wrap('==')
        self.assertEqual(e.toPlainText(),'==hello==')
        e.selectAll();e.wrap('==');self.assertEqual(e.toPlainText(),'hello')
        e.selectAll();e.wrap('==');self.assertEqual(e.toPlainText(),'==hello==')
        e.undo();self.assertEqual(e.toPlainText(),'hello')
        e.redo();self.assertEqual(e.toPlainText(),'==hello==')

    def test_remove_highlight_from_mixed_selection_keeps_text_editable(self):
        editor=LiveEditor('==hello== world')
        editor.show()
        try:
            editor.selectAll()
            editor.inline_comments.show_toolbar()
            self.assertEqual(editor.inline_comments.highlight_button.text(),'Bỏ tô sáng')
            editor.inline_comments.highlight_button.click()
            self.assertEqual(editor.toPlainText(),'hello world')
            editor.undo()
            editor.setTextCursor(editor.document().find('hello'))
            QTest.keyClick(editor,Qt.Key.Key_Delete)
            self.assertEqual(editor.visibleText(),' world')
            self.assertNotIn('==',editor.toPlainText())
        finally:
            editor.close()
    def test_moving_into_and_out_of_line_keeps_highlight_rendered(self):
        e=LiveEditor('==hello==\n\nnext');e.show();e.setFocus();self.app.processEvents()
        try:
            e.moveCursor(QTextCursor.MoveOperation.Start);e.refresh_cursor_blocks()
            self.assertEqual(e.document().firstBlock().text(),'hello')
            e.moveCursor(QTextCursor.MoveOperation.End);e.refresh_cursor_blocks()
            self.assertEqual(e.document().firstBlock().text(),'hello')
            self.assertTrue(self.highlighted(e.document()))
            self.assertIn('==hello==',e.toPlainText())
        finally:e.close()

    def test_code_is_literal(self):
        e=LiveEditor('`==hello==`');self.assertIn('==hello==',e.document().toPlainText())
        self.assertFalse(self.highlighted(e.document()))

    def test_legacy_spaces_inside_markers_do_not_merge_highlights(self):
        editor=LiveEditor('Before == first == between ==second== after')
        try:
            self.assertNotIn('==',editor.visibleText())
            for word,expected in (('first',True),('between',False),('second',True),('after',False)):
                cursor=editor.document().find(word)
                self.assertEqual(cursor.charFormat().background().color().name()=='#665522',expected)
            editor._dirty=True
            self.assertIn('==first==  between ==second==',editor.toPlainText())
        finally:
            editor.close()

    def test_paint_mode_button_and_repeated_selections(self):
        e=LiveEditor('hello world again');toolbar=FormattingToolbar(e);button=toolbar.buttons['▰']
        e.show();toolbar.show();self.app.processEvents()
        try:
            button.click();self.assertTrue(button.isChecked());self.assertTrue(e.highlight_mode)
            def select(start,end):
                c=e.textCursor();c.setPosition(start);c.setPosition(end,QTextCursor.MoveMode.KeepAnchor);e.setTextCursor(c)
                QTest.mouseRelease(e.viewport(),Qt.MouseButton.LeftButton,pos=e.cursorRect(c).center())
            select(0,5);self.assertEqual(e.toPlainText(),'==hello== world again')
            select(6,11);self.assertEqual(e.toPlainText(),'==hello== ==world== again')
            select(0,5);self.assertEqual(e.toPlainText(),'==hello== ==world== again')
            e.undo();self.assertEqual(e.toPlainText(),'==hello== world again')
            e.redo();self.assertEqual(e.toPlainText(),'==hello== ==world== again')
            button.click();self.assertFalse(e.highlight_mode)
            select(12,17);self.assertEqual(e.toPlainText(),'==hello== ==world== again')
        finally:toolbar.close();e.close()

    def test_enabling_paints_current_selection_without_empty_markers(self):
        e=LiveEditor('hello');toolbar=FormattingToolbar(e)
        e.selectAll();toolbar.buttons['▰'].click();self.assertEqual(e.toPlainText(),'==hello==')
        e.set_highlight_mode(False);self.assertFalse(toolbar.buttons['▰'].isChecked())
        plain=LiveEditor('hello');plain.set_highlight_mode(True);self.assertEqual(plain.toPlainText(),'hello')
        plain.setReadOnly(True);plain.selectAll();plain.paint_highlight();self.assertEqual(plain.toPlainText(),'hello')

    def test_paint_active_rendered_line(self):
        e=LiveEditor('**hello**');e.show();e.setFocus();self.app.processEvents()
        try:
            e.refresh_cursor_blocks();self.assertEqual(e.visibleText(),'hello')
            e.setTextCursor(e.document().find('hello'))
            e.set_highlight_mode(True);self.assertEqual(e.toPlainText(),'==**hello**==')
            e.paint_highlight();self.assertEqual(e.toPlainText(),'==**hello**==')
            e.undo();self.assertEqual(e.toPlainText(),'**hello**')
        finally:e.close()
