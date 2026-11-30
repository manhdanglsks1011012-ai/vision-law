import unittest,tempfile
from PyQt6.QtCore import QRect,QPointF
from PyQt6.QtWidgets import QApplication
from app import Window
from storage import Vault
from preview_placement import placement

class PreviewPlacementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def test_prefers_right_when_space_is_available(self):
        area=QRect(0,0,1400,900);card=QRect(100,100,260,104);palette=QRect(70,230,400,100);r=placement(area,card,palette)
        self.assertGreater(r.left(),palette.right());self.assertFalse(r.intersects(palette));self.assertEqual(r.width(),560)
    def test_right_edge_chooses_free_left_instead_of_covering_palette(self):
        area=QRect(0,0,1100,750);card=QRect(820,170,260,104);palette=QRect(780,300,300,90);r=placement(area,card,palette)
        self.assertTrue(area.contains(r));self.assertFalse(r.intersects(palette));self.assertFalse(r.intersects(card));self.assertLess(r.right(),palette.left())
    def test_tight_view_uses_smaller_free_region(self):
        area=QRect(0,0,700,600);card=QRect(220,180,260,104);palette=QRect(170,300,400,80);r=placement(area,card,palette)
        self.assertTrue(area.contains(r));self.assertFalse(r.intersects(palette));self.assertLess(r.height(),390)
    def test_real_palette_remains_accessible(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a=v.create('A');w=Window(root);w.show()
            try:
                board=w.board;card=board.cards[a];board.centerOn(card.sceneBoundingRect().center()-QPointF(320,0));board.show_palette(a);preview=board.quick_preview;preview.show_note(a);self.app.processEvents()
                palette=board.mapFromScene(board.palette.sceneBoundingRect()).boundingRect()
                self.assertFalse(preview.geometry().intersects(palette));self.assertTrue(board.viewport().rect().contains(preview.geometry()))
            finally:w.close()
