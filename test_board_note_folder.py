import tempfile,unittest
from PyQt6.QtCore import QPointF
from PyQt6.QtWidgets import QApplication,QPushButton
from app import Window
from storage import Vault

class BoardNoteFolderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def test_board_creation_uses_current_board_folder_not_preferences(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);v.create_folder('Luật');v.create_folder('Dân sự','Luật');v.create_folder('Khác')
            w=Window(root);w.prefs.set('autosave',True);w.show()
            try:
                board=w.boards.create('Dân sự','Luật/Dân sự');w.show_board(board);w.vault_pref('new_folder','')
                w.set_vault_pref('new_folder','Khác')
                name=w.create_at(QPointF(420,310))
                self.assertEqual(name,'Luật/Dân sự/Chưa đặt tên.md');self.assertTrue(v.path(name).exists())
                self.assertEqual(w.board.cards[name].pos(),QPointF(420,310));self.assertIn(name,w.boards.get(board)['positions'])
                self.assertEqual(w.vault_pref('new_folder',''),'Khác')
                w.show_board_page()
                button=next(b for b in w.findChildren(QPushButton) if b.toolTip()=='Tạo ghi chú mới');button.click()
                self.assertTrue(v.path('Luật/Dân sự/Chưa đặt tên 1.md').exists())
                root_board=w.boards.create('Gốc');w.show_board(root_board);w.set_vault_pref('new_folder','@selected')
                name=w.create_at(QPointF(100,100));self.assertEqual(name,'Chưa đặt tên.md');self.assertTrue(v.path(name).exists())
                # Explicit file explorer creation continues to respect its chosen folder.
                name=w.create_in_folder('Khác');self.assertEqual(name,'Khác/Chưa đặt tên.md')
            finally:w.close()
