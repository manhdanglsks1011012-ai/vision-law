import tempfile,unittest,time
from unittest.mock import patch
from PyQt6.QtWidgets import QApplication,QMessageBox
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QTextCursor
from PyQt6.QtTest import QTest
from app import Window
from storage import Vault
from live_editor import LiveEditor

class EditorResponsivenessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def test_window_redo_zoom_hidden_preview_and_minimize(self):
        with tempfile.TemporaryDirectory() as root:
            vault=Vault(root);name=vault.create('A');w=Window(root);w.show();w.edit(name);doc=w.documents[name];doc.input.setFocus();self.app.processEvents()
            try:
                doc.input.setPlainText('Hello');doc.input.moveCursor(QTextCursor.MoveOperation.End)
                with patch.object(doc,'render',wraps=doc.render) as rendering:
                    QTest.keyClicks(doc.input,' world');self.assertEqual(rendering.call_count,0)
                typed=doc.input.toPlainText()
                QTest.keyClick(doc.input,Qt.Key.Key_Z,Qt.KeyboardModifier.ControlModifier)
                self.assertNotEqual(doc.input.toPlainText(),typed)
                QTest.keyClick(doc.input,Qt.Key.Key_Y,Qt.KeyboardModifier.ControlModifier)
                self.assertEqual(doc.input.toPlainText(),typed)
                modified=doc.input.document().isModified();size=doc.input.document().defaultFont().pixelSize()
                QTest.keyClick(doc.input,Qt.Key.Key_Equal,Qt.KeyboardModifier.ControlModifier)
                self.assertGreater(doc.input.document().defaultFont().pixelSize(),size)
                QTest.keyClick(doc.input,Qt.Key.Key_Minus,Qt.KeyboardModifier.ControlModifier)
                self.assertAlmostEqual(doc.input.document().defaultFont().pixelSize(),size)
                self.assertEqual(doc.input.toPlainText(),typed);self.assertEqual(doc.input.document().isModified(),modified)
                QTest.keyClick(doc.input,Qt.Key.Key_E,Qt.KeyboardModifier.ControlModifier)
                self.assertEqual(doc.preview.toPlainText(),typed)
                group=w.desk.current;w.desk.minimize(group);self.app.processEvents()
                self.assertFalse(w.desk.area.isVisible());self.assertTrue(w.board.isVisible());self.assertIn(name,w.documents)
                w.desk.open(doc);self.assertFalse(group.sub.isMinimized());self.assertTrue(w.desk.area.isVisible())
            finally:
                doc.autosave_timer.stop();w.prefs.set('autosave',False)
                with patch('app.QMessageBox.question',return_value=QMessageBox.StandardButton.Discard):w.close()
    def test_spacing_and_serialization_cache(self):
        e=LiveEditor('One\n\nTwo');self.addCleanup(e.close)
        fmt=e.document().firstBlock().blockFormat();self.assertEqual(fmt.lineHeight(),115);self.assertAlmostEqual(fmt.bottomMargin(),10.4)
        e.moveCursor(QTextCursor.MoveOperation.End);e.insertPlainText('!')
        with patch.object(e,'_serialize',wraps=e._serialize) as serialize:
            for _ in range(10):self.assertIn('Two!',e.toPlainText())
            self.assertEqual(serialize.call_count,0)
        self.assertEqual(e.toPlainText(),'One\n\nTwo!')
