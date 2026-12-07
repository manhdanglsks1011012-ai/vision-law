import tempfile,unittest,copy
from unittest.mock import patch
from PyQt6.QtCore import Qt,QPoint,QPointF,QRectF
from PyQt6.QtGui import QPainter,QImage
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication,QDialog,QTableWidget
from app import Window
from boards import Boards
from storage import Vault
from board_regions import RegionDialog,validate_regions
from branch_graph import edge_endpoint,note_endpoint

class BoardRegionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def setup_board(self,root):
        v=Vault(root);names=[v.create(n) for n in ('A','B','C')];w=Window(root);w.show();b=w.board
        for name,pos in zip(names,[(0,0),(500,0),(1100,500)]):b.cards[name].setPos(*pos)
        w.add_connection(names[0],names[1],'right','left');w.fit();b.set_zoom(.65);self.app.processEvents()
        return v,w,names
    def marquee(self,b,rect):
        start=b.mapFromScene(rect.topLeft());end=b.mapFromScene(rect.bottomRight())
        QTest.mousePress(b.viewport(),Qt.MouseButton.RightButton,pos=start)
        QTest.mouseMove(b.viewport(),end,30)
        QTest.mouseRelease(b.viewport(),Qt.MouseButton.RightButton,pos=end)
    def test_right_drag_selection_group_move_pipes_and_undo(self):
        with tempfile.TemporaryDirectory() as root:
            v,w,(a,b,c)=self.setup_board(root)
            try:
                board=w.board;j=board.junctions;j.commit(edge_endpoint((a,b)),note_endpoint(c,'left'))
                self.marquee(board,QRectF(-30,-30,820,170))
                self.assertEqual({name for name,card in board.cards.items() if card.isSelected()},{a,b})
                self.assertTrue(board.regions.bar.isVisible());self.assertIsNone(board.connecting)
                positions={name:QPointF(card.pos()) for name,card in board.cards.items()};edge=board.edges[0].path().pointAtPercent(0);branch=j.items[next(iter(j.items))].path().pointAtPercent(0)
                source=board.mapFromScene(board.cards[a].pos()+QPointF(80,50));target=source+board.mapFromScene(QPointF(60,100))-board.mapFromScene(QPointF(0,0))
                QTest.mousePress(board.viewport(),Qt.MouseButton.LeftButton,pos=source);QTest.mouseMove(board.viewport(),target,30);QTest.mouseRelease(board.viewport(),Qt.MouseButton.LeftButton,pos=target)
                delta=board.cards[a].pos()-positions[a];self.assertGreater(delta.manhattanLength(),20)
                self.assertEqual(board.cards[b].pos()-positions[b],delta);self.assertEqual(board.cards[c].pos(),positions[c])
                self.assertEqual(board.edges[0].path().pointAtPercent(0),edge+delta)
                self.assertNotEqual(j.items[next(iter(j.items))].path().pointAtPercent(0),branch)
                saved=Boards(v).get(w.active_board);self.assertEqual(saved['positions'][a],[board.cards[a].x(),board.cards[a].y()])
                board.history.step(-1);self.assertEqual(board.cards[a].pos(),positions[a]);self.assertEqual(board.cards[b].pos(),positions[b])
                board.history.step(1);self.assertEqual(board.cards[a].pos(),positions[a]+delta)
            finally:w.close()
    def test_region_create_palette_persistence_and_read_only_visibility(self):
        with tempfile.TemporaryDirectory() as root:
            v,w,names=self.setup_board(root)
            try:
                board=w.board;r=board.regions;rect=QRectF(-30,-50,850,220);r.select(rect)
                def accept(dialog):
                    dialog.name.setText('Chương I — Luật Thi hành án dân sự');dialog.choose('#91dcac')
                    self.assertEqual(dialog.findChild(QTableWidget).rowCount(),6)
                    return QDialog.DialogCode.Accepted
                with patch.object(RegionDialog,'exec',accept):r.create()
                data=r.data();self.assertEqual(len(data['regions']),1);region=copy.deepcopy(data['regions'][0]);identity=region['id']
                self.assertEqual(Boards(v).get(w.active_board)['regions'],[region]);self.assertEqual(region['color'],'#91dcac')
                board.history.step(-1);self.assertFalse(r.data().get('regions'));board.history.step(1);self.assertEqual(r.data()['regions'],[region])
                w.set_board_view_only(True);r.toggle(False);self.assertFalse(Boards(v).get(w.active_board)['show_regions'])
                with patch.object(RegionDialog,'exec') as dialog:r.edit(identity);dialog.assert_not_called()
                r.remove(identity);self.assertEqual(r.data()['regions'],[region]);self.assertFalse(r.bar.isVisible())
                r.toggle(True);self.assertTrue(r.data()['show_regions'])
                image=QImage(1000,500,QImage.Format.Format_ARGB32);image.fill(Qt.GlobalColor.black);p=QPainter(image);r.paint(p);p.end()
                w.set_board_view_only(False);r.remove(identity);self.assertFalse(r.data()['regions']);self.assertEqual(len(board.cards),3)
            finally:w.close()
    def test_validation(self):
        region={'id':'id','name':'Chương 1','color':'#86bc83','rect':[0,0,500,300]};validate_regions({'regions':[region]})
        for field,value in [('rect',[0,0,-1,2]),('rect',[0,0,float('nan'),2]),('color','bad-color'),('name','')]:
            changed=dict(region);changed[field]=value
            with self.assertRaises(ValueError):validate_regions({'regions':[changed]})

    def test_marquee_does_not_rebuild_pipes_or_emit_per_card_selection_changes(self):
        from PyQt6.QtTest import QSignalSpy
        from app import Card
        with tempfile.TemporaryDirectory() as root:
            v,w,names=self.setup_board(root)
            try:
                board=w.board
                # Stress the selection path without creating hundreds of disk files.
                for index in range(300):
                    card=Card(board,names[0],[(index%20)*310,(index//20)*160]);board.cards['virtual-'+str(index)]=card;board.scene().addItem(card)
                spy=QSignalSpy(board.scene().selectionChanged)
                with patch.object(board,'redraw_edges') as redraw,patch.object(board,'show_palette') as palette:
                    board.regions.origin=QPointF(-30,-30)
                    board.regions.bounds={name:card.mapRectToScene(card.rect()) for name,card in board.cards.items()}
                    for size in range(100,900,40):board.regions.select(QRectF(-30,-30,size,size))
                    self.assertEqual(len(spy),0);redraw.assert_not_called();palette.assert_not_called()
                    selected=sum(card.isSelected() for card in board.cards.values());self.assertGreater(selected,5)
                board.regions.clear()
                for name in list(board.cards):
                    if name.startswith('virtual-'):board.scene().removeItem(board.cards.pop(name))
            finally:w.close()

    def test_context_menu_during_right_press_is_deferred_and_drag_suppressed(self):
        from PyQt6.QtGui import QContextMenuEvent
        with tempfile.TemporaryDirectory() as root:
            v,w,names=self.setup_board(root)
            try:
                board=w.board;start=board.mapFromScene(QPointF(-30,-30));end=board.mapFromScene(QPointF(820,170))
                event=QContextMenuEvent(QContextMenuEvent.Reason.Mouse,start,board.viewport().mapToGlobal(start))
                with patch('app.QMenu.exec') as menu:
                    QTest.mousePress(board.viewport(),Qt.MouseButton.RightButton,pos=start)
                    board.contextMenuEvent(event);menu.assert_not_called()
                    QTest.mouseMove(board.viewport(),end,30);QTest.mouseRelease(board.viewport(),Qt.MouseButton.RightButton,pos=end)
                    self.app.processEvents();board.contextMenuEvent(event);menu.assert_not_called()
                    self.assertTrue(board.regions.bar.isVisible())
                    QTest.mousePress(board.viewport(),Qt.MouseButton.RightButton,pos=start)
                    board.contextMenuEvent(event);menu.assert_not_called()
                    QTest.mouseRelease(board.viewport(),Qt.MouseButton.RightButton,pos=start);self.app.processEvents()
                    menu.assert_called_once()
            finally:w.close()

    def test_screen_sized_flag_delete_button_and_undo_preserve_notes(self):
        with tempfile.TemporaryDirectory() as root:
            v,w,names=self.setup_board(root)
            try:
                board=w.board;r=board.regions
                region={'id':'chapter','name':'Chương I — Luật Thi hành án dân sự','color':'#86bc83','rect':[-30,-70,850,300]}
                r.data()['regions']=[region];w.boards.save();board.history.commit();r.update_flags();self.app.processEvents()
                flag=r.flags['chapter'];self.assertTrue(flag.isVisible());width=flag.width()
                board.set_zoom(.1);self.app.processEvents();r.update_flags()
                self.assertTrue(flag.isVisible())
                self.assertLess(flag.width(),width)
                self.assertNotIn('Cấp 1',flag.label.text())
                self.assertIn(region['name'],flag.toolTip())
                bounds = board.mapFromScene(QRectF(*region['rect'])).boundingRect()
                self.assertTrue(bounds.contains(flag.geometry()))
                board.set_zoom(.65);r.update_flags()
                self.assertIn('Cấp 1',flag.label.text())
                before_notes={name:v.read(name)[0] for name in names};edges=list(w.connections)
                QTest.mouseClick(flag,Qt.MouseButton.LeftButton);self.assertEqual(r.selected_region,'chapter');QTest.mouseClick(r.region_actions['delete'],Qt.MouseButton.LeftButton)
                self.assertFalse(r.data()['regions']);self.assertNotIn('chapter',r.flags);self.assertEqual(w.connections,edges)
                self.assertEqual({name:v.read(name)[0] for name in names},before_notes)
                self.assertFalse(Boards(v).get(w.active_board)['regions'])
                board.history.step(-1);self.assertEqual(len(r.data()['regions']),1);self.assertIn('chapter',r.flags)
                w.set_board_view_only(True);self.assertTrue(r.flags['chapter'].remove_button.isHidden())
                r.toggle(False);self.assertTrue(r.flags['chapter'].isHidden());r.toggle(True);self.assertFalse(r.flags['chapter'].isHidden())
            finally:w.close()

    def test_left_drag_blank_inside_selection_moves_entire_group(self):
        for zoom in (.14,.65):
            with self.subTest(zoom=zoom),tempfile.TemporaryDirectory() as root:
                v,w,(a,b,c)=self.setup_board(root)
                try:
                    board=w.board;board.set_zoom(zoom);board.regions.select(QRectF(-30,-30,820,230))
                    before={name:QPointF(card.pos()) for name,card in board.cards.items()};pipe=board.edges[0].path().pointAtPercent(0)
                    start=board.mapFromScene(QPointF(380,180));end=start+QPoint(60,40)
                    self.assertIsNone(board.itemAt(start))
                    QTest.mousePress(board.viewport(),Qt.MouseButton.LeftButton,pos=start);QTest.mouseMove(board.viewport(),end,30);QTest.mouseRelease(board.viewport(),Qt.MouseButton.LeftButton,pos=end)
                    delta=board.cards[a].pos()-before[a];self.assertGreater(delta.manhattanLength(),10)
                    self.assertEqual(board.cards[b].pos()-before[b],delta);self.assertEqual(board.cards[c].pos(),before[c]);self.assertEqual(board.edges[0].path().pointAtPercent(0),pipe+delta)
                    board.history.step(-1);self.assertEqual(board.cards[a].pos(),before[a]);self.assertEqual(board.cards[b].pos(),before[b])
                    board.history.step(1);self.assertLess((board.cards[a].pos()-(before[a]+delta)).manhattanLength(),.0002)
                finally:w.close()

    def test_click_and_escape_do_not_move_selected_group(self):
        with tempfile.TemporaryDirectory() as root:
            v,w,(a,b,c)=self.setup_board(root)
            try:
                board=w.board;r=board.regions;r.select(QRectF(-30,-30,820,230));before={n:QPointF(card.pos()) for n,card in board.cards.items()}
                start=board.mapFromScene(QPointF(380,180))
                with patch.object(w,'save_layout') as save:
                    QTest.mouseClick(board.viewport(),Qt.MouseButton.LeftButton,pos=start);save.assert_not_called()
                self.assertIsNotNone(r.selection)
                QTest.mousePress(board.viewport(),Qt.MouseButton.LeftButton,pos=start);QTest.mouseMove(board.viewport(),start+QPoint(50,50),30)
                QTest.keyClick(board,Qt.Key.Key_Escape);QTest.mouseRelease(board.viewport(),Qt.MouseButton.LeftButton,pos=start)
                self.assertEqual({n:card.pos() for n,card in board.cards.items()},before)
            finally:w.close()
