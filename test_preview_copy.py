import tempfile,unittest
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QTextCursor
from PyQt6.QtWidgets import QApplication
from PyQt6.QtTest import QTest
from app import Window
from storage import Vault

class PreviewCopyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def test_mouse_selection_focus_real_keyboard_copy_and_copy_button_stay_open(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a=v.create('A');s,r=v.read(a);v.save(a,'Nội dung để bôi đen và sao chép.\n\nDòng tiếp theo.',r);w=Window(root);w.show()
            try:
                board=w.board;board.centerOn(board.cards[a]);self.app.processEvents();point=board.mapFromScene(board.cards[a].mapToScene(board.cards[a].rect().center()))
                QTest.mouseClick(board.viewport(),Qt.MouseButton.LeftButton,pos=point);preview=board.quick_preview;self.assertTrue(preview.isVisible());self.app.processEvents()
                cursor=QTextCursor(preview.body.document());cursor.setPosition(0);start=preview.body.cursorRect(cursor).center();cursor.setPosition(14);end=preview.body.cursorRect(cursor).center()
                QTest.mousePress(preview.body.viewport(),Qt.MouseButton.LeftButton,pos=start);QTest.mouseMove(preview.body.viewport(),end,40);QTest.mouseRelease(preview.body.viewport(),Qt.MouseButton.LeftButton,pos=end)
                selected=preview.body.textCursor().selectedText();self.assertTrue(selected);self.assertTrue(preview.isVisible());self.assertTrue(preview.body.hasFocus())
                QTest.keyClick(QApplication.focusWidget(),Qt.Key.Key_C,Qt.KeyboardModifier.ControlModifier);self.assertEqual(QApplication.clipboard().text(),selected);self.assertTrue(preview.isVisible())
                QTest.mouseClick(preview.copy_button,Qt.MouseButton.LeftButton);self.assertEqual(QApplication.clipboard().text(),selected);self.assertTrue(preview.isVisible())
                cursor=preview.body.textCursor();cursor.clearSelection();preview.body.setTextCursor(cursor);preview.copy_button.click();self.assertEqual(QApplication.clipboard().text(),preview.body.toPlainText());self.assertTrue(preview.isVisible())
                board.selection_changed();self.assertTrue(preview.isVisible())
            finally:w.close()
