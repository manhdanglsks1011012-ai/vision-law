import copy,tempfile,unittest
from unittest.mock import patch
from PyQt6.QtCore import Qt,QPoint
from PyQt6.QtWidgets import QApplication
from PyQt6.QtTest import QTest
from app import Window,Card
from storage import Vault
from boards import Boards

class BoardViewModeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def test_view_mode_locks_board_edits_but_allows_reading_and_tiers(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a,b,c=[v.create(n) for n in ('A','B','C')];w=Window(root);w.show();w.prefs.set('autosave',True)
            try:
                board=w.board;w.add_connection(a,b,'right','left');w.fit();self.app.processEvents();data=w.boards.get(w.active_board);positions=copy.deepcopy(data['positions']);original=v.path(a).read_bytes()
                w.view_only_button.click();self.assertTrue(board.view_only);self.assertFalse(board.connections_enabled());self.assertTrue(all(not button.isEnabled() for button in w.board_edit_buttons))
                card=board.cards[a];point=board.mapFromScene(card.mapToScene(card.rect().center()));QTest.mousePress(board.viewport(),Qt.MouseButton.LeftButton,pos=point);QTest.mouseMove(board.viewport(),point+QPoint(60,30),30);QTest.mouseRelease(board.viewport(),Qt.MouseButton.LeftButton,pos=point+QPoint(60,30));self.assertEqual(data['positions'],positions)
                point=board.mapFromScene(card.mapToScene(card.rect().center()));QTest.mouseClick(board.viewport(),Qt.MouseButton.LeftButton,pos=point);self.assertTrue(board.quick_preview.isVisible());board.quick_preview.hide()
                with patch.object(w,'edit') as opening:QTest.mouseDClick(board.viewport(),Qt.MouseButton.LeftButton,pos=point);opening.assert_called_once_with(a)
                self.assertFalse(board.register_blank_click(QPoint(20,20)))
                w.remove_connection((a,b));w.remove_from_board(a);w.create_on_board();w.add_connection(a,c);w.delete_note_from_vault(a);board.edit_connection((a,b));board.begin_rewire((a,b),'source')
                self.assertEqual(w.connections,[(a,b)]);self.assertIn(a,board.cards);self.assertIsNone(board.rewiring);self.assertIsNone(board.edge_editor);self.assertEqual(v.path(a).read_bytes(),original)
                board.set_style(a,tier=3);self.assertEqual(data['styles'][a]['tier'],3);board.history.step(-1);self.assertEqual(data['styles'][a]['tier'],3)
                self.assertTrue(Boards(v).get(w.active_board)['view_only'])
                w.set_board_view_only(False);self.assertTrue(card.flags()&card.GraphicsItemFlag.ItemIsMovable);w.remove_connection((a,b));self.assertFalse(w.connections)
            finally:w.close()
    def test_mode_is_per_board_and_survives_reload(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a=v.create('A');w=Window(root);w.show()
            try:
                first=w.active_board;w.set_board_view_only(True);second=w.boards.create('Second');w.show_board(second);self.assertFalse(w.board.view_only)
                w.show_board(first);self.assertTrue(w.board.view_only);self.assertTrue(w.view_only_button.isChecked());w.reload(preserve_documents=True);self.assertTrue(w.board.view_only)
                self.assertFalse(w.board.cards[a].flags()&Card.GraphicsItemFlag.ItemIsMovable)
            finally:w.close()
