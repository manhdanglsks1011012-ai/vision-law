import tempfile,unittest
from unittest.mock import patch
from PyQt6.QtCore import Qt,QPointF,QPoint
from PyQt6.QtWidgets import QApplication,QMenu
from PyQt6.QtTest import QTest
from app import Window
from storage import Vault

class RegionSelectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();v=Vault(self.temp.name);v.create('A');self.w=Window(self.temp.name);self.w.show();self.b=self.w.board;self.r=self.b.regions
        self.r.data()['regions']=[{'id':'parent','name':'Chương I','color':'#86bc83','level':1,'rect':[-500,-500,2000,1500]},{'id':'child','name':'Mục 1','color':'#6699aa','level':2,'rect':[-300,-200,700,400]}]
        self.w.boards.save();self.b.set_zoom(.6);self.r.update_flags();self.app.processEvents()
    def tearDown(self):self.w.close();self.temp.cleanup()
    def test_click_background_selects_deepest_without_moving_notes(self):
        before={name:card.pos() for name,card in self.b.cards.items()};point=self.b.mapFromScene(QPointF(-100,-100))
        QTest.mouseClick(self.b.viewport(),Qt.MouseButton.LeftButton,pos=point)
        self.assertEqual(self.r.selected_region,'child');self.assertTrue(self.r.region_bar.isVisible());self.assertEqual({name:card.pos() for name,card in self.b.cards.items()},before)
        self.r.region_actions['frame'].click();self.assertIsNotNone(self.r.frame_editor);self.assertEqual(self.r.frame_editor.region['id'],'child')
    def test_flag_selects_parent_and_global_menu_no_longer_lists_regions(self):
        QTest.mouseClick(self.r.flags['parent'],Qt.MouseButton.LeftButton);self.assertEqual(self.r.selected_region,'parent')
        def check(menu,*_):
            self.assertFalse(any('Chương I' in a.text() or 'Mục 1' in a.text() for a in menu.actions()))
            self.assertTrue(any(a.text()=='Hiển thị theo cấp' for a in menu.actions()))
        with patch.object(QMenu,'exec',check):self.r.menu(QPoint())
        self.r.region_actions['notes'].click();self.assertIsNone(self.r.selected_region);self.assertIsNotNone(self.r.selection)
    def test_drag_still_pans_and_readonly_does_not_edit(self):
        start=self.b.mapFromScene(QPointF(-100,-100));end=start+QPoint(40,30)
        QTest.mousePress(self.b.viewport(),Qt.MouseButton.LeftButton,pos=start);QTest.mouseMove(self.b.viewport(),end,20);QTest.mouseRelease(self.b.viewport(),Qt.MouseButton.LeftButton,pos=end)
        self.assertIsNone(self.r.selected_region)
        self.w.set_board_view_only(True);self.r.select_region('parent');self.assertIsNone(self.r.selected_region);self.assertFalse(self.r.region_bar.isVisible())
