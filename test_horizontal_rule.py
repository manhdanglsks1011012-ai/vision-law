import unittest
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QTextCursor, QTextFormat
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication
from live_editor import LiveEditor


class HorizontalRuleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_typed_rule_renders_and_survives_edit_and_reload(self):
        for marker in ('___', '---', '***'):
            editor = LiveEditor('Đoạn trước\n\n'.replace('\\n', '\n'))
            editor.show()
            cursor = editor.textCursor()
            cursor.movePosition(QTextCursor.MoveOperation.End)
            editor.setTextCursor(cursor)
            QTest.keyClicks(editor, marker)
            QTest.keyClick(editor, Qt.Key.Key_Return)
            cursor = editor.textCursor()
            self.assertTrue(cursor.block().previous().blockFormat().hasProperty(
                QTextFormat.Property.BlockTrailingHorizontalRulerWidth))
            QTest.keyClicks(editor, 'After')
            saved = editor.toPlainText()
            self.assertIn('\n\n---\n', saved)
            editor.setPlainText(saved)
            block = editor.document().firstBlock()
            rules = 0
            while block.isValid():
                rules += block.blockFormat().hasProperty(QTextFormat.Property.BlockTrailingHorizontalRulerWidth)
                block = block.next()
            self.assertEqual(rules, 1)
            self.assertIn('After', editor.visibleText())
            editor.close()

    def test_inline_underscores_are_text(self):
        editor = LiveEditor()
        QTest.keyClicks(editor, 'text ___')
        QTest.keyClick(editor, Qt.Key.Key_Return)
        self.assertFalse(editor.document().firstBlock().blockFormat().hasProperty(
            QTextFormat.Property.BlockTrailingHorizontalRulerWidth))
        editor.close()

    def test_slow_typing_keeps_cursor_after_rule(self):
        editor = LiveEditor('Before\n\nMiddle\n\n')
        editor.show()
        editor.setFocus()
        cursor = editor.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        editor.setTextCursor(cursor)
        for character in '___':
            QTest.keyClicks(editor, character)
            QTest.qWait(60)
            self.assertTrue(editor.visibleText().endswith(character))
            self.assertEqual(editor.textCursor().position(), editor.document().characterCount() - 1)
        QTest.keyClick(editor, Qt.Key.Key_Return)
        QTest.qWait(80)
        QTest.keyClicks(editor, 'After')
        QTest.qWait(80)
        self.assertTrue(editor.visibleText().startswith('Before\n\nMiddle'))
        self.assertTrue(editor.visibleText().endswith('After'))
        self.assertIn('\n\n---\nAfter', editor.toPlainText())
        editor.close()

    def test_down_arrow_renders_rule_without_inserting_blank_block(self):
        editor=LiveEditor('Before\n\n___\n\nAfter');editor.show();editor.setFocus();self.app.processEvents()
        try:
            editor.setPlainText('Before\n\ntext\n\nAfter')
            cursor=editor.document().find('text');editor.setTextCursor(cursor);QTest.keyClicks(editor,'___')
            self.app.processEvents();before=editor.document().blockCount();source=editor.toPlainText()
            QTest.keyClick(editor,Qt.Key.Key_Down);QTest.qWait(60)
            self.assertEqual(editor.document().blockCount(),before)
            self.assertEqual(editor.toPlainText(),source)
            block=editor.document().firstBlock()
            while block.isValid() and not block.blockFormat().hasProperty(QTextFormat.Property.BlockTrailingHorizontalRulerWidth):block=block.next()
            self.assertTrue(block.isValid())
        finally:editor.close()
