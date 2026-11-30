import tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from PyQt6.QtCore import Qt,QMimeData,QPointF
from PyQt6.QtWidgets import QApplication
from PyQt6.QtTest import QTest
from app import Window
from storage import Vault
from explorer_drag import MIME,drag_pixmap

class ExplorerDragTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def event(self,tree,source,point):
        mime=QMimeData();mime.setData(MIME,source.encode());state={'accepted':False}
        return SimpleNamespace(source=lambda:tree,mimeData=lambda:mime,position=lambda:QPointF(point),setDropAction=lambda _:None,accept=lambda:state.update(accepted=True),ignore=lambda:state.update(accepted=False)),state
    def test_drag_feedback_real_move_and_success_fade(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);v.create_folder('Folder');a=v.create('A');b=v.create('B');text,rev=v.read(b);v.save(b,'[[A]]',rev)
            w=Window(root);w.show();w.prefs.set('autosave',True)
            try:
                tree=w.list;tree.scrollToItem(w.folder_items['Folder']);self.app.processEvents();item=w.tree_items[a]
                self.assertFalse(drag_pixmap(item,a).isNull());self.assertTrue(tree.isAnimated())
                e,state=self.event(tree,a,tree.visualItemRect(w.folder_items['Folder']).center());tree.dragEnterEvent(e);self.assertTrue(state['accepted']);tree.dragMoveEvent(e);QTest.qWait(200)
                self.assertTrue(tree.drop_hint.isVisible());self.assertGreater(tree.drop_hint.opacity,.9);self.assertTrue(tree.expand_timer.isActive())
                tree.dropEvent(e);self.assertTrue(state['accepted']);self.assertFalse(v.path(a).exists());self.assertTrue(v.path('Folder/A.md').exists())
                self.assertTrue(w.folder_items['Folder'].isExpanded());self.assertTrue(tree.drop_hint.success);self.assertGreater(tree.drop_hint.opacity,.9)
                self.assertIn('Folder/A',v.read(b)[0]);QTest.qWait(750);self.assertFalse(tree.drop_hint.isVisible())
            finally:w.close()
    def test_invalid_drop_and_cancel_do_not_move_files(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);v.create_folder('Folder');v.create_folder('Child','Folder');a=v.create('A');v.create('A','Folder');w=Window(root);w.show()
            try:
                tree=w.list;self.app.processEvents();point=tree.visualItemRect(w.folder_items['Folder']).center();e,state=self.event(tree,a,point)
                tree.dragMoveEvent(e);self.assertFalse(tree.drop_hint.valid);tree.dropEvent(e);self.assertFalse(state['accepted']);self.assertTrue(v.path(a).exists())
                w.folder_items['Folder'].setExpanded(True);self.app.processEvents();child=tree.visualItemRect(w.folder_items['Folder/Child']).center();self.assertFalse(tree.drop_target(child,'Folder')[2])
                tree.dragLeaveEvent(e);self.assertFalse(tree.drop_hint.isVisible());self.assertFalse(tree.expand_timer.isActive())
            finally:w.close()
