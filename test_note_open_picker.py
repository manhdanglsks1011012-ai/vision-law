import tempfile,unittest
from unittest.mock import patch
from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication,QDialog,QMessageBox
from app import Window
from storage import Vault
from note_open_picker import NoteOpenPicker
from card_visuals import with_details
from theme import STYLE

class NoteOpenPickerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])

    def test_folder_filters_survive_reopening_and_are_independent_of_board_search(self):
        with tempfile.TemporaryDirectory() as root:
            vault = Vault(root)
            folder = vault.create_folder('Project')
            name = vault.create('A',folder)
            window = Window(root)
            picker = NoteOpenPicker(window)
            picker.folder.setCurrentIndex(picker.folder.findData(folder))
            picker.recursive.setChecked(False)
            picker.only_open.setChecked(True)
            picker.reject()
            window.close()

            reopened = Window(root)
            try:
                board = NoteOpenPicker(reopened,[name],board_search=True)
                self.assertIsNone(board.folder.currentData())
                self.assertTrue(board.recursive.isChecked())
                self.assertFalse(board.only_open.isChecked())
                board.folder.setCurrentIndex(board.folder.findData(folder))
                board.recursive.setChecked(True)
                picker = NoteOpenPicker(reopened)
                self.assertEqual(picker.folder.currentData(),folder)
                self.assertFalse(picker.recursive.isChecked())
                self.assertTrue(picker.only_open.isChecked())
            finally:
                reopened.close()

    def test_filter_long_paths_and_enter(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);folder='Chương I — '+('Luật Thi hành án dân sự '*6).strip();v.create_folder(folder);v.create_folder('Con',folder)
            a=v.create('Điều 1',folder);b=v.create('Điều 2',folder+'/Con');v.create('Khác');text,rev=v.read(a);v.save(a,with_details(text,'Tên đặc biệt','Mô tả'),rev)
            w=Window(root);w.setStyleSheet(STYLE);w.show();w.edit(a);picker=NoteOpenPicker(w);picker.show();self.app.processEvents()
            try:
                self.assertLessEqual(picker.minimumSizeHint().width(),760);self.assertLessEqual(picker.width(),picker.screen().availableGeometry().width())
                picker.folder.setCurrentIndex(picker.folder.findData(folder));self.assertFalse(picker.rows[b].isHidden())
                picker.recursive.setChecked(False);self.assertTrue(picker.rows[b].isHidden())
                picker.search.setText('đặc biệt');self.assertEqual(picker.selected_name(),a)
                picker.only_open.setChecked(True);self.assertEqual(picker.selected_name(),a)
                picker.search.setText('missing');self.assertFalse(picker.open_button.isEnabled());self.assertIsNone(picker.selected_name())
                picker.search.setText('đặc biệt');picker.search.setFocus();QTest.keyClick(picker.search,Qt.Key.Key_Return);self.assertEqual(picker.result(),QDialog.DialogCode.Accepted)
            finally:picker.close();w.close()
    def test_plus_opens_selected_note_in_existing_window_without_adding_to_board(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a=v.create('A');b=v.create('B');w=Window(root);w.show();w.edit(a);w.remove_from_board(b)
            try:
                group=w.desk.groups[0];before=set(w.board.cards)
                def choose(picker):picker.listing.setCurrentItem(picker.rows[b]);return QDialog.DialogCode.Accepted
                with patch.object(NoteOpenPicker,'exec',choose):group.open_note()
                self.app.processEvents();self.assertEqual(w.current_document,b);self.assertIs(w.desk.locate(w.documents[b])[0],group);self.assertEqual(set(w.board.cards),before)
                self.assertTrue(w.documents[b].input.hasFocus())
                with patch.object(NoteOpenPicker,'exec',return_value=QDialog.DialogCode.Rejected):group.open_note()
                self.assertEqual(len(w.documents),2)
            finally:w.close()
    def test_rename_updates_open_picker(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a=v.create('A');w=Window(root);w.show();w.edit(a);picker=NoteOpenPicker(w)
            try:
                w.documents[a].title_field.setText('New name');self.assertTrue(w.documents[a].save())
                self.assertIn('New name.md',picker.rows);self.assertEqual(picker.selected_name(),'New name.md')
            finally:picker.close();w.close()
