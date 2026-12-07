import tempfile,unittest
from unittest.mock import patch
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication,QDialog
from PyQt6.QtTest import QTest
from app import Window
from storage import Vault
from board_find import BoardFindPicker

class BoardFindTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def test_find_centers_selected_card_without_adding_or_opening_notes(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a=v.create('A');b=v.create('Distant note');c=v.create('Outside board');w=Window(root);w.show()
            try:
                w.remove_from_board(c);w.board.cards[b].setPos(8000,6000);w.save_layout();w.board.redraw_edges();w.board.set_zoom(.6)
                before=set(w.board.cards)
                def choose(picker):
                    self.assertNotIn(c,picker.rows);picker.search.setText('Distant');self.assertEqual(picker.selected_name(),b);picker.listing.itemClicked.emit(picker.rows[b],0);self.assertEqual(picker.result(),QDialog.DialogCode.Accepted);return picker.result()
                with patch.object(BoardFindPicker,'exec',choose):w.find_on_board()
                point=w.board.mapFromScene(w.board.cards[b].mapToScene(w.board.cards[b].rect().center()))
                self.assertLess((point-w.board.viewport().rect().center()).manhattanLength(),4)
                self.assertEqual(set(w.board.cards),before);self.assertFalse(w.documents);self.assertTrue(w.board.cards[b].isSelected());self.assertAlmostEqual(w.board.transform().m11(), .8)
                w.set_board_view_only(True)
                with patch.object(BoardFindPicker,'exec',choose):QTest.keyClick(w.board,Qt.Key.Key_F,Qt.KeyboardModifier.ControlModifier)
                self.assertTrue(w.board.cards[b].isSelected())
            finally:w.close()
    def test_board_search_ignores_vault_scope_and_includes_locked_cards(self):
        from note_open_picker import NoteOpenPicker

        with tempfile.TemporaryDirectory() as root:
            vault = Vault(root)
            vault.create_folder('Khóa')
            vault.create_folder('Bên ngoài')
            locked = vault.create('Điều 21', 'Khóa')
            outside = vault.create('Điều 21 khác', 'Bên ngoài')
            window = Window(root)
            try:
                window.remove_from_board(outside)
                window.toggle_folder_lock('Khóa')
                window.folder_filter.set_scopes(['Bên ngoài'])
                window.search.setText('Không khớp')
                picker = BoardFindPicker(window)
                self.assertEqual(picker.folder.itemText(0), 'Toàn bộ bảng')
                self.assertEqual(picker.folder.findData('Bên ngoài'), -1)
                self.assertNotEqual(picker.folder.findData('Khóa'), -1)
                picker.search.setText('Điều 21')
                self.assertEqual(picker.selected_name(), locked)
                self.assertTrue(window.tree_items[locked].isHidden())
                self.assertNotIn(locked, NoteOpenPicker(window).rows)
                picker.close()
            finally:
                window.close()

    def test_cancel_does_not_move_camera(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);v.create('A');w=Window(root);w.show()
            try:
                center=w.board.mapToScene(w.board.viewport().rect().center())
                with patch.object(BoardFindPicker,'exec',return_value=QDialog.DialogCode.Rejected):w.find_on_board()
                self.assertEqual(w.board.mapToScene(w.board.viewport().rect().center()),center)
            finally:w.close()
