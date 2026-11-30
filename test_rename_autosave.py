import tempfile,unittest
from unittest.mock import patch
from PyQt6.QtWidgets import QApplication,QMessageBox
from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
from app import Window
from storage import Vault
from card_visuals import details

class RenameAutosaveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def test_autosave_does_not_rename_while_typing_title(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);name=v.create('Original');w=Window(root);w.prefs.set('autosave',True);w.show();w.edit(name);doc=w.documents[name]
            try:
                doc.title_field.setFocus();self.app.processEvents();self.assertTrue(doc.title_field.hasFocus())
                doc.title_field.setText('Bẫy');doc.input.insertPlainText('Nội dung cần giữ')
                with patch('app.QMessageBox.warning') as warning:
                    doc.autosave_timer.timeout.emit();warning.assert_not_called()
                self.assertEqual(doc.name,name);self.assertEqual(doc.title_field.text(),'Bẫy');self.assertIn('Nội dung cần giữ',v.read(name)[0])
                QTest.keyClick(doc.title_field,Qt.Key.Key_Return);self.app.processEvents()
                self.assertEqual(doc.name,'Bẫy.md');self.assertTrue(v.path('Bẫy.md').exists())
            finally:
                doc.title_field.setText('Bẫy');doc.save();w.close()
    def test_invalid_or_duplicate_draft_stays_editable_and_body_is_saved(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);name=v.create('A');v.create('Existing');w=Window(root);w.prefs.set('autosave',True);w.edit(name);doc=w.documents[name]
            try:
                with patch('app.QMessageBox.warning') as warning:
                    for title in ('','Bẫy.','A/B','Existing'):
                        doc.title_field.setText(title);doc.input.setPlainText('Bản nháp '+title)
                        self.assertFalse(doc.save(automatic=True));self.assertEqual(doc.name,name)
                        self.assertEqual(doc.title_field.text(),title);self.assertIn('Bản nháp '+title,v.read(name)[0])
                        self.assertEqual(details(v.read(name)[0],name)[0],'A')
                    warning.assert_not_called()
                doc.title_field.setText('Bẫy');self.assertTrue(doc.save());self.assertEqual(doc.name,'Bẫy.md')
            finally:
                doc.title_field.setText('Bẫy');doc.save();w.close()
