import unittest
from PyQt6.QtWidgets import QApplication,QTextEdit
from PyQt6.QtGui import QTextCursor
from PyQt6.QtCore import Qt, QMimeData
from PyQt6.QtTest import QTest
from live_editor import LiveEditor
from reading_view import render_markdown
from table_spacing import TABLE_SPACER

TABLE='| A | B |\n| --- | --- |\n| X | Y |'


class TableSpacingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def blanks(self,e):
        found=[];block=e.document().firstBlock()
        while block.isValid():
            if not block.text() and not QTextCursor(block).currentTable() and not block.blockFormat().property(TABLE_SPACER):found.append(block)
            block=block.next()
        return found
    def serialize(self,e):e._dirty=True;e._source_cache=None;return e.toPlainText()
    def test_insertion_line_is_not_saved_as_an_extra_blank(self):
        for paste in (False, True):
            for intentional_blanks in (0, 1):
                with self.subTest(paste=paste, blanks=intentional_blanks):
                    editor=LiveEditor('**Bảng tóm tắt**')
                    editor.moveCursor(QTextCursor.MoveOperation.End)
                    QTest.keyClick(editor,Qt.Key.Key_Return)
                    if intentional_blanks:
                        editor.insertPlainText('\n')
                    if paste:
                        mime=QMimeData()
                        mime.setText(TABLE)
                        editor.insertFromMimeData(mime)
                    else:
                        editor.insert_table(2,2)
                    saved=editor.toPlainText()
                    self.assertTrue(saved.startswith('**Bảng tóm tắt**'+'\n'*(2+intentional_blanks)+'|'))
                    for _ in range(2):
                        reopened=LiveEditor(saved)
                        table=reopened.tables()[0]
                        block=reopened.document().findBlock(table.firstPosition()).previous()
                        count=0
                        while block.isValid() and not block.text():
                            if not block.blockFormat().property(TABLE_SPACER):count+=1
                            block=block.previous()
                        self.assertEqual(count,intentional_blanks)
                        saved=self.serialize(reopened)
                        reopened.close()
                    editor.close()
    def test_table_separator_is_not_an_extra_visible_paragraph(self):
        for source in (TABLE,'Before\n\n'+TABLE+'\n\nAfter'):
            with self.subTest(source=source):
                e=LiveEditor(source);self.assertEqual(len(self.blanks(e)),0)
                block=e.document().firstBlock()
                while block.isValid():
                    if block.blockFormat().property(TABLE_SPACER):self.assertEqual(block.blockFormat().lineHeight(),1)
                    block=block.next()
                saved=self.serialize(e)
                for _ in range(5):
                    e=LiveEditor(saved);self.assertEqual(len(self.blanks(e)),0);self.assertEqual(self.serialize(e),saved)
    def test_deleting_actual_blank_above_and_below_persists_and_undoes(self):
        e=LiveEditor('Before\n\n\n'+TABLE+'\n\n\nAfter');e.show();self.addCleanup(e.close)
        self.assertEqual(len(self.blanks(e)),2)
        for key in (Qt.Key.Key_Backspace,Qt.Key.Key_Delete):
            block=self.blanks(e)[0];e.setTextCursor(QTextCursor(block));before=e.toPlainText()
            QTest.keyClick(e,key);self.assertEqual(len(self.blanks(e)),1 if key==Qt.Key.Key_Backspace else 0)
            saved=e.toPlainText();reloaded=LiveEditor(saved);self.assertEqual(len(self.blanks(reloaded)),len(self.blanks(e)))
            e.undo();self.assertEqual(e.toPlainText(),before);e.redo();self.assertEqual(e.toPlainText(),saved)
        self.assertEqual(len(e.tables()),1);self.assertIn('X',e.toPlainText());self.assertEqual(len(self.blanks(LiveEditor(e.toPlainText()))),0)
    def test_intentional_blank_lines_survive_multiple_reopens(self):
        e=LiveEditor('Before\n\n\n\n'+TABLE+'\n\n\nAfter');self.assertEqual(len(self.blanks(e)),3)
        saved=self.serialize(e)
        for _ in range(4):
            e=LiveEditor(saved);self.assertEqual(len(self.blanks(e)),3);self.assertEqual(self.serialize(e),saved)
    def test_reading_view_and_two_tables_keep_the_same_spacing(self):
        source='Before\n\n'+TABLE+'\n\n'+TABLE+'\n\nAfter'
        e=LiveEditor(source);self.assertEqual(len(e.tables()),2);self.assertEqual(len(self.blanks(e)),0)
        saved=self.serialize(e);view=QTextEdit();render_markdown(view,saved)
        self.assertEqual(len(self.blanks(view)),0);self.assertEqual(len(LiveEditor(saved).tables()),2)
    def test_enter_next_to_table_can_create_real_blank_paragraphs(self):
        e=LiveEditor('Before\n\n'+TABLE);c=e.document().find('Before');c.clearSelection();c.movePosition(QTextCursor.MoveOperation.EndOfBlock);e.setTextCursor(c)
        QTest.keyClick(e,Qt.Key.Key_Return);self.assertGreater(len(self.blanks(e)),0)
        self.assertEqual(len(self.blanks(LiveEditor(e.toPlainText()))),len(self.blanks(e)))

    def test_horizontal_rule_after_table_is_never_treated_as_empty_spacing(self):
        e=LiveEditor('Before\n\n'+TABLE+'\n\n---\n\nAfter')
        saved=self.serialize(e);self.assertIn('\n---\n',saved)
        for _ in range(3):
            e=LiveEditor(saved);self.assertEqual(self.serialize(e),saved)

    def test_vault_save_close_and_reopen_keeps_deleted_spacing(self):
        import tempfile
        from storage import Vault
        from app import Window
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);name=v.create('A');text,revision=v.read(name)
            v.save(name,'# A\n\nBefore\n\n\n'+TABLE+'\n\n\nAfter',revision)
            w=Window(root);w.prefs.set('autosave',True);w.show();w.edit(name);doc=w.documents[name]
            try:
                self.assertEqual(len(self.blanks(doc.input)),2)
                while self.blanks(doc.input):
                    doc.input.setTextCursor(QTextCursor(self.blanks(doc.input)[0]));QTest.keyClick(doc.input,Qt.Key.Key_Backspace)
                self.assertTrue(doc.save());saved=v.read(name)[0];doc.close();w.edit(name);reopened=w.documents[name]
                self.assertEqual(len(self.blanks(reopened.input)),0);self.assertEqual(len(reopened.input.tables()),1)
                self.assertTrue(reopened.save());self.assertEqual(v.read(name)[0],saved)
            finally:w.close()
