import tempfile,unittest
from unittest.mock import patch
from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication
from app import Window,Card
from storage import Vault

class LowZoomNoteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def test_low_zoom_plus_click_previews_double_click_opens_and_55_percent_connects(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a,b=v.create('A'),v.create('B');w=Window(root);w.show()
            try:
                board=w.board;board.cards[a].setPos(0,0);board.cards[b].setPos(700,0);w.add_connection(a,b,'right','left');board.centerOn(board.cards[a]);board.set_zoom(.50);self.app.processEvents()
                point=board.mapFromScene(board.cards[a].mapToScene(Card.PORTS['left']))
                self.assertIsNone(board.port_at(point));QTest.mouseClick(board.viewport(),Qt.MouseButton.LeftButton,pos=point)
                self.assertIsNone(board.connecting);self.assertIsNone(board.rewiring);self.assertTrue(board.quick_preview.isVisible());self.assertEqual(board.quick_preview.name,a)
                board.quick_preview.hide()
                with patch.object(w,'edit') as opening:QTest.mouseDClick(board.viewport(),Qt.MouseButton.LeftButton,pos=point);opening.assert_called_once_with(a)
                board.set_zoom(.55);self.app.processEvents();point=board.mapFromScene(board.cards[a].mapToScene(Card.PORTS['left']))
                self.assertEqual(board.port_at(point),(a,'left'));QTest.mouseClick(board.viewport(),Qt.MouseButton.LeftButton,pos=point);self.assertEqual(board.connecting,a)
                board.set_zoom(.549);self.assertIsNone(board.connecting);self.assertFalse(board.port_hold_timer.isActive());self.assertEqual(w.connections,[(a,b)])
            finally:w.close()
