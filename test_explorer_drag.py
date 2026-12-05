import tempfile,unittest
from unittest.mock import patch
from types import SimpleNamespace
from PyQt6.QtCore import Qt,QMimeData,QPointF
from PyQt6.QtWidgets import QApplication,QDialog
from app import Window
from storage import Vault
from explorer_drag import MIME
from move_picker import MovePicker

class ExplorerDragTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def test_drag_only_exports_notes_without_changing_folders(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);v.create_folder('Source');name=v.create('A','Source');w=Window(root);w.show()
            try:
                tree=w.list;folder=w.folder_items['Source'];folder.setExpanded(True);tree.setCurrentItem(w.tree_items[name])
                before=tree.verticalScrollBar().value()
                with patch('explorer.QDrag.exec',return_value=Qt.DropAction.CopyAction) as drag:
                    tree.startDrag(Qt.DropAction.CopyAction);drag.assert_called_once_with(Qt.DropAction.CopyAction,Qt.DropAction.CopyAction)
                self.assertTrue(folder.isExpanded());self.assertEqual(tree.verticalScrollBar().value(),before)
                self.assertFalse(tree.acceptDrops());self.assertTrue(v.path(name).exists())
                tree.setCurrentItem(folder)
                with patch('explorer.QDrag.exec') as drag:tree.startDrag(Qt.DropAction.MoveAction);drag.assert_not_called()
            finally:w.close()
    def test_internal_drop_is_rejected_and_never_moves_or_expands(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);v.create_folder('Target');a=v.create('A');w=Window(root);w.show()
            try:
                folder=w.folder_items['Target'];folder.setExpanded(False);mime=QMimeData();mime.setData(MIME,a.encode());state={}
                event=SimpleNamespace(source=lambda:w.list,mimeData=lambda:mime,position=lambda:QPointF(10,10),ignore=lambda:state.update(ignored=True))
                with patch.object(w.list,'relocate') as move:
                    for handler in (w.list.dragEnterEvent,w.list.dragMoveEvent,w.list.dropEvent):handler(event)
                    move.assert_not_called()
                self.assertTrue(state['ignored']);self.assertFalse(folder.isExpanded());self.assertTrue(v.path(a).exists())
            finally:w.close()
    def test_picker_move_updates_links_and_cancel_does_nothing(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);v.create_folder('Target');a=v.create('A');b=v.create('B');_,revision=v.read(b);v.save(b,'[[A]]',revision);w=Window(root);w.show()
            try:
                with patch.object(MovePicker,'exec',return_value=QDialog.DialogCode.Rejected):w.list.move_dialog(w.tree_items[a])
                self.assertTrue(v.path(a).exists())
                def choose(p):p.tree.setCurrentItem(p.items['Target']);p.accept();return p.result()
                with patch.object(MovePicker,'exec',choose):w.list.move_dialog(w.tree_items[a])
                self.assertFalse(v.path(a).exists());self.assertTrue(v.path('Target/A.md').exists());self.assertIn('Target/A',v.read(b)[0])
            finally:w.close()
    def test_picker_search_exclusions_and_collisions(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);v.create_folder('Source');v.create_folder('Child','Source');v.create_folder('Target');v.create_folder('Free');a=v.create('A','Source');v.create('A','Target');w=Window(root)
            try:
                p=MovePicker(w,a)
                try:
                    self.assertFalse(p.confirm.isEnabled());p.tree.setCurrentItem(p.items['Target']);self.assertFalse(p.confirm.isEnabled())
                    p.tree.setCurrentItem(p.items['Free']);self.assertTrue(p.confirm.isEnabled());p.search.setText('Target');self.assertFalse(p.confirm.isEnabled());self.assertTrue(p.items['Free'].isHidden());self.assertFalse(p.items['Target'].isHidden())
                finally:p.close()
                p=MovePicker(w,'Source')
                try:self.assertNotIn('Source',p.items);self.assertNotIn('Source/Child',p.items)
                finally:p.close()
            finally:w.close()
