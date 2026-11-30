import tempfile,unittest
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QTextCursor
from app import Window
from storage import Vault

class NoteAlignmentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def test_header_alignment_and_long_summary_returns_to_start_on_blur(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a=v.create('A');w=Window(root);w.show();w.prefs.set('autosave',True);w.edit(a);doc=w.documents[a];self.app.processEvents()
            try:
                for field in (doc.title_field,doc.summary_field):
                    self.assertEqual(field.textMargins().left(),24);self.assertTrue(field.alignment()&Qt.AlignmentFlag.AlignLeft)
                self.assertEqual(doc.input.document().documentMargin(),24)
                summary='Câu hỏi: '+('Phân tích nguyên tắc bảo đảm quyền và lợi ích. '*30)
                doc.summary_field.setFocus();doc.summary_field.setText(summary);doc.summary_field.setCursorPosition(len(summary));doc.input.setFocus();self.app.processEvents()
                self.assertEqual(doc.summary_field.cursorPosition(),0);self.assertEqual(doc.summary_field.text(),summary)
                doc.save();self.assertEqual(doc.summary_field.text(),summary)
            finally:w.close()
