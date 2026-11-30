import tempfile,unittest
from types import SimpleNamespace
from PyQt6.QtCore import QMimeData,QPointF,QPoint,Qt
from PyQt6.QtWidgets import QApplication
from app import Window
from storage import Vault
from explorer_drag import MIME

class DropNoteBoardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def event(self,w,name,point):
        mime=QMimeData();mime.setData(MIME,name.encode());state={}
        return SimpleNamespace(source=lambda:w.list,mimeData=lambda:mime,position=lambda:QPointF(point),setDropAction=lambda action:state.update(action=action),accept=lambda:state.update(accepted=True),ignore=lambda:state.update(accepted=False)),state
    def test_drop_adds_note_at_scene_position_without_moving_file_and_supports_undo(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);v.create_folder('Folder');a=v.create('A','Folder');w=Window(root);w.show();w.prefs.set('autosave',True)
            try:
                identity=w.boards.create('Empty');w.show_board(identity);board=w.board;board.set_zoom(.6);board.history.commit();original=v.path(a).read_bytes()
                point=QPoint(200,200);position=board.mapToScene(point);e,state=self.event(w,a,point)
                board.dragEnterEvent(e);self.assertTrue(state['accepted']);self.assertEqual(state['action'],Qt.DropAction.CopyAction)
                board.dragMoveEvent(e);self.assertIsNotNone(board.drop_preview);self.assertNotIn(a,board.cards)
                board.dropEvent(e);self.assertIsNone(board.drop_preview);self.assertEqual(board.cards[a].pos(),position)
                self.assertEqual(v.path(a).read_bytes(),original);self.assertFalse(v.path('A.md').exists());self.assertNotIn(a,w.documents)
                board.history.step(-1);self.assertNotIn(a,board.cards);self.assertTrue(v.path(a).exists());board.history.step(1);self.assertIn(a,board.cards)
                e,state=self.event(w,a,QPoint(350,250));board.dropEvent(e);self.assertEqual(list(board.cards).count(a),1);self.assertEqual(board.cards[a].pos(),board.mapToScene(QPoint(350,250)))
            finally:w.close()
    def test_cancel_and_non_note_drop_do_not_change_board(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);v.create_folder('Folder');a=v.create('A');w=Window(root);w.show()
            try:
                board=w.board;before=set(board.cards);e,state=self.event(w,a,QPoint(200,200));board.dragMoveEvent(e);board.dragLeaveEvent(e);self.assertIsNone(board.drop_preview);self.assertEqual(set(board.cards),before)
                e,state=self.event(w,'Folder',QPoint(200,200));board.dropEvent(e);self.assertFalse(state['accepted']);self.assertEqual(set(board.cards),before)
            finally:w.close()
