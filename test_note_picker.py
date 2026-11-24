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
