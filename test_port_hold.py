import copy,tempfile,unittest
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt,QPoint,QPointF
from PyQt6.QtTest import QTest
from app import Window,Card
from storage import Vault

class PortHoldTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def test_hold_occupied_port_selects_exact_connection(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a,b,c=[v.create(name) for name in ('A','B','C')];w=Window(root);w.show()
            try:
                board=w.board
                for name,pos in zip((a,b,c),((0,0),(550,0),(550,300))):board.cards[name].setPos(*pos)
                w.add_connection(a,b,'right','left');w.add_connection(a,c,'right','top')
                w.fit();board.set_zoom(.8);self.app.processEvents()
                start=board.mapFromScene(board.cards[a].mapToScene(Card.PORTS['right']))
                end=board.mapFromScene(board.cards[a].mapToScene(Card.PORTS['bottom']))
                self.assertEqual(board.port_hold_timer.interval(),1000)
                QTest.mousePress(board.viewport(),Qt.MouseButton.LeftButton,pos=start)
                self.assertTrue(board.port_hold_ring.isVisible())
                QTest.qWait(1100)
                menu=QApplication.activePopupWidget()
                actions={action.text():action for action in menu.actions()}
                self.assertIn('A → B',actions)
                QTest.mouseRelease(menu,Qt.MouseButton.LeftButton,pos=menu.actionGeometry(menu.actions()[0]).center())
                actions['A → C'].trigger()
                menu.close()
                self.assertEqual(board.rewiring,((a,c),'source'))
                QTest.mouseClick(board.viewport(),Qt.MouseButton.LeftButton,pos=end)
                self.assertEqual(w.connections,[(a,b),(a,c)])
                self.assertIn(((a,b),'source'),board.attached_ports((a,'right')))
                self.assertIn(((a,c),'source'),board.attached_ports((a,'bottom')))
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
