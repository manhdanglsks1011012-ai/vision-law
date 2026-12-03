import unittest
from PyQt6.QtWidgets import QApplication,QTextEdit
from PyQt6.QtGui import QTextCursor
from live_editor import LiveEditor,hide_wikilinks
from reading_view import render_markdown,document_tables

SOURCE='| Nhóm | Biện pháp |\n|---|---|\n| Tài sản | Cầm cố |\n| | Đặt cọc |\n| | Ký cược |'
class TableMergingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def editor(self,source=SOURCE):
        e=LiveEditor(source);self.addCleanup(e.close);return e
    def select(self,e,r,c,rr,cc):
        t=e.tables()[0];cursor=t.cellAt(r,c).firstCursorPosition();cursor.setPosition(t.cellAt(rr,cc).lastCursorPosition().position(),QTextCursor.MoveMode.KeepAnchor);e.setTextCursor(cursor)
    def test_vertical_merge_roundtrip_reading_and_history(self):
        e=self.editor();self.select(e,1,0,3,0);e.table_operation('merge');saved=e.toPlainText()
        self.assertEqual(e.tables()[0].cellAt(1,0).rowSpan(),3)
        self.assertEqual(saved.count('Tài sản'),1)
        self.assertEqual(hide_wikilinks(saved)[0],saved)
        e.undo();self.assertEqual(e.tables()[0].cellAt(1,0).rowSpan(),1)
        e.redo();self.assertEqual(e.tables()[0].cellAt(1,0).rowSpan(),3)
        e.setPlainText(saved);self.assertEqual(saved,e._serialize())
        view=QTextEdit();self.addCleanup(view.close);render_markdown(view,saved)
        self.assertEqual(document_tables(view.document())[0].cellAt(1,0).rowSpan(),3)
        e.setTextCursor(e.tables()[0].cellAt(1,0).firstCursorPosition());e.table_operation('split')
        self.assertEqual(e.tables()[0].cellAt(1,0).rowSpan(),1)
        self.assertIn('Tài sản',e.toPlainText());e.undo();self.assertEqual(e.tables()[0].cellAt(1,0).rowSpan(),3)
    def test_rectangular_merge_preserves_all_text_and_formats(self):
        e=self.editor('| A | B |\n|---|---|\n| **one** | two |\n| three | four |')
        self.select(e,1,0,2,1);e.table_operation('merge');saved=e.toPlainText()
        for text in ('one','two','three','four'):self.assertEqual(saved.split('<!--')[0].count(text),1)
        self.assertIn('**one',saved)
        e.setPlainText(saved);cell=e.tables()[0].cellAt(1,0)
        self.assertEqual((cell.rowSpan(),cell.columnSpan()),(2,2));self.assertEqual(saved,e._serialize())
    def test_menu_requires_selected_cells_and_split_is_available(self):
        e=self.editor();e.setTextCursor(e.tables()[0].cellAt(1,0).firstCursorPosition())
        menu=e.table_menu();self.assertFalse(next(a for a in menu.actions() if a.text()=='Gộp ô đã chọn').isEnabled());menu.deleteLater()
        self.select(e,1,0,3,0);e.table_operation('merge');menu=e.table_menu()
        self.assertTrue(next(a for a in menu.actions() if a.text()=='Tách ô đã gộp').isEnabled());menu.deleteLater()
    def test_bad_metadata_is_ignored(self):
        e=self.editor(SOURCE+'\n<!-- vision-law-table-spans: [{"cells":[{"row":1,"column":0,"rows":999999,"columns":1}]}] -->')
        self.assertEqual(e.tables()[0].cellAt(1,0).rowSpan(),1)
