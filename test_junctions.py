import tempfile,unittest,copy
from PyQt6.QtCore import Qt,QPointF
from PyQt6.QtWidgets import QApplication
from PyQt6.QtTest import QTest
from app import Window,Card
from storage import Vault
from boards import Boards
from branch_graph import edge_endpoint,note_endpoint,branch_endpoint,validate
from portable_refs import read_manifest

class JunctionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def test_click_midpoint_then_note_persists_true_branch_and_tracks_movement(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a,b,c=[v.create(n) for n in ('A','B','C')];w=Window(root);w.show();w.prefs.set('autosave',True)
            try:
                board=w.board
                for name,pos in zip((a,b,c),[(0,0),(650,0),(350,350)]):board.cards[name].setPos(*pos)
                w.add_connection(a,b,'right','left');w.fit();board.set_zoom(.8);self.app.processEvents()
                endpoint=edge_endpoint((a,b));point=board.mapFromScene(board.junctions.point(endpoint));target=board.mapFromScene(board.cards[c].mapToScene(Card.PORTS['top']))
                QTest.mouseClick(board.viewport(),Qt.MouseButton.LeftButton,pos=point);self.assertEqual(board.junctions.pending,endpoint)
                QTest.mouseClick(board.viewport(),Qt.MouseButton.LeftButton,pos=target)
                data=w.boards.get(w.active_board);self.assertEqual(w.connections,[(a,b)]);self.assertEqual(len(data['branch_links']),1);link=data['branch_links'][0]
                self.assertEqual(link['source'],endpoint);self.assertEqual(link['target'],note_endpoint(c,'top'))
                self.assertEqual(Boards(v).get(w.active_board)['branch_links'],data['branch_links']);self.assertEqual(set(read_manifest(v.read(c)[0])),{a,b})
                board.history.step(-1);self.assertFalse(w.boards.get(w.active_board).get('branch_links'));board.history.step(1);self.assertEqual(len(w.boards.get(w.active_board)['branch_links']),1)
                original=board.junctions.items[link['id']].path().pointAtPercent(0);board.cards[b].setPos(850,100);board.redraw_edges()
                self.assertNotEqual(original,board.junctions.items[link['id']].path().pointAtPercent(0))
                w.remove_connection((a,b));self.assertFalse(w.boards.get(w.active_board)['branch_links']);self.assertFalse(read_manifest(v.read(c)[0]))
            finally:w.close()
    def test_note_port_to_midpoint_mouse_click_and_drag(self):
        for drag in (False,True):
            with self.subTest(drag=drag),tempfile.TemporaryDirectory() as root:
                v=Vault(root);a,b,c=[v.create(n) for n in ('A','B','C')];w=Window(root);w.show()
                try:
                    board=w.board
                    for name,pos in zip((a,b,c),[(0,0),(650,0),(350,350)]):board.cards[name].setPos(*pos)
                    w.add_connection(a,b,'right','left');w.fit();board.set_zoom(.8);self.app.processEvents()
                    source=board.mapFromScene(board.cards[c].mapToScene(Card.PORTS['top']))
                    target=board.mapFromScene(board.junctions.point(edge_endpoint((a,b))))
                    if drag:
                        QTest.mousePress(board.viewport(),Qt.MouseButton.LeftButton,pos=source)
                        QTest.mouseMove(board.viewport(),target,30)
                        QTest.mouseRelease(board.viewport(),Qt.MouseButton.LeftButton,pos=target)
                    else:
                        QTest.mouseClick(board.viewport(),Qt.MouseButton.LeftButton,pos=source)
                        QTest.mouseMove(board.viewport(),target,30)
                        QTest.mouseClick(board.viewport(),Qt.MouseButton.LeftButton,pos=target)
                    links=w.boards.get(w.active_board).get('branch_links',[])
                    self.assertEqual(len(links),1)
                    self.assertEqual(links[0]['source'],note_endpoint(c,'top'))
                    self.assertEqual(links[0]['target'],edge_endpoint((a,b)))
                finally:w.close()

    def test_occupied_note_port_drag_to_midpoint_keeps_existing_pipe(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a,b,c,d=[v.create(n) for n in ('A','B','C','D')];w=Window(root);w.show()
            try:
                board=w.board
                for name,pos in zip((a,b,c,d),[(0,0),(650,0),(350,350),(750,350)]):board.cards[name].setPos(*pos)
                w.add_connection(a,b,'right','left');w.add_connection(c,d,'top','left');w.fit();board.set_zoom(.8);self.app.processEvents()
                source=board.mapFromScene(board.cards[c].mapToScene(Card.PORTS['top']))
                target=board.mapFromScene(board.junctions.point(edge_endpoint((a,b))))
                QTest.mousePress(board.viewport(),Qt.MouseButton.LeftButton,pos=source)
                QTest.mouseMove(board.viewport(),target,30)
                self.assertIsNotNone(board.rewiring)
                QTest.mouseRelease(board.viewport(),Qt.MouseButton.LeftButton,pos=target)
                links=w.boards.get(w.active_board).get('branch_links',[])
                self.assertEqual(len(links),1)
                self.assertEqual(links[0]['source'],note_endpoint(c,'top'))
                self.assertEqual(links[0]['target'],edge_endpoint((a,b)))
                self.assertEqual(w.connections,[(a,b),(c,d)])
                self.assertIsNone(board.rewiring)
                self.assertTrue(all(edge.isVisible() for edge in board.edges))
            finally:w.close()

    def test_note_to_relation_recursive_branches_cycle_rejection_and_rename(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a,b,c,d=[v.create(n) for n in ('A','B','C','D')];w=Window(root);w.show()
            try:
                board=w.board;w.add_connection(a,b,'right','left');j=board.junctions
                j.commit(note_endpoint(c,'right'),edge_endpoint((a,b)));data=w.boards.get(w.active_board);first=data['branch_links'][0]['id']
                j.commit(branch_endpoint(first),note_endpoint(d,'left'));self.assertEqual(len(j.items),2)
                before=copy.deepcopy(data['branch_links']);data['branch_links'][0]['source']=branch_endpoint(data['branch_links'][1]['id'])
                with self.assertRaises(ValueError):w.boards.save()
                data['branch_links']=before
                w.list.relocate(a,'Renamed.md');data=w.boards.get(w.active_board);self.assertEqual(data['branch_links'][0]['target']['edge'],['Renamed.md',b])
                w.set_board_view_only(True);self.assertTrue(all(not marker.isVisible() for marker in j.markers));board.set_zoom(.5);self.assertIsNone(j.hit(board.viewport().rect().center()))
            finally:w.close()

    def test_occupied_junction_hold_selects_branch_to_rewire(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a,b,c,d=[v.create(n) for n in ('A','B','C','D')];w=Window(root);w.show()
            try:
                board=w.board
                for name,pos in zip((a,b,c,d),[(0,0),(650,0),(100,350),(650,350)]):board.cards[name].setPos(*pos)
                w.add_connection(a,b,'right','left');j=board.junctions;j.commit(edge_endpoint((a,b)),note_endpoint(c,'top'));w.fit();board.set_zoom(.8);self.app.processEvents()
                endpoint=edge_endpoint((a,b));point=board.mapFromScene(j.point(endpoint))
                identity=j.data()['branch_links'][0]['id']
                QTest.mousePress(board.viewport(),Qt.MouseButton.LeftButton,pos=point)
                self.assertTrue(board.port_hold_ring.isVisible())
                QTest.qWait(1100)
                menu=QApplication.activePopupWidget()
                QTest.mouseRelease(menu,Qt.MouseButton.LeftButton,pos=menu.actionGeometry(menu.actions()[0]).center())
                menu.actions()[1].trigger()
                menu.close()
                self.assertEqual(j.rewire,(identity,'source'))
                target=note_endpoint(d,'top')
                QTest.mouseClick(board.viewport(),Qt.MouseButton.LeftButton,pos=board.mapFromScene(j.point(target)))
                self.assertEqual(len(j.data()['branch_links']),1)
                self.assertEqual(j.data()['branch_links'][0]['source'],target)
                self.assertEqual(w.connections,[(a,b)])
            finally:w.close()

    def test_note_end_of_branch_moves_to_another_port_and_cancels(self):
        for field in ('source','target'):
            with self.subTest(field=field),tempfile.TemporaryDirectory() as root:
                v=Vault(root);a,b,c=[v.create(n) for n in ('A','B','C')];w=Window(root);w.show()
                try:
                    board=w.board
                    for name,pos in zip((a,b,c),[(0,0),(650,0),(350,350)]):board.cards[name].setPos(*pos)
                    w.add_connection(a,b,'right','left');j=board.junctions
                    ends={'source':edge_endpoint((a,b)),'target':note_endpoint(c,'top')}
                    if field=='source':ends={'source':note_endpoint(c,'top'),'target':edge_endpoint((a,b))}
                    j.commit(ends['source'],ends['target']);w.fit();board.set_zoom(.8);self.app.processEvents()
                    identity=j.data()['branch_links'][0]['id']
                    start=board.mapFromScene(board.cards[c].mapToScene(Card.PORTS['top']));end=board.mapFromScene(board.cards[c].mapToScene(Card.PORTS['right']))
                    QTest.mousePress(board.viewport(),Qt.MouseButton.LeftButton,pos=start);QTest.mouseMove(board.viewport(),end,30)
                    self.assertEqual(j.rewire,(identity,field))
                    QTest.mouseRelease(board.viewport(),Qt.MouseButton.LeftButton,pos=end)
                    self.assertEqual(j.data()['branch_links'][0][field],note_endpoint(c,'right'))
                    self.assertEqual(len(j.data()['branch_links']),1);self.assertEqual(w.connections,[(a,b)])
                    self.assertEqual(Boards(v).get(w.active_board)['branch_links'],j.data()['branch_links'])
                    QTest.mousePress(board.viewport(),Qt.MouseButton.LeftButton,pos=end);QTest.mouseMove(board.viewport(),start,30)
                    QTest.keyClick(board.viewport(),Qt.Key.Key_Escape);QTest.mouseRelease(board.viewport(),Qt.MouseButton.LeftButton,pos=start)
                    self.assertEqual(j.data()['branch_links'][0][field],note_endpoint(c,'right'))
                finally:w.close()

    def test_branch_triple_click_setting_and_undo(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a,b,c=[v.create(n) for n in ('A','B','C')];w=Window(root);w.show()
            try:
                board=w.board
                for name,pos in zip((a,b,c),[(0,0),(650,0),(350,350)]):board.cards[name].setPos(*pos)
                w.add_connection(a,b,'right','left');j=board.junctions;j.commit(edge_endpoint((a,b)),note_endpoint(c,'top'));w.fit();board.set_zoom(.8);self.app.processEvents()
                identity=j.data()['branch_links'][0]['id'];board.set_zoom(.3)
                def triple():
                    point=board.mapFromScene(j.items[identity].path().pointAtPercent(.25))
                    QTest.mouseClick(board.viewport(),Qt.MouseButton.LeftButton,pos=point)
                    QTest.mouseDClick(board.viewport(),Qt.MouseButton.LeftButton,pos=point)
                    QTest.mouseClick(board.viewport(),Qt.MouseButton.LeftButton,pos=point)
                w.prefs.set('triple_click_unlink',True)
                with patch.object(j,'edit') as edit:
                    triple();QTest.qWait(QApplication.doubleClickInterval()+30);edit.assert_not_called()
                self.assertFalse(j.data()['branch_links']);self.assertEqual(w.connections,[(a,b)])
                board.history.step(-1);self.assertEqual(len(j.data()['branch_links']),1)
                w.prefs.set('triple_click_unlink',False)
                with patch.object(j,'edit') as edit:
                    triple();QTest.qWait(QApplication.doubleClickInterval()+30);edit.assert_called_once_with(identity)
                self.assertEqual(len(j.data()['branch_links']),1)
            finally:w.prefs.set('triple_click_unlink',True);w.close()
