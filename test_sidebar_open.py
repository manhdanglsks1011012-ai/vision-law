import tempfile,unittest,copy
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
from app import Window
from storage import Vault

class SidebarOpenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def test_click_and_enter_open_notes_without_adding_to_board(self):
        with tempfile.TemporaryDirectory() as root:
            vault=Vault(root);a=vault.create('A');b=vault.create('B');w=Window(root);w.show();w.prefs.set('autosave',True)
            try:
                identity=w.boards.create('Empty');w.show_board(identity);w.reload(preserve_documents=True);self.app.processEvents()
                before=copy.deepcopy(w.boards.get(identity)['positions']);center=w.board.mapToScene(w.board.viewport().rect().center())
                item=w.tree_items[a];w.list.scrollToItem(item);self.app.processEvents();QTest.mouseClick(w.list.viewport(),Qt.MouseButton.LeftButton,pos=w.list.visualItemRect(item).center())
                self.assertIn(a,w.documents);self.assertNotIn(a,w.board.cards);self.assertEqual(w.boards.get(identity)['positions'],before)
                w.show_board_page();w.list.setCurrentItem(w.tree_items[b]);w.list.setFocus();QTest.keyClick(w.list,Qt.Key.Key_Return)
                self.assertIn(b,w.documents);self.assertNotIn(b,w.board.cards);self.assertEqual(w.boards.get(identity)['positions'],before)
                self.assertEqual(w.board.mapToScene(w.board.viewport().rect().center()),center)
                w.add_to_board([a]);self.assertIn(a,w.board.cards);self.assertIn(a,w.boards.get(identity)['positions'])
            finally:w.close()
