import unittest
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QImage,QPainter
from card_text import draw_compact_text,text_mode

class CardTextTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def render(self,zoom,summary):
        image=QImage(300,150,QImage.Format.Format_ARGB32);image.fill(0xff292832)
        p=QPainter(image);p.scale(zoom,zoom);draw_compact_text(p,'Điều 292. Biện pháp bảo đảm thực hiện nghĩa vụ',summary,zoom);p.end();return image
    def test_compact_title_ignores_summary_and_overview_is_clean(self):
        self.assertEqual(self.render(.4,'First'),self.render(.4,'Second'))
        self.assertNotEqual(self.render(.65,'First'),self.render(.65,'Second'))
        blank=QImage(300,150,QImage.Format.Format_ARGB32);blank.fill(0xff292832)
        self.assertEqual(self.render(.1,'Invisible'),blank);self.assertNotEqual(self.render(.4,''),blank)
    def test_compact_text_stays_inside_card(self):
        for zoom in (.2,.3,.4,.7):
            image=self.render(zoom,'Long description '*100)
            for y in range(image.height()):
                for x in range(image.width()):
                    if image.pixel(x,y)!=0xff292832:self.assertTrue(0<=x<260*zoom and 0<=y<104*zoom)
    def test_boundaries_preserve_original_layout_at_full_scale(self):
        self.assertEqual(text_mode(1),'full');self.assertEqual(text_mode(.8),'full')
        self.assertEqual(text_mode(.7),'full');self.assertEqual(text_mode(.699),'summary');self.assertEqual(text_mode(.4),'title');self.assertEqual(text_mode(.1),'overview')
