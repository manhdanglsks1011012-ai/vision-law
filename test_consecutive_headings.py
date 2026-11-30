import unittest
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QTextCursor
from PyQt6.QtCore import Qt,QCoreApplication,QEvent
from PyQt6.QtTest import QTest
from live_editor import LiveEditor,FormattingToolbar
from heading_folding import heading_level

class ConsecutiveHeadingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    @classmethod
    def tearDownClass(cls):
        # close() hides widgets; destroy them before QApplication/Python teardown.
        cls.app.processEvents()
        for widget in cls.app.topLevelWidgets():widget.deleteLater()
        QCoreApplication.sendPostedEvents(None,QEvent.Type.DeferredDelete)
    def editor(self,text=''):
        e=LiveEditor(text);e.show();e.setFocus();self.app.processEvents();self.addCleanup(e.close);return e
    def test_two_typed_h1s_remain_headings_after_leaving_and_editing(self):
        e=self.editor();QTest.keyClicks(e,'# First');QTest.keyClick(e,Qt.Key.Key_Return);QTest.qWait(40)
        QTest.keyClicks(e,'# Second');QTest.keyClick(e,Qt.Key.Key_Return);QTest.qWait(40)
        first=e.document().find('First').block();second=e.document().find('Second').block()
        self.assertEqual(heading_level(first),1);self.assertEqual(heading_level(second),1)
        e.clearFocus();e.refresh_cursor_blocks();e.moveCursor(QTextCursor.MoveOperation.End);e.insertPlainText('body')
        self.assertEqual(heading_level(first),1);self.assertEqual(heading_level(second),1)
        source=e.toPlainText();self.assertIn('# **First**',source);self.assertIn('# **Second**',source)
        e.heading_folding.toggle(first);self.assertTrue(second.isVisible())
    def test_toolbar_second_h1_survives_source_reveal_and_focus_out(self):
        e=self.editor('# First\n\nSecond');e.moveCursor(QTextCursor.MoveOperation.End)
        toolbar=FormattingToolbar(e);self.addCleanup(toolbar.close);toolbar.headings.activated.emit(1)
        e.refresh_cursor_blocks();self.assertEqual(toolbar.headings.currentIndex(),1)
        e.clearFocus();e.refresh_cursor_blocks()
        block=e.document().find('Second').block();self.assertEqual(heading_level(block),1)
        e.moveCursor(QTextCursor.MoveOperation.End);e.insertPlainText('!');self.assertIn('# **Second!**',e.toPlainText())

    def test_three_same_level_headings_survive_navigation_reload_and_folding(self):
        source='# **First**\n\nBody one\n\n# **Second**\n\nBody two\n\n# **Third**\n\nBody three'
        e=self.editor(source)
        for title in ('First','Second','Third','First','Third'):
            c=e.document().find(title);c.clearSelection();e.setTextCursor(c);e.refresh_cursor_blocks()
        e.clearFocus();e.refresh_cursor_blocks();e.moveCursor(QTextCursor.MoveOperation.End);e.insertPlainText('!')
        saved=e.toPlainText();e.undo();e.redo();e.setPlainText(saved)
        blocks=[e.document().find(title).block() for title in ('First','Second','Third')]
        for block in blocks:self.assertEqual(heading_level(block),1)
        e.heading_folding.toggle(blocks[0]);self.assertTrue(blocks[1].isVisible());self.assertTrue(blocks[2].isVisible())
