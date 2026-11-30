import copy,tempfile,unittest
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt,QPoint,QPointF
from PyQt6.QtTest import QTest
from app import Window,Card
from storage import Vault

class PortHoldTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def test_hold_occupied_port_creates_new_connection_and_preserves_old_ones(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a,b,c,d=[v.create(name) for name in ('A','B','C','D')];w=Window(root);w.show();w.prefs.set('autosave',True)
            try:
                board=w.board
                for i,name in enumerate((a,b,c,d)):board.cards[name].setPos((i%2)*550,(i//2)*300)
                w.add_connection(a,b,'right','left');w.add_connection(a,c,'right','top');w.fit();self.app.processEvents()
                ports=copy.deepcopy(w.boards.get(w.active_board)['ports']);start=board.mapFromScene(board.cards[a].mapToScene(Card.PORTS['right']));end=board.mapFromScene(board.cards[d].mapToScene(Card.PORTS['left']))
                self.assertEqual(board.port_hold_timer.interval(),3000)
                QTest.mousePress(board.viewport(),Qt.MouseButton.LeftButton,pos=start)
                self.assertTrue(board.port_hold_ring.isVisible());self.assertFalse(board.port_hold_ring.ready)
                QTest.qWait(100);self.assertGreater(board.port_hold_ring.progress,0)
                # Small hand jitter still within the port must not start moving an old edge.
                QTest.mouseMove(board.viewport(),start+QPoint(13,0),20)
                self.assertIsNotNone(board.port_press);self.assertIsNone(board.rewiring)
                QTest.qWait(3000)
                self.assertTrue(board.port_hold_ring.ready)
                self.assertEqual(board.connecting,a);self.assertIsNone(board.rewiring);self.assertIsNone(board.port_press)
                self.assertEqual(w.boards.get(w.active_board)['ports'],ports);self.assertEqual(len(w.connections),2)
                QTest.mouseRelease(board.viewport(),Qt.MouseButton.LeftButton,pos=start)
                QTest.mouseClick(board.viewport(),Qt.MouseButton.LeftButton,pos=end)
                self.assertIn((a,d),w.connections);self.assertEqual(len(w.connections),3)
                for key,value in ports.items():self.assertEqual(w.boards.get(w.active_board)['ports'][key],value)
            finally:w.close()
    def test_drag_before_timeout_and_escape_cancel_the_pending_hold(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a,b=v.create('A'),v.create('B');w=Window(root);w.show()
            try:
                board=w.board;board.cards[a].setPos(0,0);board.cards[b].setPos(550,0);w.add_connection(a,b,'right','left');w.fit();self.app.processEvents()
                start=board.mapFromScene(board.cards[a].mapToScene(Card.PORTS['right']));end=board.mapFromScene(board.cards[a].mapToScene(Card.PORTS['bottom']))
                QTest.mousePress(board.viewport(),Qt.MouseButton.LeftButton,pos=start);QTest.mouseMove(board.viewport(),end,30)
                self.assertFalse(board.port_hold_timer.isActive());self.assertFalse(board.port_hold_ring.isVisible());self.assertIsNotNone(board.rewiring)
                QTest.mouseRelease(board.viewport(),Qt.MouseButton.LeftButton,pos=end)
                start=end;QTest.mousePress(board.viewport(),Qt.MouseButton.LeftButton,pos=start);QTest.keyClick(board.viewport(),Qt.Key.Key_Escape)
                self.assertFalse(board.port_hold_timer.isActive());self.assertFalse(board.port_hold_ring.isVisible());self.assertIsNone(board.port_press);self.assertIsNone(board.connecting)
                QTest.mouseRelease(board.viewport(),Qt.MouseButton.LeftButton,pos=start);self.assertEqual(w.connections,[(a,b)])
            finally:w.close()
