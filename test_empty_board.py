import tempfile,unittest
from unittest.mock import patch
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication
from PyQt6.QtTest import QTest
from app import Window
from storage import Vault
from boards import Boards

class EmptyBoardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def test_last_tab_shows_picker_without_creating_files_and_reopens_saved_board(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a=v.create('A');w=Window(root);w.show()
            try:
                identity=w.active_board;files=set(w.boards.files());count=len(w.boards.data['boards']);w.close_tab(0)
                self.assertIsNone(w.active_board);self.assertEqual(w.tabs.count(),0);self.assertTrue(w.empty_board_page.isVisible());self.assertFalse(w.board.cards);self.assertEqual(len(w.boards.data['boards']),count);self.assertEqual(set(w.boards.files()),files)
                self.assertEqual(Boards(v).data['open'],[]);self.assertIsNone(Boards(v).data['active'])
                w.reload(preserve_documents=True);self.assertIsNone(w.active_board);self.assertTrue(w.empty_board_page.isVisible());self.assertIsNone(w.board.history.key)
                label='1. '+w.boards.get(identity)['name']
                with patch('app.QInputDialog.getItem',return_value=(label,True)):QTest.mouseClick(w.empty_board_page.open_button,Qt.MouseButton.LeftButton)
                self.assertEqual(w.active_board,identity);self.assertEqual(w.tabs.count(),1);self.assertFalse(w.empty_board_page.isVisible());self.assertIn(a,w.board.cards);self.assertEqual(set(w.boards.files()),files)
            finally:w.close()
    def test_closing_one_of_two_tabs_keeps_other_and_last_close_persists_on_restart(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);w=Window(root);w.show();first=w.active_board;second=w.boards.create('Second');w.show_board(second);w.rebuild_tabs()
            try:
                w.close_tab(1);self.assertEqual(w.active_board,first);self.assertFalse(w.empty_board_page.isVisible());w.close_tab(0)
            finally:w.close()
            w=Window(root);w.show()
            try:
                self.assertIsNone(w.active_board);self.assertTrue(w.empty_board_page.isVisible());self.assertEqual(w.tabs.count(),0);self.assertEqual(len(w.boards.data['boards']),2)
            finally:w.close()
