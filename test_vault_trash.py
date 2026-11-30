import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication,QMessageBox
from storage import Vault
from trash import _local_move as move,entries,stored_path,purge
from app import Window
from trash_dialog import TrashDialog

class VaultTrashTests(unittest.TestCase):
    def setUp(self):
        self.native_paths=patch('system_trash.locations',return_value=[]);self.native_paths.start()
    def tearDown(self):self.native_paths.stop()
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def test_dialog_restores_folder_and_contents_to_original_location(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);v.create_folder('Luật');a=v.create('Điều 1','Luật');original=v.path(a).read_bytes();identity=move(v,'Luật');w=Window(root)
            try:
                dialog=TrashDialog(w);self.addCleanup(dialog.close);self.assertEqual(dialog.list.topLevelItem(0).text(2),'Thư mục')
                dialog.list.topLevelItem(0).setSelected(True);self.assertTrue(dialog.restore_button.isEnabled());dialog.restore_selected()
                self.assertEqual(v.path(a).read_bytes(),original);self.assertIn('Luật',w.folder_items);self.assertFalse(entries(v));self.assertEqual(dialog.list.topLevelItemCount(),0)
            finally:w.close()
    def test_permanent_delete_requires_confirmation_and_does_not_touch_live_notes(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a=v.create('A');live=v.create('Keep');identity=move(v,a);stored=stored_path(v,entries(v)[0]);w=Window(root)
            try:
                dialog=TrashDialog(w);self.addCleanup(dialog.close);dialog.list.topLevelItem(0).setSelected(True)
                with patch('trash_dialog.QMessageBox.warning',return_value=QMessageBox.StandardButton.No):dialog.delete_selected()
                self.assertTrue(stored.exists());self.assertTrue(entries(v))
                with patch('trash_dialog.QMessageBox.warning',return_value=QMessageBox.StandardButton.Yes):dialog.delete_selected()
                self.assertFalse(stored.exists());self.assertFalse(entries(v));self.assertTrue(v.path(live).exists())
            finally:w.close()
    def test_restore_collision_preserves_both_files(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a=v.create('A');move(v,a);v.create('A');before=v.path(a).read_bytes();w=Window(root)
            try:
                dialog=TrashDialog(w);self.addCleanup(dialog.close);dialog.list.topLevelItem(0).setSelected(True)
                with patch('trash_dialog.QMessageBox.warning') as warning:dialog.restore_selected();warning.assert_called_once()
                self.assertEqual(v.path(a).read_bytes(),before);self.assertEqual(len(entries(v)),1)
            finally:w.close()
    def test_bad_index_cannot_purge_outside_trash_or_entire_trash(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a=v.create('A');identity=move(v,a);item=entries(v)[0]
            for original,stored in [('A.md','A.md'),('..','.trash/'+identity+'/..')]:
                bad=dict(item,original=original,stored=stored);(v.root/'.trash/index.json').write_text(json.dumps([bad]))
                with self.assertRaises(ValueError):purge(v,identity)
                self.assertTrue((v.root/item['stored']).exists())
    def test_purge_folder_does_not_follow_internal_symlink_and_failure_keeps_index(self):
        with tempfile.TemporaryDirectory() as root,tempfile.TemporaryDirectory() as other:
            v=Vault(root);v.create_folder('Folder');v.create('A','Folder');outside=Path(other)/'keep.txt';outside.write_text('keep');(v.root/'Folder/link').symlink_to(outside)
            identity=move(v,'Folder')
            with patch('trash.shutil.rmtree',side_effect=PermissionError('denied')):
                with self.assertRaises(PermissionError):purge(v,identity)
            self.assertEqual(len(entries(v)),1);purge(v,identity);self.assertTrue(outside.exists());self.assertFalse(entries(v))
