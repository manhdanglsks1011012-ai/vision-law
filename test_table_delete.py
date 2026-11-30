import tempfile,unittest
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QTextCursor
from PyQt6.QtTest import QTest
from live_editor import LiveEditor

SOURCE='Before\n\n| A | B |\n| --- | --- |\n| X | Y |\n\nAfter'
class TableDeleteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def editor(self):
        e=LiveEditor(SOURCE);e.show();e.activateWindow();self.app.processEvents();e.setTextCursor(e.tables()[0].cellAt(1,0).firstCursorPosition());self.addCleanup(e.close);return e
    def test_select_table_delete_backspace_and_undo_redo(self):
        for key in (Qt.Key.Key_Delete,Qt.Key.Key_Backspace):
            with self.subTest(key=key):
                e=self.editor();e.table_operation('select-table');self.assertTrue(e.hasFocus());QTest.keyClick(e,key)
                self.assertFalse(e.tables());self.assertIn('Before',e.toPlainText());self.assertIn('After',e.toPlainText())
                saved=e.toPlainText();e.undo();self.assertEqual(len(e.tables()),1);self.assertIn('X',e.toPlainText());e.redo();self.assertEqual(e.toPlainText(),saved)
                self.assertFalse(LiveEditor(saved).tables())
    def test_partial_cell_and_text_selection_delete_keep_table(self):
        e=self.editor();e.table_operation('select-row');QTest.keyClick(e,Qt.Key.Key_Delete)
        table=e.tables()[0];self.assertEqual(table.rows(),1);self.assertEqual(table.columns(),2);self.assertIn('A',e.toPlainText());self.assertNotIn('X',e.toPlainText())
        cursor=table.cellAt(0,0).firstCursorPosition();cursor.movePosition(QTextCursor.MoveOperation.NextCharacter,QTextCursor.MoveMode.KeepAnchor);e.setTextCursor(cursor);QTest.keyClick(e,Qt.Key.Key_Backspace)
        self.assertEqual(len(e.tables()),1);self.assertIn('B',e.toPlainText())
    def test_context_delete_and_single_cell_table(self):
        e=LiveEditor('| A |\n| --- |\n| X |');self.addCleanup(e.close);e.setTextCursor(e.tables()[0].cellAt(0,0).firstCursorPosition());e.table_operation('select-table')
        menu=e.contextMenu();action=next(a for a in menu.actions() if a.text()=='Xóa phần đã chọn');self.assertTrue(action.isEnabled());action.trigger();self.assertFalse(e.tables());menu.deleteLater()
        e=self.editor();e.table_operation('delete');self.assertFalse(e.tables());self.assertTrue(e.hasFocus())
    def test_toolbar_selection_returns_focus_from_title_to_table(self):
        from storage import Vault
        from app import Window
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a=v.create('A');text,rev=v.read(a);v.save(a,'# A\n\n'+SOURCE,rev);w=Window(root);w.prefs.set('autosave',True);w.show();w.edit(a);doc=w.documents[a]
            try:
                doc.input.setTextCursor(doc.input.tables()[0].cellAt(0,0).firstCursorPosition());doc.title_field.setFocus();self.app.processEvents()
                doc.input.table_operation('select-table');self.assertTrue(doc.input.hasFocus());QTest.keyClick(QApplication.focusWidget(),Qt.Key.Key_Delete);self.assertFalse(doc.input.tables());self.assertEqual(doc.title_field.text(),'A')
                self.assertTrue(doc.save());doc.close();w.edit(a);self.assertFalse(w.documents[a].input.tables())
            finally:w.close()
    def test_readonly_does_not_delete(self):
        e=self.editor();e.table_operation('select-table');e.setReadOnly(True);before=e.toPlainText();e.delete_selection();e.table_operation('delete');QTest.keyClick(e,Qt.Key.Key_Delete);self.assertEqual(e.toPlainText(),before)

    def test_one_cell_table_including_empty_can_be_deleted(self):
        for value in ('text',''):
            e=LiveEditor();table=e.insert_table(1,1);self.addCleanup(e.close)
            if value:e.insertPlainText(value)
            e.table_operation('select-table');QTest.keyClick(e,Qt.Key.Key_Delete);self.assertFalse(e.tables())

    def test_selected_rows_and_columns_remove_their_borders_and_contents(self):
        from unittest.mock import patch
        source='Before\n\n| A | B | C |\n| --- | --- | --- |\n| R1 | B1 | C1 |\n| R2 | B2 | C2 |\n| R3 | B3 | C3 |\n\nAfter'
        for columns in (False,True):
            e=LiveEditor(source);self.addCleanup(e.close);table=e.tables()[0]
            if columns:
                cursor=table.cellAt(0,1).firstCursorPosition();cursor.setPosition(table.cellAt(3,2).lastCursorPosition().position(),QTextCursor.MoveMode.KeepAnchor)
            else:
                cursor=table.cellAt(1,0).firstCursorPosition();cursor.setPosition(table.cellAt(2,2).lastCursorPosition().position(),QTextCursor.MoveMode.KeepAnchor)
            e.setTextCursor(cursor);menu=e.contextMenu();next(a for a in menu.actions() if a.text()=='Xóa phần đã chọn').trigger();menu.deleteLater()
            table=e.tables()[0]
            if columns:self.assertEqual(table.columns(),1);self.assertEqual(table.rows(),4);self.assertNotIn('B1',e.toPlainText());self.assertIn('R3',e.toPlainText())
            else:self.assertEqual(table.rows(),2);self.assertNotIn('R1',e.toPlainText());self.assertNotIn('R2',e.toPlainText());self.assertIn('R3',e.toPlainText())
            saved=e.toPlainText();reopened=LiveEditor(saved);self.assertEqual(reopened.tables()[0].rows(),table.rows());self.assertEqual(reopened.tables()[0].columns(),table.columns())
            e.undo();self.assertEqual(e.tables()[0].rows(),4);self.assertEqual(e.tables()[0].columns(),3);e.redo();self.assertEqual(e.toPlainText(),saved)

    def test_partial_rectangle_asks_and_cancel_keeps_all_cells(self):
        from unittest.mock import patch
        e=LiveEditor('| A | B | C |\n| --- | --- | --- |\n| X | Y | Z |\n| M | N | O |');self.addCleanup(e.close);table=e.tables()[0]
        cursor=table.cellAt(0,0).firstCursorPosition();cursor.setPosition(table.cellAt(1,1).lastCursorPosition().position(),QTextCursor.MoveMode.KeepAnchor);e.setTextCursor(cursor);before=e.toPlainText()
        with patch('live_editor.QInputDialog.getItem',return_value=('',False)):e.delete_selection()
        self.assertEqual(e.toPlainText(),before)
        with patch('live_editor.QInputDialog.getItem',side_effect=lambda *args:(args[3][0],True)):e.delete_selection()
        self.assertEqual(e.tables()[0].rows(),1);self.assertIn('M',e.toPlainText())

    def test_explicit_clear_contents_still_keeps_rows_and_columns(self):
        e=self.editor();e.table_operation('select-row');menu=e.contextMenu()
        next(a for a in menu.actions() if a.text().startswith('Chỉ xóa nội dung')).trigger();menu.deleteLater()
        self.assertEqual(e.tables()[0].rows(),2);self.assertEqual(e.tables()[0].columns(),2);self.assertNotIn('X',e.toPlainText())
