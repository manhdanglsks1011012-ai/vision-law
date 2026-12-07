import copy,tempfile,time,unittest
from PyQt6.QtCore import Qt,QPointF
from PyQt6.QtWidgets import QApplication,QGraphicsView
from PyQt6.QtTest import QTest
from app import Window
from storage import Vault

class LowZoomPanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();v=Vault(self.temp.name);self.a=v.create('A');self.c=v.create('B')
        self.w=Window(self.temp.name);self.w.show();self.w.activateWindow();self.app.processEvents();self.b=self.w.board
        self.b.cards[self.a].setPos(0,0);self.b.cards[self.c].setPos(800,0);self.w.add_connection(self.a,self.c);self.b.flow_timer.stop();self.w.fit()
    def tearDown(self):self.w.close();self.temp.cleanup()
    def pan(self):self.b.horizontalScrollBar().setValue(self.b.horizontalScrollBar().value()+16)
    def test_low_zoom_scroll_reuses_pixels_then_restores_full_redraw(self):
        self.b.set_zoom(.4);before={n:QPointF(c.pos()) for n,c in self.b.cards.items()};edges=copy.deepcopy(self.w.connections)
        self.pan();self.app.processEvents()
        self.assertEqual(self.b.viewportUpdateMode(),QGraphicsView.ViewportUpdateMode.MinimalViewportUpdate)
        self.assertTrue(self.b._pan_restore_timer.isActive())
        self.b._pan_restore_timer.stop();self.b.finish_camera_pan();self.app.processEvents()
        self.assertEqual(self.b.viewportUpdateMode(),QGraphicsView.ViewportUpdateMode.FullViewportUpdate)
        self.assertEqual(before,{n:c.pos() for n,c in self.b.cards.items()});self.assertEqual(self.w.connections,edges)
        self.assertTrue(all(c.isVisible() for c in self.b.cards.values()))
    def test_zoom_input_combines_steps_and_explicit_zoom_wins(self):
        from unittest.mock import patch

        board = self.b
        board.set_zoom(.8)
        anchor = board.viewport().rect().center()
        with patch.object(board, 'set_zoom', wraps=board.set_zoom) as apply:
            board.queue_zoom(1.1, anchor)
            board.queue_zoom(1.1, anchor)
            board.queue_zoom(1.1, anchor)
            self.assertAlmostEqual(board.transform().m11(), .8)
            board.apply_pending_zoom()
            apply.assert_called_once()
        self.assertAlmostEqual(board.transform().m11(), .8 * 1.1 ** 3)
        board.queue_zoom(1.2, anchor)
        board.set_zoom(.8)
        board.apply_pending_zoom()
        self.assertAlmostEqual(board.transform().m11(), .8)

    def test_flow_animates_visible_board_and_pauses_during_pan(self):
        self.b.set_zoom(.4);self.b.set_hover_connection((self.a,self.c));self.pan()
        phase=self.b.flow_phase;self.b.animate_pipes();self.assertEqual(self.b.flow_phase,phase)
        self.b.set_hover_connection((self.a,self.c));self.b._camera_busy_until=time.monotonic()-1;self.b.animate_pipes();self.assertNotEqual(self.b.flow_phase,phase)
        self.b.set_hover_connection(None);phase=self.b.flow_phase;self.b.animate_pipes();self.assertNotEqual(self.b.flow_phase,phase);self.assertTrue(self.b.flow_timer.isActive())
    def test_object_drag_uses_full_redraw_and_does_not_lock_undo(self):
        self.b.set_zoom(.4);card=self.b.cards[self.a];start=self.b.mapFromScene(card.pos()+QPointF(100,60))
        QTest.mousePress(self.b.viewport(),Qt.MouseButton.LeftButton,pos=start);self.assertTrue(self.b.history.dragging())
        self.pan();self.assertEqual(self.b.viewportUpdateMode(),QGraphicsView.ViewportUpdateMode.FullViewportUpdate)
        QTest.mouseRelease(self.b.viewport(),Qt.MouseButton.LeftButton,pos=start)
        self.assertFalse(self.b.history.dragging())
