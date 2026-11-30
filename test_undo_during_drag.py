import tempfile,unittest
from PyQt6 import sip
from PyQt6.QtCore import Qt,QPoint,QPointF,QRectF
from PyQt6.QtWidgets import QApplication
from PyQt6.QtTest import QTest
from app import Window
from storage import Vault

class UndoDuringDragTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();v=Vault(self.temp.name);self.a=v.create('A');self.b=v.create('B');self.w=Window(self.temp.name);self.w.show();self.w.activateWindow();self.board=self.w.board
        self.board.cards[self.a].setPos(0,0);self.board.cards[self.b].setPos(500,0);self.w.save_layout();self.w.fit();self.board.set_zoom(.8);self.app.processEvents();self.board.history.commit()
    def tearDown(self):self.w.close();self.temp.cleanup()
    def test_ctrl_z_and_y_are_ignored_while_card_held_and_work_after_release(self):
        board=self.board;card=board.cards[self.a];before=QPointF(card.pos());start=board.mapFromScene(card.pos()+QPointF(100,60));end=start+QPoint(90,45)
        QTest.mousePress(board.viewport(),Qt.MouseButton.LeftButton,pos=start);QTest.mouseMove(board.viewport(),end,30)
        self.assertTrue(board.history.dragging());during=QPointF(card.pos());index=board.history.entries[board.history.key][1]
        for key in (Qt.Key.Key_Z,Qt.Key.Key_Y):QTest.keyClick(board,key,Qt.KeyboardModifier.ControlModifier)
        self.assertFalse(sip.isdeleted(card));self.assertEqual(card.pos(),during);self.assertEqual(board.history.entries[board.history.key][1],index)
        # Force the same callback that would run while a user pauses mid-drag.
        board.history.tim.timeout.emit();self.assertEqual(board.history.entries[board.history.key][1],index)
        end+=QPoint(30,15);QTest.mouseMove(board.viewport(),end,30);QTest.mouseRelease(board.viewport(),Qt.MouseButton.LeftButton,pos=end);after=QPointF(card.pos())
        self.assertFalse(board.history.dragging());self.assertNotEqual(after,before)
        QTest.keyClick(board,Qt.Key.Key_Z,Qt.KeyboardModifier.ControlModifier);self.assertEqual(board.cards[self.a].pos(),before)
        QTest.keyClick(board,Qt.Key.Key_Y,Qt.KeyboardModifier.ControlModifier);self.assertLess((board.cards[self.a].pos()-after).manhattanLength(),.0002)
    def test_group_drag_also_blocks_undo_until_release(self):
        board=self.board;board.regions.select(QRectF(-30,-30,820,220));before={n:QPointF(c.pos()) for n,c in board.cards.items()}
        start=board.mapFromScene(QPointF(360,160));end=start+QPoint(70,30)
        QTest.mousePress(board.viewport(),Qt.MouseButton.LeftButton,pos=start);QTest.mouseMove(board.viewport(),end,30);self.assertTrue(board.history.dragging())
        QTest.keyClick(board,Qt.Key.Key_Z,Qt.KeyboardModifier.ControlModifier);self.assertIsNotNone(board.regions.moving)
        QTest.mouseRelease(board.viewport(),Qt.MouseButton.LeftButton,pos=end);self.assertFalse(board.history.dragging())
        QTest.keyClick(board,Qt.Key.Key_Z,Qt.KeyboardModifier.ControlModifier);self.assertEqual({n:c.pos() for n,c in board.cards.items()},before)
