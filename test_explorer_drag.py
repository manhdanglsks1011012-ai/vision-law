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
    def test_drag_starts_for_notes_and_boards_without_changing_folders(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);v.create_folder('Source');name=v.create('A','Source');w=Window(root);w.show()
            try:
                tree=w.list;folder=w.folder_items['Source'];folder.setExpanded(True);tree.setCurrentItem(w.tree_items[name])
                before=tree.verticalScrollBar().value()
                with patch('explorer.QDrag.exec',return_value=Qt.DropAction.CopyAction) as drag:
                    tree.startDrag(Qt.DropAction.CopyAction);drag.assert_called_once_with(Qt.DropAction.CopyAction|Qt.DropAction.MoveAction,Qt.DropAction.CopyAction)
                self.assertTrue(folder.isExpanded());self.assertEqual(tree.verticalScrollBar().value(),before)
                self.assertTrue(tree.acceptDrops());self.assertTrue(v.path(name).exists())
                tree.setCurrentItem(folder)
                with patch('explorer.QDrag.exec') as drag:tree.startDrag(Qt.DropAction.MoveAction);drag.assert_not_called()
            finally:w.close()
    def test_drop_moves_note_and_board_into_folder_and_back_to_root(self):
        with tempfile.TemporaryDirectory() as root:
            vault=Vault(root);vault.create_folder('Target');note=vault.create('A')
            window=Window(root);window.show();self.app.processEvents()
            try:
                tree=window.list;parent=window.active_board
                child=window.boards.create('Child');window.show_board(parent)
                window.add_board_card(child)
                window.add_connection(note,'Child.vlaw')
                window.reload()
                self.assertFalse(window.tree_items[note].icon(0).isNull())
                self.assertFalse(window.folder_items['Target'].icon(0).isNull())
                self.assertFalse(window.board_tree_items[child].icon(0).isNull())

                def drop(path,point):
                    mime=QMimeData();mime.setData(MIME,path.encode());state={}
                    event=SimpleNamespace(source=lambda:tree,mimeData=lambda:mime,position=lambda:QPointF(point),
                        setDropAction=lambda action:state.update(action=action),
                        accept=lambda:state.update(accepted=True),ignore=lambda:state.update(accepted=False))
                    tree.dragEnterEvent(event);tree.dragMoveEvent(event);tree.dropEvent(event)
                    return state

                target=lambda:tree.visualItemRect(window.folder_items['Target']).center()
                window.vault.locked_folders={'Target'}
                self.assertFalse(drop(note,target())['accepted'])
                window.vault.locked_folders.clear()
                self.assertTrue(drop(note,target())['accepted'])
                self.assertTrue(drop('Child.vlaw',target())['accepted'])
                self.assertIn(('Target/A.md','Target/Child.vlaw'),window.connections)
                self.assertEqual(window.boards.relative_path(child),'Target/Child.vlaw')

                point=tree.viewport().rect().bottomRight()
                self.assertIsNone(tree.itemAt(point))
                self.assertTrue(drop('Target/A.md',point)['accepted'])
                self.assertTrue(drop('Target/Child.vlaw',point)['accepted'])
                self.assertIn(('A.md','Child.vlaw'),window.connections)
            finally:window.close()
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
