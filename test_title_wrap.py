import tempfile,unittest
from unittest.mock import patch
from PyQt6.QtWidgets import QApplication,QMessageBox
from PyQt6.QtCore import Qt,QMimeData
from PyQt6.QtTest import QTest
from title_edit import TitleEdit
from app import Window
from storage import Vault
from theme import STYLE

class TitleWrapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def test_wrap_grows_and_shrinks_without_source_newlines(self):
        title='Điều 27. Nhiệm vụ, quyền hạn của Văn phòng thi hành án dân sự'
        field=TitleEdit(title);field.setObjectName('inlineNoteTitle');field.setStyleSheet(STYLE);field.setTextMargins(24,0,24,0);field.resize(400,field.height());field.show();self.app.processEvents()
        try:
            self.assertGreater(field.document().firstBlock().layout().lineCount(),1);height=field.height();self.assertEqual(field.text(),title)
            field.resize(1000,height);self.app.processEvents();self.assertLess(field.height(),height);self.assertEqual(field.text(),title)
            mime=QMimeData();mime.setText('Tên\nmới');field.selectAll();field.insertFromMimeData(mime);self.assertEqual(field.text(),'Tên mới')
        finally:field.close()
    def test_enter_renames_long_wrapped_title_and_keeps_focus(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a=v.create('A');w=Window(root);w.setStyleSheet(STYLE);w.show();w.edit(a);doc=w.documents[a];w.prefs.set('autosave',True)
            try:
                field=doc.title_field;title='Điều 27. Nhiệm vụ, quyền hạn của Văn phòng thi hành án dân sự';field.setText(title);field.setFocus();self.app.processEvents()
                self.assertGreater(field.document().firstBlock().layout().lineCount(),1)
                QTest.keyClick(field,Qt.Key.Key_Return);self.app.processEvents()
                self.assertEqual(doc.name,title+'.md');self.assertTrue(v.path(doc.name).exists());self.assertEqual(field.text(),title);self.assertTrue(field.hasFocus())
            finally:
                with patch('app.QMessageBox.question',return_value=QMessageBox.StandardButton.Discard):w.close()
