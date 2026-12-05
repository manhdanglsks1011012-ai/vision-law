import copy,tempfile,unittest
from PyQt6.QtWidgets import QApplication
from PyQt6.QtTest import QTest
from PyQt6.QtCore import QPoint
from app import Window
from storage import Vault

class EdgeHoverTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def test_hover_highlights_only_pair_and_resets_without_mutating_board(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a,b,c=[v.create(n) for n in ('A','B','C')];w=Window(root);w.show()
            try:
                board=w.board
                for n,pos in zip((a,b,c),[(0,0),(700,0),(700,400)]):board.cards[n].setPos(*pos)
                w.add_connection(a,b,'right','left');w.add_connection(a,c,'bottom','left');w.fit();w.set_board_view_only(True);self.app.processEvents();before=copy.deepcopy(w.boards.get(w.active_board));selection=list(board.scene().selectedItems())
                edge=next(e for e in board.edges if e.data(0)==(a,b));point=board.mapFromScene(edge.path().pointAtPercent(.30));QTest.mouseMove(board.viewport(),point);self.app.processEvents()
                self.assertEqual(board.hovered_connection,(a,b));self.assertEqual(board.cards[a].opacity(),1);self.assertEqual(board.cards[b].opacity(),1);self.assertLess(board.cards[c].opacity(),.5)
                self.assertEqual(edge.toolTip(),edge.label);self.assertNotIn('.md',edge.toolTip());self.assertEqual(edge.opacity(),1);self.assertLess(next(e for e in board.edges if e is not edge).opacity(),.5)
                self.assertEqual(w.boards.get(w.active_board),before);self.assertEqual(board.scene().selectedItems(),selection)
                QTest.mouseMove(board.viewport(),QPoint(5,5));self.app.processEvents();self.assertIsNone(board.hovered_connection);self.assertTrue(all(card.opacity()==1 for card in board.cards.values()));self.assertTrue(all(e.opacity()==1 for e in board.edges))
                w.set_board_view_only(True);board.set_hover_connection((a,b));self.assertEqual(board.hovered_connection,(a,b));self.assertFalse(board.connections_enabled())
                w.set_board_view_only(False);board.set_zoom(1.0);board.set_hover_connection((a,b));self.assertEqual(board.hovered_connection,(a,b));self.assertLess(board.cards[c].opacity(),.5)
            finally:w.close()

    def test_branches_highlight_in_both_modes_and_clear_on_exit(self):
        from branch_graph import edge_endpoint,note_endpoint
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a,b,c=[v.create(n) for n in ('A','B','C')];w=Window(root);w.show()
            try:
                board=w.board;w.add_connection(a,b,'right','left');board.junctions.commit(edge_endpoint((a,b)),note_endpoint(c,'top'));identity=board.junctions.data()['branch_links'][0]['id']
                board.set_zoom(1.0);board.junctions.highlight(identity);self.assertTrue(board._branch_hover)
                w.set_board_view_only(True);board.junctions.highlight(identity);self.assertTrue(board._branch_hover)
                w.set_board_view_only(False);self.assertFalse(board._branch_hover);self.assertIsNone(board.hovered_connection);self.assertTrue(all(card.opacity()==1 for card in board.cards.values()));self.assertTrue(all(edge.opacity()==1 for edge in board.edges))
            finally:w.close()

    def test_hover_all_zooms_in_both_modes(self):
        from branch_graph import edge_endpoint,note_endpoint
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a,b,c=[v.create(n) for n in ('A','B','C')];w=Window(root);w.show();board=w.board
            try:
                w.add_connection(a,b);board.junctions.commit(edge_endpoint((a,b)),note_endpoint(c,'top'))
                identity=board.junctions.data()['branch_links'][0]['id']
                for mode in (False,True):
                    w.set_board_view_only(mode)
                    for zoom in (.2,.59,.60,1.,1.5):
                        board.set_zoom(zoom);board.set_hover_connection((a,b))
                        self.assertEqual(board.hovered_connection,(a,b));self.assertLess(board.cards[c].opacity(),.5)
                        board.set_hover_connection(None);self.assertTrue(all(card.opacity()==1 for card in board.cards.values()))
                        board.junctions.highlight(identity);self.assertTrue(board._branch_hover)
                        board.junctions.highlight(None);self.assertFalse(board._branch_hover)
                board.set_zoom(1.0);edge=board._edge_map[(a,b)]
                w.set_board_view_only(False);board.hover_pipe_at(board.mapFromScene(edge.path().pointAtPercent(.3)))
                self.assertEqual(board.hovered_connection,(a,b))
            finally:w.close()
