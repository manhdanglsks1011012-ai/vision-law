import tempfile
import unittest
from unittest.mock import patch

from PyQt6.QtCore import Qt, QPoint, QSettings
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

from app import Window
from storage import Vault


class PreviewDragTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.config = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.config.cleanup)
        QSettings.setDefaultFormat(QSettings.Format.IniFormat)
        QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, cls.config.name)

    def test_preview_opens_on_click_release_but_not_drag(self):
        with tempfile.TemporaryDirectory() as directory:
            vault = Vault(directory)
            name = vault.create('Ghi chú')
            window = Window(directory)
            window.show()
            window.fit()
            self.app.processEvents()
            try:
                board = window.board
                card = board.cards[name]
                point = board.mapFromScene(card.sceneBoundingRect().center())
                with patch.object(board.quick_preview, 'show_note') as show:
                    QTest.mousePress(board.viewport(), Qt.MouseButton.LeftButton, pos=point)
                    show.assert_not_called()
                    QTest.mouseRelease(board.viewport(), Qt.MouseButton.LeftButton, pos=point)
                    show.assert_called_once_with(name)
                    show.reset_mock()
                    QTest.mousePress(board.viewport(), Qt.MouseButton.LeftButton, pos=point)
                    QTest.mouseMove(board.viewport(), point + QPoint(60, 35), 20)
                    QTest.mouseRelease(board.viewport(), Qt.MouseButton.LeftButton, pos=point + QPoint(60, 35))
                    show.assert_not_called()
                    point = board.mapFromScene(card.sceneBoundingRect().center())
                    QTest.mousePress(board.viewport(), Qt.MouseButton.LeftButton, pos=point)
                    QTest.qWait(380)
                    QTest.mouseRelease(board.viewport(), Qt.MouseButton.LeftButton, pos=point)
                    show.assert_not_called()
                    QTest.mousePress(board.viewport(), Qt.MouseButton.LeftButton, pos=point)
                    QTest.mouseMove(board.viewport(), point + QPoint(5, 0), 10)
                    QTest.mouseRelease(board.viewport(), Qt.MouseButton.LeftButton, pos=point + QPoint(5, 0))
                    show.assert_not_called()
            finally:
                window.close()
