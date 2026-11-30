import tempfile,unittest,copy
from unittest.mock import patch
from PyQt6.QtCore import Qt,QPoint,QRectF
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication,QMenu
from app import Window
from storage import Vault
from boards import Boards
from board_regions import validate_regions

class RegionLevelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.v=Vault(self.temp.name);self.note=self.v.create('A');self.w=Window(self.temp.name);self.w.show();self.r=self.w.board.regions;self.app.processEvents()
    def tearDown(self):self.w.close();self.temp.cleanup()
    def draw(self):
        self.w.create_region_button.click();e=self.r.frame_editor
        start=QPoint(80,110);end=QPoint(420,330)
        QTest.mousePress(e,Qt.MouseButton.LeftButton,pos=start);QTest.mouseMove(e,end,20);QTest.mouseRelease(e,Qt.MouseButton.LeftButton,pos=end)
        return e
    def test_draft_draw_resize_move_confirm_and_undo(self):
        positions={n:card.pos() for n,card in self.w.board.cards.items()};e=self.draw();self.assertTrue(e.has_rect)
        self.assertFalse(self.r.data().get('regions'));self.assertFalse(e.done.isEnabled())
        original=list(e.region['rect']);start=e.handles()['se'].toPoint()
        QTest.mousePress(e,Qt.MouseButton.LeftButton,pos=start);QTest.mouseMove(e,start+QPoint(40,30),20);QTest.mouseRelease(e,Qt.MouseButton.LeftButton,pos=start+QPoint(40,30))
        self.assertNotEqual(e.region['rect'][2:],original[2:]);self.assertFalse(Boards(self.v).get(self.w.active_board).get('regions'))
        start=e.screen_rect().center().toPoint();before=list(e.region['rect'])
        QTest.mousePress(e,Qt.MouseButton.LeftButton,pos=start);QTest.mouseMove(e,start+QPoint(25,15),20);QTest.mouseRelease(e,Qt.MouseButton.LeftButton,pos=start+QPoint(25,15))
        self.assertNotEqual(e.region['rect'][:2],before[:2]);e.name.setText('Chương I');e.level.setCurrentIndex(2);self.assertTrue(e.done.isEnabled());e.done.click()
        region=copy.deepcopy(self.r.data()['regions'][0]);self.assertEqual(region['level'],3);self.assertIsNone(self.r.frame_editor)
        self.assertEqual(Boards(self.v).get(self.w.active_board)['regions'],[region]);self.assertEqual({n:card.pos() for n,card in self.w.board.cards.items()},positions)
        self.w.board.history.step(-1);self.assertFalse(self.r.data().get('regions'));self.w.board.history.step(1);self.assertEqual(self.r.data()['regions'],[region])
    def test_cancel_creates_no_region_and_readonly_blocks_create(self):
        e=self.draw();e.name.setText('Draft');QTest.keyClick(e,Qt.Key.Key_Escape)
        self.assertIsNone(self.r.frame_editor);self.assertFalse(self.r.data().get('regions'));self.assertFalse(Boards(self.v).get(self.w.active_board).get('regions'))
        self.w.set_board_view_only(True);self.assertFalse(self.w.create_region_button.isEnabled());self.r.start_create();self.assertIsNone(self.r.frame_editor)
    def test_level_filter_visibility_persistence_and_existing_default(self):
        data=self.r.data();data['regions']=[{'id':str(i),'name':'Region '+str(i),'color':'#86bc83','rect':[i*30,i*20,400,300],'level':i} for i in range(1,6)]
        data['regions'].append({'id':'old','name':'Old region','color':'#86bc83','rect':[0,0,400,300]});self.w.boards.save()
        for level in range(1,6):
            self.r.set_level_filter(level)
            for region in data['regions']:
                self.assertEqual(self.r.visible(region),region.get('level',1)==level)
                if region.get('level',1)!=level:self.assertTrue(self.r.flags[region['id']].isHidden())
            self.assertEqual(Boards(self.v).get(self.w.active_board)['region_level_filter'],level)
        self.w.set_board_view_only(True);self.r.set_level_filter(2);self.assertTrue(self.r.visible(data['regions'][1]))
        self.r.set_level_filter(0);self.assertTrue(all(self.r.visible(r) for r in data['regions']))
    def test_filter_menu_changes_exact_level(self):
        def choose(menu,*_):
            sub=next(a.menu() for a in menu.actions() if a.menu() and a.text()=='Hiển thị theo cấp')
            next(a for a in sub.actions() if a.text()=='Chỉ cấp 4').trigger()
        with patch.object(QMenu,'exec',choose):self.r.menu(QPoint(0,0))
        self.assertEqual(self.r.data()['region_level_filter'],4);e=self.draw();self.assertEqual(e.level.currentIndex(),3)
    def test_bad_levels_rejected(self):
        region={'id':'r','name':'Region','color':'#86bc83','rect':[0,0,10,10]}
        validate_regions({'regions':[region]})
        for value in (0,6,True,'1',1.5):
            with self.assertRaises(ValueError):validate_regions({'regions':[{**region,'level':value}]})
        for value in (-1,6,True,'1'):
            with self.assertRaises(ValueError):validate_regions({'regions':[],'region_level_filter':value})
