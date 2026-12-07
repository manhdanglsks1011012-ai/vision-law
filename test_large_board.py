import tempfile,unittest,copy,random,time
from pathlib import Path
from unittest.mock import patch
from PyQt6.QtCore import QPointF,Qt
from PyQt6.QtGui import QImage,QPainter
from PyQt6.QtWidgets import QApplication,QGraphicsItem
from app import Window
from storage import Vault
from pipe_interactions import nearest_pipe
from route_index import RouteIndex

class LargeBoardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def create(self,root,count=600):
        for i in range(count):(Path(root)/f'N{i:04}.md').write_text('Content',encoding='utf-8')
        w=Window(root);w.show();b=w.board;b.batch_moving=True
        for i,card in enumerate(b.cards.values()):card.setPos((i%30)*360,(i//30)*180)
        b.batch_moving=False;names=list(b.cards);pairs=[(names[i],names[i+1]) for i in range(len(names)-1) if (i+1)%30];w.connections=pairs;w.boards.get(w.active_board)['edges']=[list(pair) for pair in pairs];b.redraw_edges();b.set_zoom(.8);b.centerOn(500,200);self.app.processEvents();w.layout_timer.stop();b.history.tim.stop();return w,names
    def test_spatial_pick_incremental_drag_and_stable_junctions(self):
        with tempfile.TemporaryDirectory() as root:
            w,names=self.create(root)
            try:
                b=w.board;markers=list(b.junctions.markers);point=b.mapFromScene(QPointF(300,52))
                import pipe_interactions
                with patch('pipe_interactions.distance_to_pipe',wraps=pipe_interactions.distance_to_pipe) as distance:
                    self.assertIsNotNone(nearest_pipe(b,point));self.assertLess(distance.call_count,12)
                card=b.cards[names[0]];card._dragging=True
                with patch.object(b,'pipe_path',wraps=b.pipe_path) as routed:
                    card.setPos(card.pos()+QPointF(8,7));b.edge_redraw_timer.stop();b.redraw_edges(geometry_only=True);self.assertLessEqual(routed.call_count,2)
                card._dragging=False;self.assertEqual(b.junctions.markers,markers)
                path = b.edges[0].path()
                start, end = path.pointAtPercent(0), path.pointAtPercent(1)
                target = b.cards[names[1]]
                self.assertEqual(start.x(), card.mapToScene(card.PORTS['right']).x())
                self.assertEqual(end.x(), target.mapToScene(target.PORTS['left']).x())
                self.assertEqual(start.y(), end.y())
                self.assertTrue(card.sceneBoundingRect().contains(start))
                self.assertTrue(target.sceneBoundingRect().contains(end))
                with patch.object(b,'pipe_path',wraps=b.pipe_path) as routed:b.redraw_edges(geometry_only=True);routed.assert_not_called()
            finally:w.boards.get(w.active_board)['edges']=[];w.connections=[];w.close()
    def test_overview_draws_every_pipe_segment_at_fractional_zoom(self):
        from types import SimpleNamespace
        from PyQt6.QtCore import QLineF, QRectF
        from PyQt6.QtGui import QColor
        from board_overview import BoardOverview

        board = SimpleNamespace(window=SimpleNamespace(active_board='test'),
                                hovered_connection=None, cards={},
                                scene=lambda: SimpleNamespace(selectedItems=lambda: []))
        overview = BoardOverview(board)
        overview.active = True
        overview.dirty = False
        color = '#fc57a0'
        overview.paths = ({
            (0, 0): ({}, {color: [QLineF(30, 40, 150, 40),
                                  QLineF(150, 40, 150, 145),
                                  QLineF(150, 145, 240, 145)]})
        }, {})
        for offset in range(5):
            image = QImage(80, 40, QImage.Format.Format_RGB32)
            image.fill(Qt.GlobalColor.black)
            painter = QPainter(image)
            painter.translate(offset * .37, offset * .51)
            painter.scale(.15, .15)
            transform = painter.worldTransform()
            overview.paint(painter, QRectF(0, 0, 500, 260))
            painter.end()
            for x, y in ((80, 40), (150, 80), (200, 145)):
                point = transform.map(QPointF(x, y)).toPoint()
                self.assertTrue(any(image.pixelColor(point.x() + dx, point.y() + dy) == QColor(color)
                                    for dx in (-1, 0, 1) for dy in (-1, 0, 1)))

    def test_overview_remains_pickable_and_returns_to_detail(self):
        with tempfile.TemporaryDirectory() as root:
            w,names=self.create(root)
            try:
                b=w.board;original=copy.deepcopy(w.boards.get(w.active_board));b.set_zoom(.05);self.assertTrue(b.overview.active)
                card=b.cards[names[0]];self.assertTrue(card.flags()&QGraphicsItem.GraphicsItemFlag.ItemHasNoContents)
                point=b.mapFromScene(card.mapToScene(card.rect().center()));self.assertIs(b.itemAt(point),card)
                card.setSelected(True);self.assertIsNotNone(b.palette);image=QImage(b.viewport().size(),QImage.Format.Format_ARGB32);image.fill(Qt.GlobalColor.black);p=QPainter(image);b.viewport().render(p);p.end();self.assertFalse(b.overview.dirty)
                from PyQt6.QtTest import QTest
                QTest.mouseClick(b.viewport(),Qt.MouseButton.LeftButton,pos=point);self.app.processEvents();self.assertTrue(b.quick_preview.isVisible())
                self.assertEqual(w.boards.get(w.active_board)['positions'],original['positions']);self.assertEqual(w.boards.get(w.active_board)['edges'],original['edges'])
                b.set_zoom(.8);self.assertFalse(b.overview.active);self.assertFalse(card.flags()&QGraphicsItem.GraphicsItemFlag.ItemHasNoContents)
            finally:w.boards.get(w.active_board)['edges']=[];w.connections=[];w.close()
    def test_far_notes_expand_scene_and_stay_accessible(self):
        with tempfile.TemporaryDirectory() as root:
            w,names=self.create(root,2)
            try:
                b=w.board;card=b.cards[names[-1]];card.setPos(60000,70000);b.redraw_edges();b.centerOn(card);self.app.processEvents()
                self.assertTrue(b.sceneRect().contains(card.sceneBoundingRect()))
                self.assertIs(b.itemAt(b.mapFromScene(card.mapToScene(card.rect().center()))),card)
            finally:w.boards.get(w.active_board)['edges']=[];w.connections=[];w.close()

    def test_route_range_index_matches_exhaustive_geometry_after_moves(self):
        with tempfile.TemporaryDirectory() as root:
            w,names=self.create(root,150)
            try:
                b=w.board;index=RouteIndex(b);random.seed(4)
                for iteration in range(80):
                    name=random.choice(names);card=b.cards[name];card.setPos(random.randrange(-500,1000),random.randrange(-500,1000));index.changed(name)
                    vertical=bool(iteration%2);low=random.randrange(-100,700);high=low+300
                    values=[(c.y(),c.y()+104) if vertical else (c.x(),c.x()+260) for c in b.cards.values() if low-(260 if vertical else 104)<=(c.x() if vertical else c.y())<=high]
                    expected=(min(v[0] for v in values),max(v[1] for v in values)) if values else (float('inf'),float('-inf'))
                    self.assertEqual(index.query(vertical,low,high),expected)
            finally:w.boards.get(w.active_board)['edges']=[];w.connections=[];w.close()
    def test_reference_index_tracks_app_and_external_changes_without_full_reads(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a,b,c=[v.create(n) for n in ('A','B','C')];w=Window(root)
            try:
                v=w.vault;index=v.reference_index;old,revision=v.read(a);v.save(a,old+'\n[[B]]',revision)
                with patch.object(v,'read',wraps=v.read) as read:
                    self.assertEqual(index.related(b,'in')[0]['other'],a);read.assert_not_called()
                v.path(c).write_text('[[B]]',encoding='utf-8');index.last_check=0
                self.assertEqual({row['other'] for row in index.related(b,'in')},{a,c})
            finally:w.close()
    def test_reference_sync_only_reads_affected_sources(self):
        with tempfile.TemporaryDirectory() as root:
            w,names=self.create(root,90)
            try:
                w.boards.save();pair=w.connections[0];data=w.boards.get(w.active_board)
                data.setdefault('edge_styles',{})['\n'.join(pair)]={'label':'Changed reason'}
                with patch.object(w.vault,'read',wraps=w.vault.read) as read:w.boards.save();self.assertLessEqual(read.call_count,4)
                self.assertIn('Changed reason',w.vault.read(pair[0])[0])
            finally:w.boards.get(w.active_board)['edges']=[];w.connections=[];w.close()
    def test_history_shares_unchanged_data_without_mutating_earlier_states(self):
        with tempfile.TemporaryDirectory() as root:
            w,names=self.create(root,60)
            try:
                history=w.board.history;history.activate();history.commit();states,index=history.entries[history.key];before=states[index]
                w.board.horizontalScrollBar().setValue(w.board.horizontalScrollBar().value()+50);history.commit();states,index=history.entries[history.key]
                self.assertIs(states[index]['data']['positions'],before['data']['positions'])
                original=copy.deepcopy(before['data']['positions']);w.board.cards[names[0]].setPos(88,77);history.commit();self.assertEqual(before['data']['positions'],original)
            finally:w.boards.get(w.active_board)['edges']=[];w.connections=[];w.close()

    def test_deep_branch_chain_validates_traverses_and_prunes_without_recursion(self):
        from branch_graph import validate,endpoint_notes,prune,contributions
        board={'id':'b','name':'Board','positions':{n:[0,0] for n in ('A.md','B.md','C.md')},'edges':[['A.md','B.md']],'branch_links':[]}
        for i in range(2500):
            source={'kind':'edge','edge':['A.md','B.md']} if i==0 else {'kind':'branch','id':str(i-1)}
            board['branch_links'].append({'id':str(i),'source':source,'target':{'kind':'note','note':'C.md','port':'left'}})
        validate(board,lambda path:None);self.assertEqual(endpoint_notes(board,{'kind':'branch','id':'2499'}),{'A.md','B.md','C.md'})
        self.assertEqual(sum(1 for _ in contributions(board)),5000)
        board['edges']=[];prune(board);self.assertFalse(board['branch_links'])

    def test_drag_refreshes_only_dependent_branches(self):
        from branch_graph import edge_endpoint,note_endpoint
        with tempfile.TemporaryDirectory() as root:
            w,names=self.create(root,150)
            try:
                b=w.board;j=b.junctions
                j.commit(edge_endpoint(w.connections[0]),note_endpoint(names[20],'left'))
                j.commit(edge_endpoint(w.connections[90]),note_endpoint(names[130],'left'))
                unaffected_id=j.data()['branch_links'][-1]['id'];unaffected=j.items[unaffected_id]
                card=b.cards[names[0]];card._dragging=True
                with patch.object(unaffected,'setPath',wraps=unaffected.setPath) as route:
                    card.setPos(card.pos()+QPointF(8,7));b.edge_redraw_timer.stop();b.redraw_edges(geometry_only=True);route.assert_not_called()
                card._dragging=False;self.assertIs(j.items[unaffected_id],unaffected)
            finally:w.boards.get(w.active_board)['edges']=[];w.connections=[];w.boards.get(w.active_board)['branch_links']=[];w.close()

    def test_fit_enters_overview_and_incremental_note_creation_keeps_scene(self):
        with tempfile.TemporaryDirectory() as root:
            w,names=self.create(root)
            try:
                b=w.board;w.fit();self.assertTrue(b.overview.active);self.assertTrue(all(not marker.isVisible() for marker in b.junctions.markers))
                b.set_zoom(.8);self.assertFalse(b.overview.active)
                original=b.cards[names[0]]
                with patch.object(w,'reload',wraps=w.reload) as reload,patch.object(b,'pipe_path',wraps=b.pipe_path) as route:
                    name=w.create_in_folder('');self.assertIsNotNone(name);reload.assert_not_called();self.assertEqual(route.call_count,0)
                self.assertIs(b.cards[names[0]],original);self.assertIn(name,w.tree_items);self.assertIn(name,w.names);self.assertTrue(w.vault.path(name).exists());self.assertEqual(w.current_document,name)
            finally:w.boards.get(w.active_board)['edges']=[];w.connections=[];w.close()
