import copy,tempfile,unittest
from PyQt6.QtCore import QPointF,Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication
from app import Window
from storage import Vault
from branch_graph import edge_endpoint,branch_endpoint,note_endpoint


class JunctionPlacementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])

    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();v=Vault(self.tmp.name)
        self.a,self.b,self.blocker,self.c,self.d=[v.create(name) for name in ('A','B','Blocker','C','D')]
        self.w=Window(self.tmp.name);self.w.resize(1200,800);self.w.show();self.board=self.w.board
        self.board.batch_moving=True
        for name,pos in zip((self.a,self.b,self.blocker,self.c,self.d),((0,0),(900,0),(450,0),(200,350),(900,650))):
            self.board.cards[name].setPos(*pos)
        self.board.batch_moving=False
        self.w.add_connection(self.a,self.b,'right','left');self.j=self.board.junctions;self.endpoint=edge_endpoint((self.a,self.b))
        self.board.set_zoom(1);self.board.centerOn(580,180);self.app.processEvents()

    def tearDown(self):self.w.close();self.tmp.cleanup()

    def marker(self,endpoint):return self.j.marker_map[str(endpoint)]

    def assert_clear(self,endpoint):
        marker=self.marker(endpoint);self.assertTrue(marker.isVisible())
        for card in self.board.cards.values():
            self.assertFalse(marker.sceneBoundingRect().intersects(card.mapRectToScene(card.rect())))
            for port in card.PORTS.values():
                self.assertGreater((marker.pos()-card.mapToScene(port)).manhattanLength(),22)
        self.assertEqual(marker.pos(),self.j.point(endpoint))
        self.assertEqual(self.j.hit(self.board.mapFromScene(marker.pos())),endpoint)

    def test_covered_midpoint_moves_along_pipe_and_can_create_branch(self):
        pipe=self.board._edge_map[(self.a,self.b)];midpoint=pipe.path().pointAtPercent(.5)
        self.assertTrue(self.board.cards[self.blocker].mapRectToScene(self.board.cards[self.blocker].rect()).contains(midpoint))
        self.assertNotEqual(self.j.point(self.endpoint),midpoint);self.assert_clear(self.endpoint)
        self.assertIsNone(self.j.hit(self.board.mapFromScene(midpoint)))
        self.assertAlmostEqual(self.j.point(self.endpoint).y(),52)
        start=self.board.mapFromScene(self.j.point(self.endpoint))
        target=note_endpoint(self.c,'top');end=self.board.mapFromScene(self.j.point(target))
        QTest.mouseClick(self.board.viewport(),Qt.MouseButton.LeftButton,pos=start)
        self.assertEqual(self.j.pending,self.endpoint)
        QTest.mouseMove(self.board.viewport(),end,20)
        preview=self.board.connection_preview.path()
        self.assertEqual(preview.pointAtPercent(0),self.marker(self.endpoint).pos())
        QTest.mouseClick(self.board.viewport(),Qt.MouseButton.LeftButton,pos=end)
        link=self.j.data()['branch_links'][0]
        self.assertEqual(link['source'],self.endpoint)
        self.assertEqual(self.j.items[link['id']].path(),preview)

    def test_note_can_connect_to_relocated_junction_by_click_or_drag(self):
        for drag in (False,True):
            with self.subTest(drag=drag):
                source=note_endpoint(self.c,'top');start=self.board.mapFromScene(self.j.point(source))
                end=self.board.mapFromScene(self.j.point(self.endpoint))
                if drag:
                    QTest.mousePress(self.board.viewport(),Qt.MouseButton.LeftButton,pos=start)
                    QTest.mouseMove(self.board.viewport(),end,20)
                    QTest.mouseRelease(self.board.viewport(),Qt.MouseButton.LeftButton,pos=end)
                else:
                    QTest.mouseClick(self.board.viewport(),Qt.MouseButton.LeftButton,pos=start)
                    QTest.mouseClick(self.board.viewport(),Qt.MouseButton.LeftButton,pos=end)
                link=self.j.data()['branch_links'][0]
                self.assertEqual(link['source'],source);self.assertEqual(link['target'],self.endpoint)
                self.assertEqual(self.j.items[link['id']].path().pointAtPercent(1),self.j.point(self.endpoint))
                self.j.remove(link['id'])

    def test_disconnected_moving_card_repositions_root_and_dependent_branches(self):
        self.board.cards[self.blocker].setPos(450,900)
        original=self.j.point(self.endpoint);self.assertEqual(original,QPointF(580,52))
        self.j.commit(self.endpoint,note_endpoint(self.c,'top'))
        first=self.j.data()['branch_links'][0]['id']
        self.j.commit(branch_endpoint(first),note_endpoint(self.d,'left'))
        second=self.j.data()['branch_links'][1]['id'];before=copy.deepcopy(self.j.data()['branch_links'])
        self.board.cards[self.blocker].setPos(450,0)  # Geometry-only refresh, no connection to this card.
        self.assertNotEqual(self.j.point(self.endpoint),original);self.assert_clear(self.endpoint)
        self.assertEqual(self.j.items[first].path().pointAtPercent(0),self.j.point(self.endpoint))
        self.assertEqual(self.j.items[second].path().pointAtPercent(0),self.j.point(branch_endpoint(first)))
        self.board.cards[self.blocker].setPos(450,900)
        self.assertEqual(self.j.point(self.endpoint),original)
        self.assertEqual(self.j.items[first].path().pointAtPercent(0),original)
        self.assertEqual(self.j.data()['branch_links'],before)

    def test_covered_branch_junction_moves_and_child_follows(self):
        self.board.cards[self.blocker].setPos(1500,900)
        self.j.commit(self.endpoint,note_endpoint(self.c,'top'));first=self.j.data()['branch_links'][0]['id']
        endpoint=branch_endpoint(first);original=self.j.point(endpoint)
        self.j.commit(endpoint,note_endpoint(self.d,'left'));second=self.j.data()['branch_links'][1]['id']
        self.board.cards[self.blocker].setPos(original-QPointF(130,52))
        self.assertNotEqual(self.j.point(endpoint),original);self.assert_clear(endpoint)
        self.assertEqual(self.j.items[second].path().pointAtPercent(0),self.j.point(endpoint))

    def test_no_space_hides_junction_without_intercepting_note_or_port(self):
        self.board.cards[self.b].setPos(275,0)
        marker=self.marker(self.endpoint);self.assertFalse(marker.isVisible())
        point=self.board.mapFromScene(self.j.point(self.endpoint))
        self.assertNotEqual(self.j.hit(point),self.endpoint)
        self.board.set_zoom(.4);self.board.set_zoom(1)
        self.assertFalse(marker.isVisible())
        self.board.cards[self.b].setPos(900,0);self.assert_clear(self.endpoint)

    def test_unblocked_midpoint_and_layout_survive_redraw_and_reopen(self):
        self.board.cards[self.blocker].setPos(450,900)
        self.assertEqual(self.j.point(self.endpoint),QPointF(580,52))
        self.board.cards[self.blocker].setPos(450,0);self.w.save_layout();expected=self.j.point(self.endpoint)
        positions=copy.deepcopy(self.j.data()['positions']);self.board.redraw_edges()
        self.assertEqual(self.j.point(self.endpoint),expected)
        self.assertEqual(self.j.data()['positions'],positions)
        self.w.close();self.w=Window(self.tmp.name);self.w.show();self.board=self.w.board;self.j=self.board.junctions
        self.board.set_zoom(1);self.app.processEvents()
        self.assertEqual(self.j.point(self.endpoint),expected);self.assert_clear(self.endpoint)
