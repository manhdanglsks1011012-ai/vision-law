import unittest
from PyQt6.QtWidgets import QApplication,QTableWidget
from PyQt6.QtCore import QEvent
from PyQt6.QtTest import QTest
from live_editor import LiveEditor

class TablePickerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def test_hover_selection_clears_when_mouse_leaves_and_grid_fits_exactly(self):
        e=LiveEditor();self.addCleanup(e.close);menu=e.table_menu();self.addCleanup(menu.close);menu.show();self.app.processEvents();grid=menu.findChild(QTableWidget)
        grid.cellEntered.emit(2,3);self.assertEqual(len(grid.selectedIndexes()),12)
        QApplication.sendEvent(grid.viewport(),QEvent(QEvent.Type.Leave));self.assertFalse(grid.selectedIndexes())
        self.assertEqual(grid.width(),grid.horizontalHeader().length()+2*grid.frameWidth());self.assertEqual(grid.height(),grid.verticalHeader().length()+2*grid.frameWidth())
        margins=grid.parentWidget().layout().contentsMargins();self.assertEqual(margins.left(),margins.right())
