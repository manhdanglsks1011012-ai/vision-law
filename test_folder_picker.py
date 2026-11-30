import unittest
from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QApplication, QDialog, QTreeWidget
from folder_picker import FolderCombo


class FolderPickerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_nested_folder_selection_uses_full_path(self):
        combo = FolderCombo()
        combo.addItem('Toàn bộ vault', None)
        combo.addItem('Gốc vault', '')
        combo.addItem('Luật', 'Luật')
        combo.addItem('Mục 2', 'Luật/Chương I/Mục 2')
        combo.addItem('Mục 10', 'Luật/Chương I/Mục 10')
        observed = []

        def select():
            dialog = combo.findChild(QDialog)
            tree = dialog.findChild(QTreeWidget)
            law = tree.topLevelItem(2)
            chapter = law.child(0)
            observed.extend([law.text(0), chapter.text(0), chapter.child(0).text(0)])
            tree.setCurrentItem(chapter.child(1))
            tree.itemDoubleClicked.emit(chapter.child(1), 0)

        QTimer.singleShot(0, select)
        combo.showPopup()
        self.assertEqual(observed, ['Luật', 'Chương I', 'Mục 2'])
        self.assertEqual(combo.currentData(), 'Luật/Chương I/Mục 10')
        combo.close()
