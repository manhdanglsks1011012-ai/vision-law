"""Rename bursts with a populated board history, without touching user vaults."""
import tempfile,unittest
from pathlib import Path
from PyQt6.QtWidgets import QApplication
from app import Window
from storage import Vault

class RenameResponsivenessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def test_rapid_title_renames_keep_history_references_and_draft(self):
        with tempfile.TemporaryDirectory() as root:
            for i in range(160):
                (Path(root)/f'Note {i}.md').write_text(f'# Note {i}\n\n[[Note 0]]\n',encoding='utf-8')
            w=Window(root);w.show();self.app.processEvents();w.prefs.set('autosave',True)
            try:
                board=w.board;h=board.history
                for i in range(90):board.cards['Note 1.md'].setPos(i*10,400);h.commit()
                w.edit('Note 0.md');doc=w.documents['Note 0.md'];doc.input.insertPlainText('Bản nháp cần giữ')
                for title in ('Tên mới','Tên mới dài hơn','Đăng ký tài sản','Tên cuối'):
                    doc.title_field.setText(title);doc.finish_title()
                    self.assertEqual(doc.name,title+'.md');self.assertIsNotNone(h.key)
                    self.assertIn('Bản nháp cần giữ',w.vault.read(doc.name)[0])
                    self.assertIn('[['+title+']]',w.vault.read('Note 159.md')[0])
                    self.app.processEvents()
                w.show_board_page();board.cards['Note 1.md'].setPos(333,444);h.commit()
                self.assertTrue(h.step(-1));self.assertEqual(board.cards['Note 1.md'].x(),890)
                self.assertIn('Tên cuối.md',board.cards)
                for states,index in h.entries.values():
                    self.assertTrue(all('Tên cuối.md' in s['data']['positions'] and 'Note 0.md' not in s['data']['positions'] for s in states))
            finally:w.close()
