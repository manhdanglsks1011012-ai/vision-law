import unittest,tempfile
from types import SimpleNamespace
from PyQt6.QtCore import QPointF
from PyQt6.QtWidgets import QApplication,QGraphicsScene
from card_visuals import Pipe,orthogonal_path,stack_pipes_by_length
from pipe_junctions import BranchPipe

class PipeStackingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def test_shorter_pipe_is_visible_and_hit_first_regardless_of_creation_order(self):
        for branch_short in (False,True):
            scene=QGraphicsScene();board=SimpleNamespace(_flow_revision=0)
            long=Pipe(orthogonal_path(QPointF(0,0),QPointF(600,100)),'red',board)
            cls=BranchPipe if branch_short else Pipe
            short=cls(orthogonal_path(QPointF(0,0),QPointF(200,0)),'blue',board)
            scene.addItem(short);scene.addItem(long)
            stack_pipes_by_length([short,long])
            self.assertGreater(short.zValue(),long.zValue());self.assertLess(short.zValue(),-.5)
            self.assertIs(scene.items(QPointF(80,0))[0],short)
            short.setPath(orthogonal_path(QPointF(0,0),QPointF(900,0)))
            stack_pipes_by_length([long,short]);self.assertGreater(long.zValue(),short.zValue())
    def test_board_refresh_stacks_regular_and_branch_together(self):
        from app import Window
        from storage import Vault
        from branch_graph import edge_endpoint,note_endpoint
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a,b,c=[v.create(n) for n in ('A','B','C')];w=Window(root)
            try:
                for name,pos in zip((a,b,c),[(0,0),(1000,0),(450,200)]):w.board.cards[name].setPos(*pos)
                w.add_connection(a,b,'right','left');j=w.board.junctions;j.commit(edge_endpoint((a,b)),note_endpoint(c,'top'))
                def check():
                    items=w.board.edges+list(j.items.values())
                    self.assertEqual(len(items),2)
                    first,second=sorted(items,key=lambda item:item.path().length())
                    self.assertGreater(second.path().length(),first.path().length());self.assertGreater(first.zValue(),second.zValue())
                check();w.board.cards[c].setPos(1800,1000);w.board.redraw_edges();check()
            finally:w.close()
