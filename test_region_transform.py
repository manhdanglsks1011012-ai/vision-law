import tempfile,unittest,copy
from PyQt6.QtCore import Qt,QPoint,QRectF
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication,QMenu
from app import Window
from storage import Vault
from boards import Boards

class RegionTransformTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def setup(self,root):
        v=Vault(root);a=v.create('A');w=Window(root);w.show();r=w.board.regions
        region={'id':'r','name':'Chương I','color':'#86bc83','rect':[-100,-100,800,600]};r.data()['regions']=[region];w.boards.save();w.board.history.commit();r.begin_frame_edit('r');self.app.processEvents();return v,w,region
    def test_all_eight_handles_save_and_keep_notes_fixed(self):
        with tempfile.TemporaryDirectory() as root:
            v,w,region=self.setup(root)
            try:
                editor=w.board.regions.frame_editor;positions={n:card.pos() for n,card in w.board.cards.items()}
                for key in ('nw','n','ne','e','se','s','sw','w'):
                    region['rect']=[-100,-100,800,600];editor.reposition();original=list(region['rect'])
                    start=editor.handles()[key].toPoint();end=start+QPoint(20,20)
                    QTest.mousePress(editor,Qt.MouseButton.LeftButton,pos=start);QTest.mouseMove(editor,end,20);QTest.mouseRelease(editor,Qt.MouseButton.LeftButton,pos=end)
                    self.assertNotEqual(region['rect'],original,key);self.assertEqual(Boards(v).get(w.active_board)['regions'][0]['rect'],region['rect'])
                    self.assertEqual({n:card.pos() for n,card in w.board.cards.items()},positions)
            finally:w.close()
    def test_move_undo_cancel_and_readonly(self):
        with tempfile.TemporaryDirectory() as root:
            v,w,region=self.setup(root)
            try:
                r=w.board.regions;editor=r.frame_editor;before=list(region['rect']);start=editor.screen_rect().center().toPoint();end=start+QPoint(30,15)
                QTest.mousePress(editor,Qt.MouseButton.LeftButton,pos=start);QTest.mouseMove(editor,end,20);QTest.mouseRelease(editor,Qt.MouseButton.LeftButton,pos=end)
                changed=list(region['rect']);self.assertNotEqual(changed[:2],before[:2]);self.assertEqual(changed[2:],before[2:])
                w.board.history.step(-1);self.assertIsNone(r.frame_editor);self.assertEqual(r.data()['regions'][0]['rect'],before)
                w.board.history.step(1);self.assertEqual(r.data()['regions'][0]['rect'],changed)
                r.begin_frame_edit('r');editor=r.frame_editor;start=editor.handles()['se'].toPoint()
                QTest.mousePress(editor,Qt.MouseButton.LeftButton,pos=start);QTest.mouseMove(editor,start+QPoint(40,30),20);QTest.keyClick(editor,Qt.Key.Key_Escape)
                self.assertIsNone(r.frame_editor);self.assertEqual(r.data()['regions'][0]['rect'],changed)
                self.assertEqual(Boards(v).get(w.active_board)['regions'][0]['rect'],changed)
                w.set_board_view_only(True);r.begin_frame_edit('r');self.assertIsNone(r.frame_editor)
            finally:w.close()
    def test_selected_region_toolbar_contains_transform_action(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as root:
            v,w,region=self.setup(root)
            try:
                r=w.board.regions;r.end_frame_edit()
                r.select_region('r');r.region_actions['frame'].click()
                self.assertIsNotNone(r.frame_editor)
            finally:w.close()
