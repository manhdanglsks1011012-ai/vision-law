import tempfile,unittest
from unittest.mock import patch
from PyQt6.QtCore import Qt,QPoint,QPointF
from PyQt6.QtGui import QWheelEvent
from PyQt6.QtWidgets import QApplication
from app import Window
from storage import Vault

class PreviewScrollTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def test_preview_is_wider_responsive_and_contains_wheel_at_boundaries(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a=v.create('A');text,rev=v.read(a);v.save(a,'\n\n'.join('Nội dung '+str(i) for i in range(100)),rev)
            w=Window(root);w.show();w.prefs.set('autosave',True)
            try:
                w.add_to_board([a]);p=w.board.quick_preview;p.show_note(a);self.app.processEvents()
                self.assertGreater(p.width(),355);self.assertLessEqual(p.width(),w.board.viewport().width()-10)
                scroll=p.body.verticalScrollBar();self.assertGreater(scroll.maximum(),0)
                before=(w.board.horizontalScrollBar().value(),w.board.verticalScrollBar().value(),w.board.transform().m11())
                def wheel(widget,delta,pixel=False,ctrl=False):
                    point=QPointF(20,20);event=QWheelEvent(point,QPointF(widget.mapToGlobal(QPoint(20,20))),QPoint(0,delta) if pixel else QPoint(),QPoint() if pixel else QPoint(0,delta),Qt.MouseButton.NoButton,Qt.KeyboardModifier.ControlModifier if ctrl else Qt.KeyboardModifier.NoModifier,Qt.ScrollPhase.ScrollUpdate,False)
                    event.ignore();QApplication.sendEvent(widget,event);self.assertTrue(event.isAccepted())
                with patch.object(w.board,'wheelEvent',wraps=w.board.wheelEvent) as background:
                    scroll.setValue(0);wheel(p.body.viewport(),-120);self.assertGreater(scroll.value(),0)
                    scroll.setValue(0);wheel(p.body.viewport(),120);wheel(p.body.viewport(),40,True)
                    scroll.setValue(scroll.maximum());wheel(p.body.viewport(),-120);wheel(p.body.viewport(),-40,True);wheel(p.body.viewport(),120,ctrl=True)
                    wheel(p,-120);background.assert_not_called()
                self.assertEqual(before,(w.board.horizontalScrollBar().value(),w.board.verticalScrollBar().value(),w.board.transform().m11()))
                w.resize(760,500);self.app.processEvents();self.assertLessEqual(p.width(),w.board.viewport().width()-10)
            finally:w.close()
