import tempfile,unittest
from unittest.mock import patch
from PyQt6.QtWidgets import QApplication,QMessageBox
from app import Window
from storage import Vault

class OpenNotesButtonTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def test_button_stays_in_viewport_corner_after_pan_zoom_and_resize(self):
        with tempfile.TemporaryDirectory() as root:
            Vault(root).create('A');w=Window(root);w.show();self.app.processEvents()
            try:
                board=w.board;button=board.open_notes_button
                def anchored():
                    self.assertEqual(button.x(),max(0,board.viewport().width()-button.width()-16))
                    self.assertEqual(button.y(),max(0,board.viewport().height()-button.height()-16))
                for zoom in (.24,.49,.8):
                    board.set_zoom(zoom);self.app.processEvents();anchored()
                    for x,y in ((1700,900),(-2200,-1400),(300,400)):
                        board.centerOn(x,y);self.app.processEvents();anchored()
                    board.horizontalScrollBar().setValue(board.horizontalScrollBar().value()+120)
                    board.verticalScrollBar().setValue(board.verticalScrollBar().value()-80)
                    self.app.processEvents();anchored()
                w.resize(1000,700);self.app.processEvents();anchored()
            finally:w.close()
    def test_menu_restores_existing_tabs_and_minimized_windows(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a,b=[v.create(n) for n in ('A','B')];w=Window(root);w.show()
            try:
                button=w.board.open_notes_button;self.assertFalse(button.isEnabled())
                w.edit(a);w.edit(b);self.app.processEvents();second=w.documents[b];second.input.setPlainText('Unfinished draft')
                w.desk.detach(second);group=w.desk.locate(second)[0];w.desk.minimize(group);self.app.processEvents()
                self.assertTrue(button.isEnabled());self.assertIn('2',button.text())
                before=list(w.connections);positions=set(w.board.cards)
                menu=button.build_menu();action=next(action for action in menu.actions() if action.text()=='B');action.trigger();self.app.processEvents()
                self.assertTrue(w.desk.area.isVisible());self.assertFalse(group.sub.isMinimized());self.assertEqual(w.current_document,b)
                self.assertIs(w.documents[b],second);self.assertEqual(second.input.toPlainText(),'Unfinished draft')
                self.assertEqual(w.connections,before);self.assertEqual(set(w.board.cards),positions)
                w.desk.board();w.resize(1000,700);self.app.processEvents()
                self.assertGreaterEqual(button.x(),0);self.assertLessEqual(button.geometry().right(),w.board.viewport().width())
                with patch('app.QMessageBox.question',return_value=QMessageBox.StandardButton.Discard):
                    for doc in list(w.documents.values()):doc.close()
                self.app.processEvents();self.assertFalse(button.isEnabled());self.assertIn('0',button.text())
            finally:
                with patch('app.QMessageBox.question',return_value=QMessageBox.StandardButton.Discard):w.close()
