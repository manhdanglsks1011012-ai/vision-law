import tempfile,unittest
from PyQt6.QtCore import Qt,QPointF
from PyQt6.QtGui import QTextCursor
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication
from app import Window
from storage import Vault

class BoardShortcutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def test_board_undo_redo_after_returning_from_open_note(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a=v.create('A');w=Window(root);w.prefs.set('autosave',True);w.show();w.activateWindow();self.app.processEvents()
            try:
                board=w.board;before=QPointF(board.cards[a].pos());board.history.commit();board.cards[a].setPos(before+QPointF(100,80));w.save_layout();board.history.commit()
                w.edit(a);w.show_board_page();self.app.processEvents()
                QTest.keyClick(board,Qt.Key.Key_Z,Qt.KeyboardModifier.ControlModifier);self.app.processEvents()
                self.assertEqual(board.cards[a].pos(),before)
                QTest.keyClick(board,Qt.Key.Key_Y,Qt.KeyboardModifier.ControlModifier);self.app.processEvents()
                self.assertEqual(board.cards[a].pos(),before+QPointF(100,80))
            finally:w.close()
    def test_toolbar_and_zoom_focus(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a=v.create('A');w=Window(root);w.prefs.set('autosave',True);w.show();w.activateWindow();self.app.processEvents()
            try:
                board=w.board;before=QPointF(board.cards[a].pos());board.history.commit();board.cards[a].setPos(before+QPointF(100,80));w.save_layout();board.history.commit()
                w.zoom_display.setFocus();QTest.keyClick(w.zoom_display,Qt.Key.Key_Z,Qt.KeyboardModifier.ControlModifier);self.app.processEvents();self.assertEqual(board.cards[a].pos(),before)
                QTest.keyClick(w.zoom_display,Qt.Key.Key_Y,Qt.KeyboardModifier.ControlModifier);self.app.processEvents();self.assertEqual(board.cards[a].pos(),before+QPointF(100,80))
            finally:w.close()

    def test_note_and_search_undo_stay_local(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a=v.create('A');w=Window(root);w.prefs.set('autosave',True);w.show();w.activateWindow();self.app.processEvents()
            try:
                w.board.history.commit();w.board.cards[a].setPos(200,100);w.board.history.commit()
                w.edit(a);doc=w.documents[a];before=doc.input.toPlainText();doc.input.moveCursor(QTextCursor.MoveOperation.End)
                QTest.keyClicks(doc.input,'newtext');QTest.keyClick(doc.input,Qt.Key.Key_Z,Qt.KeyboardModifier.ControlModifier);self.assertEqual(doc.input.toPlainText(),before)
                QTest.keyClick(doc.input,Qt.Key.Key_Y,Qt.KeyboardModifier.ControlModifier);self.assertIn('newtext',doc.input.toPlainText())
                w.show_board_page();w.search.setFocus();QTest.keyClicks(w.search,'abc');QTest.keyClick(w.search,Qt.Key.Key_Z,Qt.KeyboardModifier.ControlModifier);self.assertEqual(w.search.text(),'')
                self.assertEqual(w.board.cards[a].pos(),QPointF(200,100))
            finally:w.close()

    def test_camera_keyboard_undo_redo_and_view_lock(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);v.create('A');w=Window(root);w.prefs.set('autosave',True);w.show();w.activateWindow();self.app.processEvents()
            try:
                b=w.board;b.history.commit();before=b.transform().m11();b.set_zoom(before/2);b.history.commit()
                w.regions_button.setFocus();QTest.keyClick(w.regions_button,Qt.Key.Key_Z,Qt.KeyboardModifier.ControlModifier);self.assertAlmostEqual(b.transform().m11(),before,6)
                QTest.keyClick(w.regions_button,Qt.Key.Key_Y,Qt.KeyboardModifier.ControlModifier);self.assertAlmostEqual(b.transform().m11(),before/2,6)
                w.set_board_view_only(True);QTest.keyClick(w.zoom_display,Qt.Key.Key_Z,Qt.KeyboardModifier.ControlModifier);self.assertAlmostEqual(b.transform().m11(),before/2,6);self.assertIn('Tắt Chế độ xem',w.statusBar().currentMessage())
            finally:w.close()

    def test_region_visibility_and_level_filter_do_not_consume_undo(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a=v.create('A');w=Window(root);w.show();w.activateWindow();self.app.processEvents()
            try:
                b=w.board;h=b.history;h.commit();before=QPointF(b.cards[a].pos())
                b.cards[a].setPos(before+QPointF(200,100));w.save_layout();h.commit();count=len(h.entries[h.key][0])
                for enabled,level in ((False,2),(True,3),(False,4)):
                    b.regions.toggle(enabled);b.regions.set_level_filter(level);h.commit()
                self.assertEqual(len(h.entries[h.key][0]),count)
                QTest.qWait(1100)
                QTest.keyClick(w.regions_button,Qt.Key.Key_Z,Qt.KeyboardModifier.ControlModifier);self.assertEqual(b.cards[a].pos(),before)
                self.assertFalse(b.regions.data()['show_regions']);self.assertEqual(b.regions.data()['region_level_filter'],4)
                QTest.qWait(1100)
                QTest.keyClick(w.regions_button,Qt.Key.Key_Y,Qt.KeyboardModifier.ControlModifier);self.assertEqual(b.cards[a].pos(),before+QPointF(200,100))
            finally:w.close()

    def test_board_menu_does_not_swallow_undo_or_redo(self):
        from PyQt6.QtWidgets import QMenu
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a=v.create('A');w=Window(root);w.show();w.activateWindow();self.app.processEvents()
            try:
                b=w.board;b.history.commit();before=QPointF(b.cards[a].pos());b.cards[a].setPos(before+QPointF(100,80));w.save_layout();b.history.commit()
                for key,expected in ((Qt.Key.Key_Z,before),(Qt.Key.Key_Y,before+QPointF(100,80))):
                    menu=QMenu(b);menu.addAction('Hiện khu vực');menu.popup(b.mapToGlobal(b.rect().center()));self.app.processEvents()
                    QTest.keyClick(menu,key,Qt.KeyboardModifier.ControlModifier);self.assertEqual(b.cards[a].pos(),expected);self.assertFalse(menu.isVisible());menu.deleteLater()
            finally:w.close()

    def test_repeated_edits_region_toggles_and_cancelled_draft_keep_history_working(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a=v.create('A');w=Window(root);w.show();w.activateWindow();self.app.processEvents()
            try:
                b=w.board;h=b.history;h.commit()
                for i in range(1,17):
                    b.cards[a].setPos(i*100,80);w.save_layout();h.commit()
                    b.regions.toggle(i%2==0);b.regions.set_level_filter(i%5+1)
                    w.layout_timer.timeout.emit();h.tim.timeout.emit()
                b.regions.start_create();self.assertIsNotNone(b.regions.frame_editor);b.regions.end_frame_edit();self.app.processEvents()
                for i in range(15,11,-1):
                    QTest.keyClick(w.regions_button,Qt.Key.Key_Z,Qt.KeyboardModifier.ControlModifier)
                    self.assertEqual(b.cards[a].pos(),QPointF(i*100,80))
                    w.layout_timer.timeout.emit();h.tim.timeout.emit()
                for i in range(13,17):
                    QTest.keyClick(w.regions_button,Qt.Key.Key_Y,Qt.KeyboardModifier.ControlModifier);self.assertEqual(b.cards[a].pos(),QPointF(i*100,80))
            finally:w.close()

    def test_ctrl_e_toggles_board_and_keeps_note_read_shortcut_local(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a=v.create('A');w=Window(root);w.show();w.activateWindow();self.app.processEvents()
            try:
                b=w.board;self.assertFalse(b.view_only)
                QTest.keyClick(b,Qt.Key.Key_E,Qt.KeyboardModifier.ControlModifier)
                self.assertTrue(b.view_only);self.assertTrue(w.view_only_button.isChecked())
                w.zoom_display.setFocus();QTest.keyClick(w.zoom_display,Qt.Key.Key_E,Qt.KeyboardModifier.ControlModifier)
                self.assertFalse(b.view_only);self.assertFalse(w.view_only_button.isChecked())
                w.edit(a);doc=w.documents[a];doc.input.setFocus();reading=doc.source_toggle.isChecked()
                from unittest.mock import patch
                with patch.object(w,'set_board_view_only') as toggle:
                    QTest.keyClick(doc.input,Qt.Key.Key_E,Qt.KeyboardModifier.ControlModifier)
                    toggle.assert_not_called()
                self.assertNotEqual(doc.source_toggle.isChecked(),reading)
                self.assertFalse(b.view_only)
            finally:w.close()
