import tempfile,unittest
from PyQt6.QtCore import Qt,QPoint,QPointF,QEvent
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication
from app import Window,Card
from storage import Vault
from branch_graph import edge_endpoint

class EdgeAutoPanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def setup(self,root):
        v=Vault(root);a,b=[v.create(n) for n in ('A','B')];w=Window(root);w.show();w.board.cards[a].setPos(0,0);w.board.cards[b].setPos(700,0);w.add_connection(a,b,'top','top');w.fit();w.board.set_zoom(.8);self.app.processEvents();return w,a,b
    def test_live_mouse_connection_pans_and_preview_stays_under_pointer(self):
        with tempfile.TemporaryDirectory() as root:
            w,a,b=self.setup(root)
            try:
                board=w.board;pan=board.edge_autopan
                source=board.mapFromScene(board.cards[a].mapToScene(Card.PORTS['right']))
                QTest.mouseClick(board.viewport(),Qt.MouseButton.LeftButton,pos=source)
                edge=QPoint(board.viewport().width()-2,board.viewport().height()//2)
                before=board.horizontalScrollBar().value();QTest.mouseMove(board.viewport(),edge,30);QTest.qWait(90)
                self.assertGreater(board.horizontalScrollBar().value(),before);self.assertEqual(board.connection_preview.path().pointAtPercent(1),board.mapToScene(edge))
                center=board.viewport().rect().center();QTest.mouseMove(board.viewport(),center,20);self.assertFalse(pan.timer.isActive())
                QTest.mouseMove(board.viewport(),edge,20);QTest.keyClick(board.viewport(),Qt.Key.Key_Escape)
                self.assertFalse(pan.timer.isActive());self.assertIsNone(board.connecting)
                value=board.horizontalScrollBar().value();QTest.qWait(40);self.assertEqual(board.horizontalScrollBar().value(),value)
            finally:w.close()
    def test_four_directions_rewire_branch_and_readonly(self):
        with tempfile.TemporaryDirectory() as root:
            w,a,b=self.setup(root)
            try:
                board=w.board;pan=board.edge_autopan;board.begin_rewire((a,b),'target')
                width,height=board.viewport().width(),board.viewport().height()
                for point,axis,direction in ((QPoint(1,height//2),0,-1),(QPoint(width-2,height//2),0,1),(QPoint(width//2,1),1,-1),(QPoint(width//2,height-2),1,1)):
                    h,v=board.horizontalScrollBar(),board.verticalScrollBar();before=(h.value(),v.value());pan.update(point);pan.tick();pan.timer.stop();after=(h.value(),v.value())
                    self.assertGreater((after[axis]-before[axis])*direction,0);self.assertIsNotNone(board.connection_preview)
                board.cancel_connection();j=board.junctions;j.pending=edge_endpoint((a,b));j.armed=True;pan.update(QPoint(width-2,height//2));pan.tick();pan.timer.stop()
                self.assertIsNotNone(board.connection_preview);self.assertEqual(board.connection_preview.path().pointAtPercent(0),j.point(j.pending))
                board.cancel_connection();pan.update(QPoint(width-2,height//2));self.assertFalse(pan.timer.isActive())
                board.start_connection((a,'right'));pan.update(QPoint(width-2,height//2));self.assertTrue(pan.timer.isActive())
                self.app.sendEvent(board.viewport(),QEvent(QEvent.Type.Leave));self.assertFalse(pan.timer.isActive())
                w.set_board_view_only(True);pan.update(QPoint(width-2,height//2));self.assertFalse(pan.timer.isActive())
            finally:w.close()
    def test_speed_increases_toward_edge(self):
        from edge_autopan import EdgeAutoPan
        self.assertEqual(EdgeAutoPan.axis(300,600),0)
        self.assertGreater(abs(EdgeAutoPan.axis(1,600)),abs(EdgeAutoPan.axis(35,600)))
