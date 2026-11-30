import tempfile,unittest
from PyQt6.QtCore import Qt,QPointF
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication
from storage import Vault
from app import Window

class CtrlAlignmentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();v=Vault(self.temp.name);self.a=v.create('A');self.b=v.create('B')
        self.w=Window(self.temp.name);self.w.show();self.w.activateWindow();self.app.processEvents();self.board=self.w.board
        self.board.cards[self.a].setPos(0,0);self.card=self.board.cards[self.b];self.card.setPos(500,300)
        self.w.save_layout();self.w.fit();self.board.set_zoom(.8);self.board.history.commit()
    def tearDown(self):self.w.close();self.temp.cleanup()
    def test_strong_axis_snap_and_free_movement_at_different_zooms(self):
        for zoom in (.2,.8,2):
            self.board.set_zoom(zoom)
            near=12/zoom;far=24/zoom
            self.assertEqual(self.board.snap_position(self.card,QPointF(near,300),True),QPointF(0,300))
            self.assertEqual(self.board.snap_position(self.card,QPointF(500,near),True),QPointF(500,0))
            self.assertEqual(self.board.snap_position(self.card,QPointF(near,-near),True),QPointF(0,0))
            self.assertEqual(self.board.snap_position(self.card,QPointF(far,far),True),QPointF(far,far))
            self.assertEqual(self.board.snap_position(self.card,QPointF(near,near),False),QPointF(near,near))
            self.assertEqual(self.board.guides,[])
    def test_ctrl_drag_selected_card_then_undo_redo(self):
        from PyQt6.QtCore import QEvent
        from PyQt6.QtGui import QMouseEvent
        self.card.setSelected(True);before=QPointF(self.card.pos());start=self.board.mapFromScene(before+QPointF(100,60));end=self.board.mapFromScene(QPointF(110,360))
        QTest.mousePress(self.board.viewport(),Qt.MouseButton.LeftButton,Qt.KeyboardModifier.ControlModifier,pos=start)
        move=QMouseEvent(QEvent.Type.MouseMove,QPointF(end),QPointF(self.board.viewport().mapToGlobal(end)),Qt.MouseButton.NoButton,Qt.MouseButton.LeftButton,Qt.KeyboardModifier.ControlModifier)
        QApplication.sendEvent(self.board.viewport(),move)
        self.assertEqual(self.card.x(),0);self.assertEqual(self.card.y(),300);self.assertTrue(self.board.guides)
        QTest.mouseRelease(self.board.viewport(),Qt.MouseButton.LeftButton,Qt.KeyboardModifier.ControlModifier,pos=end)
        QTest.keyClick(self.board,Qt.Key.Key_Z,Qt.KeyboardModifier.ControlModifier);self.assertEqual(self.card.pos(),before)
        QTest.keyClick(self.board,Qt.Key.Key_Y,Qt.KeyboardModifier.ControlModifier);self.assertEqual(self.card.pos(),QPointF(0,300))

    def test_release_ctrl_mid_drag_returns_to_free_position(self):
        from PyQt6.QtCore import QEvent
        from PyQt6.QtGui import QMouseEvent
        start=self.board.mapFromScene(self.card.pos()+QPointF(100,60));end=self.board.mapFromScene(QPointF(110,360))
        QTest.mousePress(self.board.viewport(),Qt.MouseButton.LeftButton,Qt.KeyboardModifier.ControlModifier,pos=start)
        for modifiers in (Qt.KeyboardModifier.ControlModifier,Qt.KeyboardModifier.NoModifier):
            event=QMouseEvent(QEvent.Type.MouseMove,QPointF(end),QPointF(self.board.viewport().mapToGlobal(end)),Qt.MouseButton.NoButton,Qt.MouseButton.LeftButton,modifiers)
            QApplication.sendEvent(self.board.viewport(),event)
        self.assertGreater(self.card.x(),0);self.assertEqual(self.board.guides,[])
        QTest.mouseRelease(self.board.viewport(),Qt.MouseButton.LeftButton,pos=end)
