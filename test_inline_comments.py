import unittest
import tempfile
from unittest.mock import patch

from PyQt6.QtCore import QPoint, QRect, Qt
from PyQt6.QtGui import QFont, QInputMethodEvent, QTextCursor
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QMessageBox

from inline_comments import comment_suffix, split_comments
from live_editor import LiveEditor
from app import Window
from storage import Vault


class InlineCommentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_comment_and_formatting_coexist_on_same_selection_after_reload(self):
        editor=LiveEditor('Format this phrase.')
        editor.resize(600,320)
        editor.show()
        try:
            editor.setTextCursor(editor.document().find('this phrase'))
            ui=editor.inline_comments
            ui.show_toolbar()
            for marker in ('**','*','=='):
                ui.format(marker)
                self.assertTrue(ui.toolbar.isVisible())
            ui.format(None)
            ui.field.setPlainText('Comment on styled text')
            ui.save()
            editor.setPlainText(editor.toPlainText())
            cursor,comment=ui.records[0]
            self.assertEqual(cursor.selectedText(),'this phrase')
            self.assertEqual(comment,'Comment on styled text')
            fmt=cursor.charFormat()
            self.assertGreaterEqual(fmt.fontWeight(),QFont.Weight.Bold)
            self.assertTrue(fmt.fontItalic())
            highlight=fmt.background().color()
            self.assertEqual(highlight.name(),'#665522')
            indicator=next(ui.accents()).format.background().color()
            self.assertNotEqual(indicator,highlight)
            self.assertGreater(indicator.red(),indicator.blue())
        finally:
            editor.close()

    def test_reopen_recovers_comment_when_markdown_shifts_repeated_quote(self):
        body='**Lead** explicitly first. *Italic* and ==highlight==.\n\n'+'Other words '*8+'explicitly second.'
        source=body+comment_suffix([{'start':9,'end':19,'quote':'explicitly','body':'First only'}])
        editor=LiveEditor(source)
        self.assertEqual(editor.inline_comments.records[0][0].selectionStart(),5)
        editor.show()
        try:
            editor.setFocus()
            self.app.processEvents()
            editor.refresh_cursor_blocks()
            self.assertEqual(editor.inline_comments.records[0][0].selectedText(),'explicitly')
            self.assertIn('Italic and highlight',editor.visibleText())
            self.assertNotIn('**',editor.visibleText())
            self.assertNotIn('==',editor.visibleText())
        finally:
            editor.close()

    def test_switch_tab_and_close_save_unsubmitted_comment(self):
        with tempfile.TemporaryDirectory() as root:
            vault=Vault(root)
            first=vault.create('First')
            second=vault.create('Second')
            window=Window(root)
            window.show()
            try:
                window.edit(first)
                window.edit(second)
                window.edit(first)
                doc=window.documents[first]
                doc.input.setPlainText('A selected phrase')
                doc.input.setTextCursor(doc.input.document().find('selected phrase'))
                ui=doc.input.inline_comments
                ui.format(None)
                ui.field.setPlainText('First draft')
                window.edit(second)
                window.edit(first)
                self.assertTrue(ui.popup.isVisible())
                self.assertEqual(ui.field.toPlainText(),'First draft')
                ui.field.setPlainText('Completed after switching tabs')
                self.assertTrue(window.close())
                self.assertEqual(split_comments(vault.read(first)[0])[1][0]['body'],
                                 'Completed after switching tabs')
                reopened=Window(root)
                reopened.show()
                try:
                    reopened.restore_workspace()
                    self.app.processEvents()
                    restored=reopened.documents[first].input.inline_comments.records
                    self.assertEqual(restored[0][0].selectedText(),'selected phrase')
                    self.assertEqual(restored[0][1],'Completed after switching tabs')
                finally:
                    reopened.close()
            finally:
                if window.isVisible():window.close()

    def test_hover_keeps_popup_open_across_lines_of_same_comment(self):
        editor=LiveEditor('First marked line\nSecond marked line')
        editor.resize(580,340)
        editor.show()
        try:
            cursor=QTextCursor(editor.document())
            cursor.select(QTextCursor.SelectionType.Document)
            ui=editor.inline_comments
            ui.records.append((cursor,'Comment'))
            first=editor.document().find('First')
            second=editor.document().find('Second')
            ui.hover(editor.cursorRect(first).center())
            self.assertTrue(ui.popup.isVisible())
            ui.popup.move(240,120)
            geometry=ui.popup.geometry()
            pointer=editor.viewport().mapToGlobal(editor.cursorRect(second).center())
            with patch('inline_comments.QCursor.pos',return_value=pointer):
                ui.dismiss_if_outside()
            self.assertTrue(ui.popup.isVisible())
            self.assertEqual(ui.popup.geometry(),geometry)
        finally:
            editor.close()

    def test_selection_comment_roundtrip_and_direct_edit(self):
        editor = LiveEditor('Some legal terminology.')
        editor.resize(500,300)
        editor.show()
        try:
            cursor = editor.document().find('legal terminology')
            editor.setTextCursor(cursor)
            ui = editor.inline_comments
            ui.show_toolbar()
            self.assertTrue(ui.toolbar.isVisible())
            ui.format(None)
            self.assertTrue(ui.popup.isVisible())
            ui.field.setPlainText('Original comment')
            ui.save()
            self.assertTrue(ui.popup.isVisible())
            self.assertTrue(ui.field.isReadOnly())
            source = editor.toPlainText()
            body, records = split_comments(source)
            self.assertEqual(body,'Some legal terminology.')
            self.assertEqual(records[0]['quote'],'legal terminology')
            self.assertEqual(records[0]['body'],'Original comment')
            self.assertTrue(editor.extraSelections())

            editor.undo()
            self.assertFalse(split_comments(editor.toPlainText())[1])
            editor.redo()
            editor.setPlainText(source)
            cursor = QTextCursor(editor.document())
            cursor.setPosition(7)
            editor.setTextCursor(cursor)
            point = editor.cursorRect(cursor).center()
            ui.hover(point)
            self.assertTrue(ui.popup.isVisible())
            self.assertEqual(ui.field.toPlainText(),'Original comment')
            ui.begin_edit()
            ui.field.setPlainText('Edited comment')
            ui.save()
            self.assertEqual(split_comments(editor.toPlainText())[1][0]['body'],'Edited comment')
        finally:
            editor.close()

    def test_click_outside_prompts_before_saving_or_discarding(self):
        editor=LiveEditor('A selected phrase')
        editor.resize(620,440)
        editor.show()
        try:
            ui=editor.inline_comments
            editor.setTextCursor(editor.document().find('selected phrase'))
            ui.format(None)
            ui.field.setPlainText('Draft')
            outside=QPoint(550,400)
            buttons=QMessageBox.StandardButton
            with patch('inline_comments.QMessageBox.question',return_value=buttons.Cancel) as prompt:
                QTest.mouseClick(editor.viewport(),Qt.MouseButton.LeftButton,pos=outside)
                prompt.assert_called_once()
            self.assertTrue(ui.editing)
            self.assertFalse(split_comments(editor.toPlainText())[1])
            with patch('inline_comments.QMessageBox.question',return_value=buttons.Save):
                QTest.mouseClick(editor.viewport(),Qt.MouseButton.LeftButton,pos=outside)
            self.assertFalse(ui.editing)
            self.assertTrue(ui.popup.isVisible())
            self.assertEqual(split_comments(editor.toPlainText())[1][0]['body'],'Draft')
            ui.begin_edit()
            ui.field.setPlainText('Discard this change')
            with patch('inline_comments.QMessageBox.question',return_value=buttons.Discard):
                QTest.mouseClick(editor.viewport(),Qt.MouseButton.LeftButton,pos=outside)
            self.assertFalse(ui.popup.isVisible())
            self.assertEqual(split_comments(editor.toPlainText())[1][0]['body'],'Draft')
        finally:
            editor.close()

    def test_comment_ime_prompt_wrap_and_placement_near_bottom_right(self):
        editor = LiveEditor('legal terminology')
        editor.resize(540,330)
        editor.show()
        try:
            viewport = editor.viewport()
            area = QRect(viewport.mapTo(editor,viewport.rect().topLeft()),viewport.size())
            ui = editor.inline_comments
            ui.show_popup(editor.document().find('legal terminology'),None,area.bottomRight())
            self.app.processEvents()
            self.assertTrue(area.contains(ui.popup.geometry()))
            self.assertLess(ui.popup.geometry().bottom(),area.bottom())
            self.app.sendEvent(ui.field,QInputMethodEvent('đ',[]))
            self.assertEqual(ui.field.toPlainText(),'')
            self.assertEqual(ui.field.placeholderText(),'')
            self.app.sendEvent(ui.field,QInputMethodEvent('',[]))
            self.assertEqual(ui.field.placeholderText(),ui.field.PROMPT)
            ui.field.setPlainText('Bình luận dài tự động xuống dòng. '*100)
            self.app.processEvents()
            self.assertGreater(ui.field.document().firstBlock().layout().lineCount(),1)
            self.assertGreater(ui.field.height(),75)
            self.assertGreater(ui.field.verticalScrollBar().maximum(),0)
            self.assertTrue(area.contains(ui.popup.geometry()))
        finally:
            editor.close()

    def test_preview_grows_to_show_multiple_lines_before_scrolling(self):
        from theme import STYLE

        editor=LiveEditor('Selected phrase')
        editor.setStyleSheet(STYLE)
        editor.resize(560,440)
        editor.show()
        try:
            ui=editor.inline_comments
            cursor=editor.document().find('Selected phrase')
            ui.show_popup(cursor,'One line',editor.rect().center())
            self.app.processEvents()
            minimum=ui.field.height()
            ui.show_popup(cursor,'First line\nSecond line\nThird line\nFourth line',editor.rect().center())
            self.app.processEvents()
            self.assertGreater(ui.field.height(),minimum)
            self.assertEqual(ui.field.verticalScrollBar().maximum(),0)
            ui.show_popup(cursor,'A wrapped comment '*200,editor.rect().center())
            self.app.processEvents()
            self.assertGreater(ui.field.verticalScrollBar().maximum(),0)
            self.assertLessEqual(ui.field.height(),340)
            self.assertTrue(editor.rect().contains(ui.popup.geometry()))
        finally:
            editor.close()
