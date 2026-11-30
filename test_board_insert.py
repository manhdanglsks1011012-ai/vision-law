import tempfile,unittest,copy,random
from unittest.mock import patch
from PyQt6.QtCore import Qt,QPointF,QRectF
from PyQt6.QtWidgets import QApplication,QDialog
from PyQt6.QtTest import QTest
from app import Window
from storage import Vault
from boards import Boards
from board_insert import BoardInsertPicker,OccupiedIndex,merged,PADDING
from branch_graph import edge_endpoint,note_endpoint,branch_endpoint


class BoardInsertTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def setUp(self):
        self.warning_patch=patch('app.QMessageBox.warning');self.warning=self.warning_patch.start()
        self.temp=tempfile.TemporaryDirectory();self.v=Vault(self.temp.name)
        self.a,self.b,self.c,self.d=[self.v.create(n) for n in ('A','B','C','D')]
        self.w=Window(self.temp.name);self.w.show();self.w.prefs.set('autosave',True)
        self.target=self.w.active_board
        for name in (self.b,self.c,self.d):self.w.remove_from_board(name)
        self.w.board.cards[self.a].setPos(0,0);self.w.save_layout()
        self.source=self.w.boards.create('Sơ đồ nguồn');data=self.w.boards.get(self.source)
        data.update(positions={self.b:[0,0],self.c:[650,100],self.d:[300,400]},edges=[[self.b,self.c]],
                    ports={self.b+'\n'+self.c:{'source':'top','target':'top'}},
                    styles={self.b:{'tier':3,'color':'#f39452','custom_color':False}},
                    edge_styles={self.b+'\n'+self.c:{'route_gap':90,'label':'hello'}},
                    relation_categories=[{'id':'custom','name':'Thử nghiệm','color':'#66aaff'}],relation_defaults_version=1,relation_color_version=2,
                    edge_categories={self.b+'\n'+self.c:['custom']},
                    branch_links=[{'id':'one','source':edge_endpoint((self.b,self.c)),'target':note_endpoint(self.d,'top'),'categories':['custom'],'note':'nhánh'},
                                  {'id':'two','source':branch_endpoint('one'),'target':note_endpoint(self.c,'bottom'),'categories':[],'note':''}],
                    regions=[{'id':'region','name':'Chương I','color':'#66aa66','rect':[-30,-150,1000,700]}])
        self.w.boards.save();self.original=copy.deepcopy(data);self.w.show_board(self.target);self.w.board.set_zoom(.6);self.app.processEvents()
    def tearDown(self):self.w.board.placement.cancel();self.w.close();self.temp.cleanup();self.warning_patch.stop()
    def test_snapshot_placement_persistence_undo_and_redo(self):
        p=self.w.board.placement;self.assertTrue(p.start(self.source));self.assertTrue(p.valid);self.assertTrue(p.overlay.isVisible())
        self.assertEqual(set(self.w.board.cards),{self.a});self.assertEqual(self.w.boards.get(self.source),self.original)
        offset=p.rect.topLeft()-p.box.topLeft();self.assertTrue(p.place());data=self.w.boards.get(self.target)
        self.assertEqual(set(self.w.board.cards),{self.a,self.b,self.c,self.d})
        for name,(x,y) in self.original['positions'].items():self.assertEqual(data['positions'][name],[x+offset.x(),y+offset.y()])
        self.assertEqual(data['ports'],self.original['ports']);self.assertEqual(data['edge_styles'],self.original['edge_styles']);self.assertEqual(data['styles'][self.b]['tier'],3)
        self.assertNotEqual(data['branch_links'][0]['id'],'one');self.assertEqual(data['branch_links'][1]['source']['id'],data['branch_links'][0]['id'])
        category=data['edge_categories'][self.b+'\n'+self.c][0];self.assertEqual(data['branch_links'][0]['categories'],[category])
        self.assertTrue(any(c['id']==category and c['name']=='Thử nghiệm' for c in data['relation_categories']))
        self.assertEqual(data['regions'][0]['rect'][:2],[-30+offset.x(),-150+offset.y()]);self.assertNotEqual(data['regions'][0]['id'],'region')
        self.assertEqual(Boards(self.v).get(self.target)['positions'],data['positions']);self.assertEqual(self.w.boards.get(self.source),self.original)
        self.w.board.history.step(-1);self.assertEqual(set(self.w.board.cards),{self.a})
        self.w.board.history.step(1);self.assertEqual(set(self.w.board.cards),{self.a,self.b,self.c,self.d})
        self.assertEqual(len(self.v.notes()),4)
    def test_overlap_padding_cancel_and_right_click_recovery(self):
        p=self.w.board.placement;p.start(self.source);before=copy.deepcopy(self.w.boards.get(self.target))
        p.anchor=QPointF(130,52);p.position=None;p.refresh();self.assertFalse(p.valid);self.assertFalse(p.place())
        self.assertFalse(p.is_free(QRectF(270,0,100,100)));self.assertTrue(p.is_free(QRectF(260+PADDING+1,0,100,100)))
        QTest.keyClick(self.w.board,Qt.Key.Key_Escape);self.assertIsNone(p.source);self.assertEqual(self.w.boards.get(self.target),before)
        p.start(self.source);QTest.mouseClick(self.w.board.viewport(),Qt.MouseButton.RightButton,pos=self.w.board.viewport().rect().center())
        self.assertIsNone(p.source)
        # Next normal right click is not swallowed forever after cancelling placement.
        with patch('app.QMenu.exec') as menu:
            QTest.mouseClick(self.w.board.viewport(),Qt.MouseButton.RightButton,pos=self.w.board.mapFromScene(QPointF(130,52)))
        self.assertFalse(p.suppress_right)
    def test_picker_and_existing_notes_guard(self):
        dialog=BoardInsertPicker(self.w);self.assertEqual(dialog.selected_id(),self.source);self.assertTrue(dialog.place.isEnabled())
        dialog.search.setText('missing');self.assertFalse(dialog.place.isEnabled());dialog.search.setText('nguồn');self.assertTrue(dialog.place.isEnabled());dialog.close()
        self.w.add_to_board([self.b]);dialog=BoardInsertPicker(self.w);self.assertFalse(dialog.place.isEnabled());self.assertIn('đã nằm',dialog.info.text());dialog.close()
        self.assertFalse(self.w.board.placement.start(self.source))
        self.w.remove_from_board(self.b);self.w.set_board_view_only(True);self.assertFalse(self.w.board.placement.start(self.source))
    def test_mouse_placement_and_zoom(self):
        board=self.w.board;p=board.placement;p.start(self.source)
        point=board.mapFromScene(p.anchor);board.centerOn(p.anchor);point=board.mapFromScene(p.anchor)
        QTest.mouseMove(board.viewport(),point);self.app.processEvents();self.assertTrue(p.valid)
        center=QPointF(p.anchor);board.set_zoom(.3);p.refresh();self.assertAlmostEqual(p.rect.width(),p.box.width())
        point=board.mapFromScene(center);QTest.mouseClick(board.viewport(),Qt.MouseButton.LeftButton,pos=point)
        self.assertIsNone(p.source);self.assertIn(self.b,board.cards);self.assertIsNone(board.connecting)
    def test_occupied_index_matches_brute_force(self):
        random.seed(9);rects=[QRectF(random.uniform(-5000,5000),random.uniform(-5000,5000),random.uniform(20,1000),random.uniform(20,1000)) for _ in range(1000)]
        index=OccupiedIndex(rects)
        for _ in range(200):
            query=QRectF(random.uniform(-5500,5500),random.uniform(-5500,5500),300,200)
            self.assertEqual(index.intersects(query),any(query.intersects(r) for r in rects))

    def test_picker_entry_starts_placement_without_adding_cards(self):
        from note_picker import NotePicker
        def choose(dialog):
            with patch.object(BoardInsertPicker,'exec',return_value=QDialog.DialogCode.Accepted):dialog.choose_board()
            return dialog.result()
        with patch.object(NotePicker,'exec',choose),patch.object(self.w,'fit') as fit:self.w.add_notes_dialog();fit.assert_not_called()
        self.assertIsNotNone(self.w.board.placement.source);self.assertEqual(set(self.w.board.cards),{self.a})

    def test_failed_save_preserves_target_and_allows_retry(self):
        p=self.w.board.placement;p.start(self.source);before=copy.deepcopy(self.w.boards.get(self.target));save=self.w.boards.save;count=0
        def fail_second():
            nonlocal count
            count+=1
            if count==2:raise OSError('test write failure')
            return save()
        with patch.object(self.w.boards,'save',side_effect=fail_second):self.assertFalse(p.place())
        after=copy.deepcopy(self.w.boards.get(self.target));after.pop('view',None);before.pop('view',None)
        self.assertEqual(after,before);self.assertEqual(set(self.w.board.cards),{self.a})
        self.assertIsNotNone(p.source);self.assertTrue(p.place())

    def test_switch_or_readonly_cancels_pending_placement(self):
        p=self.w.board.placement;p.start(self.source);self.w.set_board_view_only(True);p.refresh();self.assertIsNone(p.source)
        self.w.set_board_view_only(False);p.start(self.source);self.w.show_board(self.source);p.refresh();self.assertIsNone(p.source)
