import tempfile,unittest,copy
from unittest.mock import patch
from PyQt6.QtWidgets import QApplication,QDialog
from app import Window
from storage import Vault
from boards import Boards
from branch_graph import edge_endpoint,note_endpoint
from board_find import BoardFindPicker

class BoardTierTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.v=Vault(self.temp.name);self.a,self.n2,self.c=[self.v.create(x) for x in ('A','B','C')]
        self.w=Window(self.temp.name);self.w.show();self.b=self.w.board;self.w.prefs.set('autosave',True)
        for name,tier in ((self.a,1),(self.n2,1),(self.c,7)):self.b.set_style(name,tier=tier)
        self.w.add_connection(self.a,self.n2,'right','left');self.w.add_connection(self.n2,self.c,'right','left')
        self.b.junctions.commit(edge_endpoint((self.a,self.n2)),note_endpoint(self.c,'top'))
    def tearDown(self):self.w.close();self.temp.cleanup()
    def test_filter_notes_edges_branches_preserves_storage(self):
        data=self.w.boards.get(self.w.active_board);before=copy.deepcopy(data['positions']);edges=copy.deepcopy(data['edges'])
        self.b.tiers.set(1)
        self.assertTrue(self.b.cards[self.a].isVisible());self.assertTrue(self.b.cards[self.n2].isVisible());self.assertFalse(self.b.cards[self.c].isVisible())
        self.assertTrue(self.b._edge_map[(self.a,self.n2)].isVisible());self.assertFalse(self.b._edge_map[(self.n2,self.c)].isVisible());self.assertFalse(next(iter(self.b.junctions.items.values())).isVisible())
        self.b.cancel_connection();self.assertFalse(next(iter(self.b.junctions.items.values())).isVisible())
        self.w.save_layout();saved=Boards(self.v).get(self.w.active_board);self.assertEqual(saved['positions'],before);self.assertEqual(saved['edges'],edges);self.assertEqual(saved['visible_tier'],1)
        self.w.reload();self.assertEqual(self.w.tier_filter_combo.currentIndex(),1);self.assertFalse(self.b.cards[self.c].isVisible())
        self.b.tiers.set(0);self.assertTrue(all(c.isVisible() for c in self.b.cards.values()));self.assertTrue(all(e.isVisible() for e in self.b.edges));self.assertTrue(next(iter(self.b.junctions.items.values())).isVisible())
    def test_filter_not_in_undo_and_readonly_and_selection(self):
        self.b.history.commit();self.b.tiers.set(1);self.b.history.commit();self.w.set_board_view_only(True);self.b.tiers.set(7)
        self.assertTrue(self.b.cards[self.c].isVisible());self.assertFalse(self.b.cards[self.a].isVisible())
        self.w.set_board_view_only(False)
        from PyQt6.QtCore import QRectF
        self.b.regions.select(QRectF(-10000,-10000,20000,20000));self.assertFalse(self.b.cards[self.a].isSelected())
        self.b.tiers.set(1);self.b.cards[self.a].setPos(300,500);self.b.history.commit();self.b.tiers.set(7);self.b.history.step(-1)
        self.assertEqual(self.w.tier_filter_combo.currentIndex(),7);self.assertFalse(self.b.cards[self.a].isVisible())
    def test_tier_change_hides_card_and_finder_can_reveal_hidden_target(self):
        self.b.tiers.set(1);self.b.set_style(self.a,tier=3);self.assertFalse(self.b.cards[self.a].isVisible())
        def choose(p):p.listing.setCurrentItem(p.rows[self.c]);return QDialog.DialogCode.Accepted
        with patch.object(BoardFindPicker,'exec',choose):self.w.find_on_board()
        self.assertEqual(self.w.tier_filter_combo.currentIndex(),0);self.assertTrue(self.b.cards[self.c].isVisible())
    def test_low_zoom_overview_does_not_draw_hidden_notes(self):
        self.b.tiers.set(1);self.b.overview.build();tiles,_=self.b.overview.paths
        self.assertEqual(sum(len(rects) for notes,pipes in tiles.values() for rects in notes.values()),2)
    def test_compact_buttons_have_icons_and_tooltips(self):
        for button in [self.w.find_board_button,self.w.view_only_button,self.w.regions_button,self.w.create_region_button,*self.w.board_edit_buttons]:
            self.assertFalse(button.icon().isNull());self.assertTrue(button.toolTip());self.assertEqual(button.text(),'');self.assertLessEqual(button.width(),32)
    def test_multiple_tiers_checkboxes_stay_open_and_persist(self):
        from PyQt6.QtCore import Qt
        from PyQt6.QtTest import QTest
        self.w.activateWindow();self.app.processEvents()
        combo=self.w.tier_filter_combo;combo.showPopup();self.app.processEvents()
        def click(row):
            index=combo.model().index(row,0)
            QTest.mouseClick(combo.view().viewport(),Qt.MouseButton.LeftButton,pos=combo.view().visualRect(index).center())
            self.app.processEvents()
        click(0);self.assertEqual(self.b.tiers.levels(),[])
        click(1);click(7)
        self.assertTrue(combo.view().isVisible());self.assertEqual(combo.selection(),[1,7])
        self.assertTrue(all(c.isVisible() for c in self.b.cards.values()))
        click(1);self.assertEqual(self.b.tiers.levels(),[7]);self.assertFalse(self.b.cards[self.a].isVisible())
        click(3);self.assertEqual(self.b.tiers.levels(),[3,7]);combo.hidePopup()
        self.w.reload();self.assertEqual(self.b.tiers.levels(),[3,7]);self.assertEqual(combo.selection(),[3,7])
        self.b.cards[self.c].setPos(400,400);self.b.history.commit();self.b.history.step(-1)
        self.assertEqual(self.b.tiers.levels(),[3,7])
