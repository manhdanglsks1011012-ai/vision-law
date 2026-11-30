import tempfile,unittest
from unittest.mock import patch
from PyQt6.QtWidgets import QApplication,QMessageBox
from PyQt6.QtGui import QContextMenuEvent
from PyQt6.QtCore import QPointF
from app import Window
from storage import Vault
from trash import entries

from test_system_trash import TrashSandbox

class BoardDeleteNoteTests(unittest.TestCase):
    def setUp(self):self.sandbox=TrashSandbox();self.sandbox.__enter__()
    def tearDown(self):self.sandbox.__exit__()
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def test_board_menu_deletes_file_and_preserves_saved_draft_in_trash(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a=v.create('A');w=Window(root);w.show();w.prefs.set('autosave',True)
            try:
                w.edit(a);w.documents[a].input.insertPlainText('Bản nháp cần giữ');w.show_board_page();board=w.board;board.centerOn(board.cards[a]);self.app.processEvents()
                point=board.mapFromScene(board.cards[a].mapToScene(QPointF(100,50)));event=QContextMenuEvent(QContextMenuEvent.Reason.Mouse,point,board.viewport().mapToGlobal(point))
                def select_delete(menu,*_):
                    actions={action.text():action for action in menu.actions()}
                    self.assertIn('Bỏ ghi chú khỏi bảng (giữ tệp)',actions);actions['Xóa ghi chú khỏi vault…'].trigger()
                with patch('app.QMenu.exec',select_delete),patch('explorer.QMessageBox.question',return_value=QMessageBox.StandardButton.Yes):board.contextMenuEvent(event)
                self.assertFalse(v.path(a).exists());self.assertNotIn(a,w.names);self.assertNotIn(a,w.board.cards);self.assertNotIn(a,w.documents)
                item=entries(v)[0];self.assertEqual(item['original'],a);self.assertIn('Bản nháp cần giữ',(v.root/item['stored']).read_text())
            finally:w.close()
    def test_cancel_keeps_note_in_vault_and_board(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a=v.create('A');w=Window(root)
            try:
                before=v.path(a).read_bytes()
                with patch('explorer.QMessageBox.question',return_value=QMessageBox.StandardButton.No):w.delete_note_from_vault(a)
                self.assertEqual(v.path(a).read_bytes(),before);self.assertIn(a,w.board.cards);self.assertFalse(entries(v))
            finally:w.close()
