import tempfile,unittest
from PyQt6.QtCore import QPointF,Qt
from PyQt6.QtWidgets import QApplication
from PyQt6.QtTest import QTest
from app import Window,Card
from storage import Vault
from boards import Boards
from card_visuals import orthogonal_path

class InvertedUPipeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def test_top_ports_route_up_across_down(self):
        for a,b in ((QPointF(0,0),QPointF(500,0)),(QPointF(500,120),QPointF(0,-20))):
            path=orthogonal_path(a,b,'top','top');self.assertEqual(path.elementCount(),4)
            p=[path.elementAt(i) for i in range(4)]
            self.assertLess(p[1].y,min(a.y(),b.y()));self.assertEqual(p[1].x,a.x());self.assertEqual(p[2].y,p[1].y);self.assertEqual(p[2].x,b.x())
            self.assertEqual(path.pointAtPercent(1),b)
        self.assertEqual(orthogonal_path(QPointF(0,0),QPointF(500,0),'right','left').elementCount(),2)
    def test_actual_top_connection_clears_intermediate_card_and_follows_move(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a,m,b=[v.create(n) for n in ('A','Middle','B')];w=Window(root);w.show()
            try:
                board=w.board
                for name,pos in zip((a,m,b),[(0,0),(450,-120),(900,0)]):board.cards[name].setPos(*pos)
                w.fit();board.set_zoom(.65);self.app.processEvents()
                start=board.mapFromScene(board.cards[a].mapToScene(Card.PORTS['top']));end=board.mapFromScene(board.cards[b].mapToScene(Card.PORTS['top']))
                QTest.mouseClick(board.viewport(),Qt.MouseButton.LeftButton,pos=start);QTest.mouseMove(board.viewport(),end,30)
                self.assertEqual(board.connection_preview.path().elementCount(),4)
                QTest.mouseClick(board.viewport(),Qt.MouseButton.LeftButton,pos=end)
                self.assertEqual(w.connections,[(a,b)]);path=board.edges[0].path()
                self.assertEqual(path.elementCount(),4);self.assertLess(path.elementAt(1).y,board.cards[m].y())
                ports=Boards(v).get(w.active_board)['ports'][a+'\n'+b];self.assertEqual(ports,{'source':'top','target':'top'})
                board.cards[m].setPos(450,-250);board.redraw_edges();self.assertEqual(board.edges[0].path().elementAt(1).y,-64)
            finally:w.close()
