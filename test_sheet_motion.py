import tempfile,unittest
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
from app import Window
from storage import Vault

class SheetMotionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def test_open_close_animation_finishes_without_delaying_save_or_focus(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a=v.create('A');w=Window(root);w.show();w.prefs.set('autosave',True)
            try:
                w.edit(a);motion=w.desk.motion;self.assertTrue(motion.isVisible());self.assertTrue(motion.testAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents));self.assertEqual(motion.animation.duration(),145)
                doc=w.documents[a];doc.input.insertPlainText('Draft saved');self.assertTrue(doc.close());self.assertNotIn(a,w.documents);self.assertIn('Draft saved',v.read(a)[0]);self.assertTrue(motion.isVisible())
                QTest.qWait(220);self.assertFalse(motion.isVisible());self.assertTrue(w.board.isVisible())
                for _ in range(3):w.edit(a);w.show_board_page()
                QTest.qWait(220);self.assertFalse(motion.isVisible());self.assertFalse(w.desk.area.isVisible());self.assertEqual(w.desk._motion_depth,0)
            finally:w.close()
