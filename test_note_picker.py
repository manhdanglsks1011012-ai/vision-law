import tempfile,unittest
from types import SimpleNamespace
from PyQt6.QtWidgets import QApplication,QWidget
from storage import Vault
from card_visuals import with_details
from note_picker import NotePicker
class NotePickerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def test_folder_scope_search_and_hidden_selection_never_imports_extra_notes(self):
        with tempfile.TemporaryDirectory() as d:
            v=Vault(d);v.create_folder('Luật');v.create_folder('Con','Luật');v.create_folder('Khác')
            root=v.create('Gốc');a=v.create('A','Luật');b=v.create('B','Luật/Con');other=v.create('X','Khác')
            text,rev=v.read(a);v.save(a,with_details(text,'Tiêu đề đặc biệt',''),rev)
            w=QWidget();w.vault=v;w.names=v.notes();w.documents={};w.board=SimpleNamespace(cards={a:object()})
            picker=NotePicker(w)
            try:
                self.assertFalse(picker.add_button.isEnabled());picker.folder.setCurrentIndex(picker.folder.findData('Luật'))
                picker.select_visible();self.assertEqual(set(picker.selected_names()),{a,b})
                picker.recursive.setChecked(False);self.assertEqual(picker.selected_names(),[a]);self.assertTrue(picker.rows[b].isHidden())
                picker.exclude_existing.setChecked(True);self.assertEqual(picker.selected_names(),[]);self.assertFalse(picker.add_button.isEnabled())
                picker.exclude_existing.setChecked(False);picker.search.setText('đặc biệt');self.assertFalse(picker.rows[a].isHidden())
                picker.search.setText('X');self.assertTrue(picker.rows[other].isHidden());self.assertTrue(picker.empty.isHidden()==False)
                picker.folder.setCurrentIndex(0);self.assertFalse(picker.rows[other].isHidden());picker.select_visible();self.assertEqual(picker.selected_names(),[other])
                picker.search.clear();picker.recursive.setChecked(False);picker.folder.setCurrentIndex(picker.folder.findData(''));picker.select_visible();self.assertEqual(picker.selected_names(),[root])
            finally:picker.close();w.close()

    def test_long_paths_fit_and_bulk_checks_allow_exclusions(self):
        from PyQt6.QtCore import Qt
        with tempfile.TemporaryDirectory() as directory:
            vault = Vault(directory)
            folder = ('Chương I. ' + 'THI HÀNH ÁN DÂN SỰ ' * 6).strip()
            vault.create_folder(folder)
            names = [vault.create(f'Điều {number}', folder) for number in range(1, 5)]
            window = QWidget()
            window.vault = vault
            window.names = vault.notes()
            window.documents = {}
            window.board = SimpleNamespace(cards={})
            picker = NotePicker(window)
            try:
                picker.show()
                self.app.processEvents()
                self.assertLessEqual(picker.minimumSizeHint().width(), 900)
                self.assertLessEqual(picker.width(), picker.screen().availableGeometry().width())
                picker.folder.setCurrentIndex(picker.folder.findData(folder))
                picker.select_visible()
                picker.rows[names[1]].setCheckState(0, Qt.CheckState.Unchecked)
                self.assertEqual(set(picker.selected_names()), set(names) - {names[1]})
                picker.clear_checks()
                picker.rows[names[0]].setSelected(True)
                picker.rows[names[2]].setSelected(True)
                picker.check_highlighted()
                self.assertEqual(set(picker.selected_names()), {names[0], names[2]})
                picker.search.setText('Điều 4')
                self.assertEqual(picker.selected_names(), [])
            finally:
                picker.close()
                window.close()
