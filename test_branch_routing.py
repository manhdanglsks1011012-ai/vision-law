import tempfile,unittest,copy
from PyQt6.QtCore import QPointF,QSettings
from PyQt6.QtWidgets import QApplication
from app import Window
from storage import Vault
from branch_graph import edge_endpoint,note_endpoint,branch_endpoint
from branch_routing import branch_path,DIRECTIONS

class BranchRoutingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.settings=tempfile.TemporaryDirectory();cls.addClassCleanup(cls.settings.cleanup)
        QSettings.setDefaultFormat(QSettings.Format.IniFormat);QSettings.setPath(QSettings.Format.IniFormat,QSettings.Scope.UserScope,cls.settings.name)
        cls.app=QApplication.instance() or QApplication([])
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();v=Vault(self.tmp.name);self.a,self.b,self.c=[v.create(n) for n in ('A','B','C')];self.w=Window(self.tmp.name);self.w.show();self.board=self.w.board
        self.board.cards[self.a].setPos(0,0);self.board.cards[self.b].setPos(650,0);self.w.add_connection(self.a,self.b,'right','left');self.root=edge_endpoint((self.a,self.b));self.mid=self.board.junctions.point(self.root)
    def tearDown(self):self.w.close();self.tmp.cleanup()
    def points(self,p):return [QPointF(p.elementAt(i).x,p.elementAt(i).y) for i in range(p.elementCount())]
    def check(self,path,port):
        points=self.points(path);self.assertGreaterEqual(len(points),2)
        dx,dy=DIRECTIONS[port];last=points[-2]-points[-1]
        self.assertGreater(last.x()*dx+last.y()*dy,0);self.assertAlmostEqual(last.x()*dy-last.y()*dx,0)
        for p,q in zip(points,points[1:]):self.assertTrue(abs(p.x()-q.x())<.001 or abs(p.y()-q.y())<.001)
        rect=self.board.cards[self.c].mapRectToScene(self.board.cards[self.c].rect())
        for p,q in zip(points,points[1:]):
            midpoint=(p+q)/2;self.assertFalse(rect.adjusted(.01,.01,-.01,-.01).contains(midpoint))
    def test_aligned_left_port_never_becomes_vertical_I(self):
        self.board.cards[self.c].setPos(self.mid.x(),300);target=note_endpoint(self.c,'left');self.board.junctions.commit(self.root,target)
        link=self.board.junctions.data()['branch_links'][0];path=self.board.junctions.items[link['id']].path();self.check(path,'left');self.assertGreater(path.elementCount(),2)
        before=copy.deepcopy(self.board.junctions.data()['branch_links']);self.board.cards[self.c].setPos(self.mid.x()+160,300);self.board.redraw_edges()
        path=self.board.junctions.items[link['id']].path();self.check(path,'left');self.assertEqual(path.elementCount(),4);self.assertEqual(self.board.junctions.data()['branch_links'],before)
        self.board.history.commit();self.assertTrue(self.board.history.step(-1));self.assertTrue(self.board.history.step(1))
    def test_all_ports_in_both_directions_and_junction_types(self):
        self.board.cards[self.c].setPos(self.mid.x(),300)
        for port in DIRECTIONS:
            target=note_endpoint(self.c,port);end=self.board.junctions.point(target)
            p=branch_path(self.board,self.mid,end,self.root,target);self.check(p,port)
            reverse=branch_path(self.board,end,self.mid,target,self.root).toReversed();self.check(reverse,port)
        self.board.junctions.commit(self.root,note_endpoint(self.c,'top'));identity=self.board.junctions.data()['branch_links'][0]['id'];source=branch_endpoint(identity);start=self.board.junctions.point(source)
        path=branch_path(self.board,start,self.board.junctions.point(note_endpoint(self.c,'left')),source,note_endpoint(self.c,'left'));self.check(path,'left')

    def test_preview_and_rewire_match_final_paths(self):
        self.board.cards[self.c].setPos(self.mid.x(),300);self.w.fit();self.board.set_zoom(.8);self.app.processEvents()
        junctions=self.board.junctions;target=note_endpoint(self.c,'left');junctions.pending=self.root;junctions.armed=True
        junctions.update_preview(self.board.mapFromScene(junctions.point(target)))
        preview=self.points(self.board.connection_preview.path());self.check(self.board.connection_preview.path(),'left')
        junctions.commit(self.root,target);identity=junctions.data()['branch_links'][0]['id']
        self.assertEqual(self.points(junctions.items[identity].path()),preview)
        junctions.pending=target;junctions.rewire=(identity,'target');junctions.armed=True
        new=note_endpoint(self.c,'right');junctions.update_preview(self.board.mapFromScene(junctions.point(new)))
        preview=self.points(self.board.connection_preview.path());self.check(self.board.connection_preview.path(),'right')
        junctions.commit(target,new);self.assertEqual(self.points(junctions.items[identity].path()),preview)

    def test_gray_branch_prefers_z_and_changes_to_straight_when_aligned(self):
        self.board.set_style(self.c,tier=10);self.board.cards[self.c].setPos(self.mid.x()+160,300)
        target=note_endpoint(self.c,'left');self.board.junctions.commit(self.root,target)
        identity=self.board.junctions.data()['branch_links'][0]['id'];path=self.board.junctions.items[identity].path()
        self.check(path,'left');self.assertEqual(path.elementCount(),4)
        self.board.cards[self.c].setPos(self.mid.x()+160,self.mid.y()-52);self.board.redraw_edges()
        path=self.board.junctions.items[identity].path();self.check(path,'left');self.assertEqual(path.elementCount(),2)
        self.board.cards[self.c].setPos(self.mid.x()+160,300);self.board.redraw_edges()
        self.assertEqual(self.board.junctions.items[identity].path().elementCount(),4)

    def test_gray_vertical_z_and_vertical_straight(self):
        self.board.set_style(self.c,tier=10);self.board.cards[self.c].setPos(self.mid.x()+100,300)
        target=note_endpoint(self.c,'top');end=self.board.junctions.point(target)
        p=branch_path(self.board,self.mid,end,self.root,target);self.check(p,'top');self.assertEqual(p.elementCount(),4)
        self.board.cards[self.c].setPos(self.mid.x()-130,300);end=self.board.junctions.point(target)
        p=branch_path(self.board,self.mid,end,self.root,target);self.assertEqual(p.elementCount(),2)

    def test_gray_note_edge_and_preview_use_same_z_router(self):
        self.board.set_style(self.c,tier=10);self.board.cards[self.c].setPos(650,300)
        self.w.add_connection(self.a,self.c,'right','left');self.board.set_zoom(1);self.app.processEvents()
        pipe=self.board._edge_map[(self.a,self.c)];self.assertEqual(pipe.path().elementCount(),4)
        self.board.connecting=self.a;self.board.source_port='right'
        start=self.board.cards[self.a].mapToScene(self.board.cards[self.a].PORTS['right']);end=self.board.cards[self.c].mapToScene(self.board.cards[self.c].PORTS['left'])
        self.board.draw_connection_preview(start,end)
        self.assertEqual(self.points(self.board.connection_preview.path()),self.points(pipe.path()))
        self.board.cancel_connection()
        self.board.cards[self.c].setPos(650,0);self.board.redraw_edges();self.assertEqual(self.board._edge_map[(self.a,self.c)].path().elementCount(),2)

    def test_tier_changes_preserve_z_and_same_port_u(self):
        self.board.set_style(self.c,tier=10);self.board.cards[self.c].setPos(650,300)
        target=note_endpoint(self.c,'left');end=self.board.junctions.point(target)
        p=branch_path(self.board,self.mid,end,self.root,target);self.assertEqual(p.elementCount(),4)
        self.board.set_style(self.c,tier=7)
        p=branch_path(self.board,self.mid,end,self.root,target);self.assertEqual(p.elementCount(),4)
        self.board.set_style(self.c,tier=10);self.w.add_connection(self.a,self.c,'top','top')
        p=self.board._edge_map[(self.a,self.c)].path();self.assertLess(p.elementAt(1).y,min(p.elementAt(0).y,p.elementAt(3).y))

    def test_screenshot_t6_left_port_left_of_junction_uses_outside_z(self):
        self.board.set_style(self.c,tier=6)
        self.board.cards[self.c].setPos(self.mid.x()-43,self.mid.y()+308)
        target=note_endpoint(self.c,'left');self.board.junctions.commit(self.root,target)
        link=self.board.junctions.data()['branch_links'][0];identity=link['id']
        path=self.board.junctions.items[identity].path();self.check(path,'left')
        self.assertEqual(path.elementCount(),4)
        self.assertLess(path.elementAt(1).x,self.mid.x()-43)
        self.assertEqual(path.elementAt(1).x,path.elementAt(2).x)
        for tier in range(1,11):
            self.board.set_style(self.c,tier=tier)
            self.assertEqual(self.points(self.board.junctions.items[identity].path()),self.points(path))
        self.board.junctions.pending=self.root;self.board.junctions.armed=True
        self.board.set_zoom(1);self.app.processEvents()
        self.board.junctions.update_preview(self.board.mapFromScene(self.board.junctions.point(target)))
        preview=self.board.connection_preview.path()
        self.assertEqual(preview.elementCount(),4)
        for p,q in zip(self.points(preview),self.points(path)):self.assertLess((p-q).manhattanLength(),2)

    def test_frame_overlap_matches_screenshot_and_switches_to_z_outside(self):
        self.board.cards[self.c].setPos(500,-30);self.board.set_style(self.c,tier=6)
        self.w.add_connection(self.a,self.c,'right','left')
        pipe=self.board._edge_map[(self.a,self.c)];path=pipe.path()
        self.assertEqual(path.elementCount(),2);self.assertEqual(path.elementAt(0).y,path.elementAt(1).y)
        self.assertGreaterEqual(path.elementAt(0).y,0);self.assertLessEqual(path.elementAt(0).y,74)
        self.assertEqual(path.elementAt(0).x,260);self.assertEqual(path.elementAt(1).x,500)
        self.board.connecting=self.a;self.board.source_port='right'
        start=self.board.cards[self.a].mapToScene(self.board.cards[self.a].PORTS['right']);end=self.board.cards[self.c].mapToScene(self.board.cards[self.c].PORTS['left'])
        self.board.draw_connection_preview(start,end)
        self.assertEqual(self.points(self.board.connection_preview.path()),self.points(path));self.board.cancel_connection()
        self.board.cards[self.c].setPos(500,105);self.board.redraw_edges();self.assertEqual(self.board._edge_map[(self.a,self.c)].path().elementCount(),4)
        self.board.cards[self.c].setPos(500,90);self.board.redraw_edges();self.assertEqual(self.board._edge_map[(self.a,self.c)].path().elementCount(),2)

    def test_vertical_frame_overlap_and_reverse_direction(self):
        self.board.cards[self.c].setPos(100,300);self.w.add_connection(self.a,self.c,'bottom','top')
        path=self.board._edge_map[(self.a,self.c)].path();self.assertEqual(path.elementCount(),2)
        self.assertEqual(path.elementAt(0).x,path.elementAt(1).x);self.assertTrue(100<=path.elementAt(0).x<=260)
        self.w.add_connection(self.c,self.a,'top','bottom')
        self.assertEqual(self.points(self.board._edge_map[(self.c,self.a)].path()),list(reversed(self.points(path))))
        self.board.cards[self.c].setPos(300,300);self.board.redraw_edges();self.assertEqual(self.board._edge_map[(self.a,self.c)].path().elementCount(),4)

    def test_junction_uses_frame_span_without_moving_junction(self):
        self.board.cards[self.c].setPos(self.mid.x()+160,self.mid.y()-20)
        target=note_endpoint(self.c,'left');end=self.board.junctions.point(target)
        path=branch_path(self.board,self.mid,end,self.root,target)
        self.assertEqual(path.elementCount(),2);self.assertEqual(path.elementAt(1).y,self.mid.y())
        self.assertEqual(QPointF(path.elementAt(0).x,path.elementAt(0).y),self.mid)
