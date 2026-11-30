import unittest
from pathlib import Path
from types import SimpleNamespace

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication, QTreeWidget

from explorer import ExplorerItem, FOLDER
from note_picker import PickerItem


class NaturalSortTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_article_order_in_explorer_and_picker(self):
        titles = ['Điều 12. L', 'Điều 2. B', 'Điều 7b. C', 'Điều 10. J',
                  'Điều 7a. B', 'Điều 1. A', 'Điều 8. D', 'Điều 7. A']
        expected = ['Điều 1. A', 'Điều 2. B', 'Điều 7. A', 'Điều 7a. B',
                    'Điều 7b. C', 'Điều 8. D', 'Điều 10. J', 'Điều 12. L']
        for item_type in (ExplorerItem, PickerItem):
            tree = QTreeWidget()
            tree.window = SimpleNamespace(vault=None)
            for title in titles:
                tree.addTopLevelItem(item_type([title]))
            tree.sortItems(0, Qt.SortOrder.AscendingOrder)
            self.assertEqual([tree.topLevelItem(i).text(0) for i in range(8)], expected)
            tree.close()

    def test_descending_names_keep_folders_first(self):
        tree = QTreeWidget()
        tree.window = SimpleNamespace(
            vault=SimpleNamespace(root=Path("/tmp")),
            vault_pref=lambda *args: 'name-desc',
        )
        tree.relative = lambda item: ''
        for title in ('Phần 10', 'Phần 2', 'Phần 1'):
            item = ExplorerItem([title])
            item.setData(0, FOLDER, title)
            tree.addTopLevelItem(item)
        tree.addTopLevelItem(ExplorerItem(['Điều 99']))
        tree.sortItems(0, Qt.SortOrder.AscendingOrder)
        self.assertEqual([tree.topLevelItem(i).text(0) for i in range(4)],
                         ['Phần 10', 'Phần 2', 'Phần 1', 'Điều 99'])
        tree.close()
