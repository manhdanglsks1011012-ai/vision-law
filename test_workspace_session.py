import tempfile
import unittest

from PyQt6.QtCore import QSettings
from PyQt6.QtGui import QTextCursor
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

from app import Window
from storage import Vault


class WorkspaceSessionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        settings = tempfile.TemporaryDirectory()
        cls.addClassCleanup(settings.cleanup)
        QSettings.setDefaultFormat(QSettings.Format.IniFormat)
        QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, settings.name)
        cls.app = QApplication.instance() or QApplication([])

    def test_restart_restores_groups_split_active_note_and_board_page(self):
        with tempfile.TemporaryDirectory() as root:
            vault = Vault(root)
            first, second, third = [vault.create(title) for title in ('First', 'Second', 'Third')]
            window = Window(root)
            window.show()
            window.edit(first)
            window.edit(second)
            group = window.desk.current
            group.toggle_split()
            window.edit(third)
            doc = window.documents[third]
            window.desk.detach(doc)
            doc.input.setPlainText('Draft saved on close')
            cursor = doc.input.textCursor()
            cursor.setPosition(2)
            cursor.setPosition(7, QTextCursor.MoveMode.KeepAnchor)
            doc.input.setTextCursor(cursor)
            window.search.setText('Third')
            window.toggle_sidebar()
            self.assertTrue(window.close())

            reopened = Window(root)
            reopened.show()
            try:
                reopened.restore_workspace()
                QTest.qWait(100)
                self.assertEqual(set(reopened.documents), {first, second, third})
                left, floating = reopened.desk.groups
                self.assertTrue(left.split_mode)
                self.assertEqual(left.left.widget(0).name, first)
                self.assertEqual(left.right.widget(0).name, second)
                self.assertEqual(reopened.desk.current, floating)
                self.assertEqual(reopened.current_document, third)
                doc = reopened.documents[third]
                self.assertEqual(doc.input.textCursor().selectedText(), 'aft s')
                self.assertEqual(reopened.search.text(), 'Third')
                self.assertTrue(reopened.note_sidebar.isHidden())
                reopened.show_board_page()
            finally:
                reopened.close()

            reopened = Window(root)
            reopened.show()
            try:
                reopened.restore_workspace()
                self.assertEqual(set(reopened.documents), {first, second, third})
                self.assertFalse(reopened.desk.area.isVisible())
            finally:
                reopened.close()
