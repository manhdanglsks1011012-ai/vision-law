import tempfile,unittest
from PyQt6.QtCore import QPointF
from PyQt6.QtWidgets import QApplication
from app import Window
from storage import Vault
from boards import Boards

class LoopClearanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def test_all_four_shapes_adjust_save_undo_and_keep_relations(self):
        for side in ('top','bottom','left','right'):
            with self.subTest(side=side),tempfile.TemporaryDirectory() as root:
                v=Vault(root);a,b=[v.create(n) for n in ('A','B')];w=Window(root);w.show()
                try:
                    board=w.board;board.cards[a].setPos(0,0);board.cards[b].setPos(700,300);w.add_connection(a,b,side,side)
                    before=board.edges[0].path();board.edit_connection((a,b));dialog=board.edge_editor;dialog.route_gap_field.setValue(240);dialog.commit()
                    path=board.edges[0].path();self.assertEqual(path.elementCount(),4)
                    old=before.elementAt(1);new=path.elementAt(1)
                    distance=(new.y-old.y) if side in ('top','bottom') else (new.x-old.x)
                    self.assertEqual(abs(distance),176);self.assertEqual(path.pointAtPercent(0),before.pointAtPercent(0));self.assertEqual(path.pointAtPercent(1),before.pointAtPercent(1))
                    data=Boards(v).get(w.active_board);self.assertEqual(data['edge_styles'][a+'\n'+b]['route_gap'],240)
                    self.assertEqual(w.connections,[(a,b)]);board.history.step(-1)
                    self.assertEqual(board.edges[0].path().elementAt(1).x,old.x);self.assertEqual(board.edges[0].path().elementAt(1).y,old.y)
                    board.history.step(1);self.assertEqual(w.boards.get(w.active_board)['edge_styles'][a+'\n'+b]['route_gap'],240)
                    board.edit_connection((a,b));dialog=board.edge_editor;dialog.route_gap_field.setValue(32);dialog.commit();closer=board.edges[0].path().elementAt(1)
                    self.assertEqual(abs((closer.y-old.y) if side in ('top','bottom') else (closer.x-old.x)),32)
                finally:w.close()
    def test_invalid_clearance_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a,b=[v.create(n) for n in ('A','B')];store=Boards(v);data=store.get(store.data['active']);data['edges']=[[a,b]]
            for gap in (False,float('nan'),-1,10001,'large'):
                data['edge_styles']={a+'\n'+b:{'route_gap':gap}}
                with self.assertRaises(ValueError):store.save()

    def test_branch_loop_uses_same_adjustment(self):
        from unittest.mock import patch
        from PyQt6.QtWidgets import QDialog,QDoubleSpinBox
        from branch_graph import note_endpoint
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a,b=[v.create(n) for n in ('A','B')];w=Window(root);w.show()
            try:
                board=w.board;board.cards[a].setPos(0,0);board.cards[b].setPos(0,700);j=board.junctions
                j.commit(note_endpoint(a,'left'),note_endpoint(b,'left'));identity=j.data()['branch_links'][0]['id'];before=j.items[identity].path().elementAt(1).x
                def adjust(dialog):dialog.findChild(QDoubleSpinBox,'routeGap').setValue(160);return QDialog.DialogCode.Accepted
                with patch.object(QDialog,'exec',adjust):j.edit(identity)
                self.assertEqual(j.items[identity].path().elementAt(1).x,before-96)
                self.assertEqual(Boards(v).get(w.active_board)['branch_links'][0]['route_gap'],160)
            finally:w.close()

    def test_unrelated_card_does_not_stretch_any_loop_orientation(self):
        from app import Card
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a,b,c=[v.create(n) for n in ('A','B','C')];w=Window(root)
            try:
                board=w.board;board.cards[a].setPos(0,0);board.cards[b].setPos(900,700)
                for side,pos,blocked in [('top',(450,-600),(450,-100)),('bottom',(450,1400),(450,850)),('left',(-700,350),(-300,350)),('right',(1600,350),(1200,350))]:
                    with self.subTest(side=side):
                        start=board.cards[a].mapToScene(Card.PORTS[side]);end=board.cards[b].mapToScene(Card.PORTS[side])
                        board.cards[c].setPos(*pos);path=board.pipe_path(start,end,side,side)
                        rail=path.elementAt(1).y if side in ('top','bottom') else path.elementAt(1).x
                        base=(min(start.y(),end.y())-64 if side=='top' else max(start.y(),end.y())+64 if side=='bottom' else min(start.x(),end.x())-64 if side=='left' else max(start.x(),end.x())+64)
                        self.assertEqual(rail,base)
                        board.cards[c].setPos(*blocked);path=board.pipe_path(start,end,side,side)
                        changed=path.elementAt(1).y if side in ('top','bottom') else path.elementAt(1).x
                        self.assertNotEqual(changed,base)
            finally:w.close()
