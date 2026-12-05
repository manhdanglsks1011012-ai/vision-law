import unittest
from PyQt6.QtGui import QPainterPath
from PyQt6.QtCore import QPointF,QRectF
from types import SimpleNamespace
from flow_geometry import arrow_lines

class FlowGeometryTests(unittest.TestCase):
    def item(self,points):
        p=QPainterPath(QPointF(*points[0]))
        for xy in points[1:]:p.lineTo(*xy)
        return SimpleNamespace(path=lambda:p)
    def test_long_offscreen_pipe_only_generates_visible_arrows(self):
        item=self.item([(0,0),(1000000,0)]);lines=arrow_lines(item,65,12,QRectF(500, -10,1000,20))
        self.assertLess(len(lines),36);self.assertGreater(len(lines),20)
        self.assertTrue(all(500<=line.p1().x()<=1500 for line in lines))
        self.assertEqual(arrow_lines(item,65,12,QRectF(500,50,1000,20)),[])
    def test_arrows_follow_all_orthogonal_directions_and_geometry_is_cached(self):
        item=self.item([(0,0),(400,0),(400,400),(0,400),(0,0)])
        lines=arrow_lines(item,65,4,None);cached=item._arrow_segments
        self.assertTrue(any(line.dx()<0 for line in lines));self.assertTrue(any(line.dx()>0 for line in lines))
        self.assertTrue(any(line.dy()<0 for line in lines));self.assertTrue(any(line.dy()>0 for line in lines))
        self.assertNotEqual(lines,arrow_lines(item,65,20,None));self.assertIs(cached,item._arrow_segments)
