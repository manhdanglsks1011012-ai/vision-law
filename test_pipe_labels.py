import unittest
from types import SimpleNamespace
from PyQt6.QtCore import QPointF
from PyQt6.QtGui import QPainterPath
from PyQt6.QtWidgets import QApplication
from card_visuals import Pipe

class PipeLabelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def test_vertical_labels_stay_near_target_on_opposite_sides(self):
        path=QPainterPath(QPointF(100,0));path.lineTo(100,400)
        pipe=Pipe(path,'#ff6666',SimpleNamespace(),'Giải thích','Ghi chú')
        label,note=pipe.label_rect(),pipe.note_rect()
        self.assertGreater(label.left(),100);self.assertLess(note.right(),100)
        self.assertGreater(label.top(),330);self.assertLess(label.bottom(),400)
        self.assertFalse(label.intersects(note));self.assertTrue(pipe.boundingRect().contains(label));self.assertTrue(pipe.shape().contains(label.center()))
    def test_horizontal_label_is_near_target_above_pipe(self):
        path=QPainterPath(QPointF(0,100));path.lineTo(400,100)
        pipe=Pipe(path,'#ff6666',SimpleNamespace(),'Tên liên kết')
        self.assertAlmostEqual(pipe.label_rect().right(),382);self.assertLess(pipe.label_rect().bottom(),100)
    def test_shared_trunk_labels_follow_different_targets_not_longest_segment(self):
        rectangles=[]
        for target in (QPointF(100,200),QPointF(160,400)):
            path=QPainterPath(QPointF(300,0));path.lineTo(300,target.y());path.lineTo(target)
            pipe=Pipe(path,'#66aaff',SimpleNamespace(),'Giải thích',target_side='right')
            rect=pipe.label_rect();rectangles.append(rect)
            self.assertAlmostEqual(rect.left(),target.x()+18);self.assertAlmostEqual(rect.bottom(),target.y()-12)
        self.assertFalse(rectangles[0].intersects(rectangles[1]))
    def test_same_target_port_slots_do_not_overlap(self):
        path=QPainterPath(QPointF(0,100));path.lineTo(400,100)
        first=Pipe(path,'#66aaff',SimpleNamespace(),'Một');second=Pipe(path,'#66aaff',SimpleNamespace(),'Hai');second.label_slot=1
        self.assertFalse(first.label_rect().intersects(second.label_rect()))
