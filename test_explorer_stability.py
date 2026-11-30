import tempfile,unittest
from pathlib import Path
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication,QAbstractItemView
from PyQt6.QtTest import QTest
from app import Window
from note_rename import relocate

class ExplorerStabilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();root=Path(self.temp.name)
        (root/'Law'/'Chapter').mkdir(parents=True);(root/'Other').mkdir()
        for i in range(100):(root/'Law'/f'Note {i:03}.md').write_text(f'# Note {i:03}\n\nContent',encoding='utf-8')
        (root/'Law'/'Chapter'/'Nested.md').write_text('# Nested',encoding='utf-8')
        self.w=Window(root);self.w.resize(900,600);self.w.show();self.w.activateWindow();self.app.processEvents()
        self.tree=self.w.list;self.tree.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.w.folder_items['Law'].setExpanded(True);self.w.folder_items['Law/Chapter'].setExpanded(False)
        self.tree.setCurrentItem(self.w.tree_items['Law/Note 060.md']);self.tree.verticalScrollBar().setValue(900);self.app.processEvents()
    def tearDown(self):self.w.close();self.temp.cleanup()
    def state(self):
        t=self.tree;anchor=t.itemAt(1,1)
        return (t.verticalScrollBar().value(),t.horizontalScrollBar().value(),t.currentItem().data(0,Qt.ItemDataRole.UserRole),tuple(p for p,i in self.w.folder_items.items() if i.isExpanded()),anchor.text(0) if anchor else None,t.visualItemRect(anchor).top() if anchor else None)
    def check_idle(self,before):
        self.app.processEvents();QTest.qWait(50);self.assertEqual(self.state(),before)
    def test_board_creation_and_opening_keep_tree_navigation(self):
        before=self.state();self.w.edit('Law/Note 099.md');self.w.show_board_page();self.check_idle(before)
        self.w.create_in_folder('Law/Chapter');self.check_idle(before)
        self.assertFalse(self.w.folder_items['Law/Chapter'].isExpanded())
    def test_incremental_title_rename_keeps_row_selection_and_scroll(self):
        before=self.state();row=self.w.tree_items['Law/Note 099.md'];index=row.parent().indexOfChild(row)
        self.assertTrue(relocate(self.w,'Law/Note 099.md','Law/AAAA renamed.md'))
        self.check_idle(before);self.assertIs(self.w.tree_items['Law/AAAA renamed.md'],row);self.assertEqual(row.parent().indexOfChild(row),index)
    def test_same_vault_reload_and_folder_move_keep_navigation(self):
        before=self.state();self.w.reload(preserve_documents=True);self.check_idle(before)
        self.assertTrue(relocate(self.w,'Law/Chapter','Other/Chapter'))
        after=self.state();self.assertEqual(after[1:],before[1:]);self.assertFalse(self.w.folder_items['Other/Chapter'].isExpanded())
