import unittest
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QMimeData,QPoint
from PyQt6.QtGui import QTextCursor,QTextLength
from PyQt6.QtTest import QTest
from live_editor import LiveEditor
from reading_view import table_column_weights

class TableEditingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def test_multiline_cells_keep_all_columns_and_rows_after_saving(self):
        editor=LiveEditor('| A<br>B | C<br />D |\n|---|---|\n| E<br>F | G |')
        try:
            for _ in range(2):
                table=editor.tables()[0]
                values=[]
                for row in range(2):
                    for column in range(2):
                        cell=table.cellAt(row,column)
                        cursor=cell.firstCursorPosition()
                        cursor.setPosition(cell.lastCursorPosition().position(),QTextCursor.MoveMode.KeepAnchor)
                        values.append(cursor.selectedText().replace('\u2028','\n'))
                self.assertEqual(values,['A\nB','C\nD','E\nF','G'])
                editor._dirty=True
                editor.setPlainText(editor.toPlainText())
        finally:
            editor.close()
    def editor(self,text=''):
        e=LiveEditor(text);e.resize(650,360);e.show();self.app.processEvents();self.addCleanup(e.close);return e
    def test_hover_zero_width_columns_never_divides_by_zero(self):
        e=self.editor('| A | B |\n|---|---|\n| One | Two |');table=e.tables()[0]
        blocked=e.blockSignals(True);fmt=table.format();fmt.setColumnWidthConstraints([QTextLength(QTextLength.Type.VariableLength,0)]*2);table.setFormat(fmt);e.blockSignals(blocked)
        self.assertEqual(table_column_weights(table),[1,1])
        rect=e.document().documentLayout().frameBoundingRect(table)
        point=QPoint(round(rect.center().x()),round(rect.center().y()))
        e._table_boundary(point);QTest.mouseMove(e.viewport(),point)
        # Editing, serializing and reopening also repairs zero widths.
        e.setTextCursor(table.cellAt(1,0).lastCursorPosition());e.insertPlainText('!');source=e.toPlainText()
        e.setPlainText(source);self.assertTrue(all(v>0 for v in table_column_weights(e.tables()[0])))
    def test_markdown_paste_becomes_editable_table_immediately_and_undo_redo(self):
        e=self.editor();mime=QMimeData();mime.setText('| Tên | Nội dung |\n|---|---|\n| A | Một câu giải thích dài |')
        e.insertFromMimeData(mime);self.assertEqual(len(e.tables()),1);table=e.tables()[0]
        self.assertEqual(table.columns(),2);self.assertEqual(table.rows(),2);self.assertNotIn('|---|',e.visibleText());self.assertGreater(table.format().border(),0)
        source=e.toPlainText();e.undo();self.assertFalse(e.tables());e.redo();self.assertEqual(len(e.tables()),1);self.assertEqual(e.toPlainText(),source)
        table=e.tables()[0];e.setTextCursor(table.cellAt(1,0).lastCursorPosition());e.insertPlainText(' edited');self.assertIn('A edited',e.toPlainText())
    def test_html_paste_gets_valid_widths_and_visible_grid_without_read_mode(self):
        e=self.editor();mime=QMimeData();mime.setText('A\tB\nOne\tTwo');mime.setHtml('<table><tr><th>A</th><th>B</th></tr><tr><td>One</td><td>Two</td></tr></table>')
        e.insertFromMimeData(mime);table=e.tables()[0]
        self.assertEqual([v.rawValue() for v in table.format().columnWidthConstraints()],[50,50]);self.assertGreater(table.format().border(),0)
        source=e.toPlainText();e.undo();e.redo();self.assertEqual(e.toPlainText(),source);self.assertGreater(e.tables()[0].format().border(),0)

    def test_rich_table_with_link_and_footnote_text_stays_a_table(self):
        e=self.editor();mime=QMimeData()
        mime.setText('Tên\tNguồn\nLuật\t[Xem](https://example.com)[^1]')
        mime.setHtml('<p>Trước bảng</p><table><tr><th>Tên</th><th>Nguồn</th></tr><tr><td>Luật</td><td><a href="https://example.com">Xem</a></td></tr></table><p>Sau bảng</p>')
        e.insertFromMimeData(mime)
        self.assertEqual(len(e.tables()),1);self.assertEqual(e.tables()[0].columns(),2)
        self.assertIn('Trước bảng',e.visibleText());self.assertIn('Sau bảng',e.visibleText());self.assertNotIn('[Xem]',e.visibleText())
        source=e.toPlainText();self.assertIn('[Xem](https://example.com)',source)
        e.undo();self.assertFalse(e.tables());e.redo();self.assertEqual(len(e.tables()),1);self.assertEqual(e.toPlainText(),source)
