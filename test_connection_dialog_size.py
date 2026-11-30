import tempfile,unittest
from unittest.mock import patch
from PyQt6.QtWidgets import QApplication,QLabel,QDialog
from app import Window
from storage import Vault
from branch_graph import note_endpoint
from theme import STYLE

class ConnectionDialogSizeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def test_long_note_names_wrap_without_stretching_regular_and_branch_dialog(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a=v.create('Dieu 42 '+('nghia vu thi hanh an '*8));b=v.create('Dieu 43 '+('mien giam nghia vu '*8));w=Window(root);w.setStyleSheet(STYLE);w.show()
            try:
                w.add_connection(a,b,'right','left');w.board.edit_connection((a,b));dialog=w.board.edge_editor;self.app.processEvents()
                def check(dialog):
                    dialog.show();self.app.processEvents();title=dialog.findChild(QLabel,'connectionEndpoints')
                    self.assertLessEqual(dialog.width(),620);self.assertLessEqual(dialog.minimumSizeHint().width(),620);self.assertTrue(title.wordWrap())
                    self.assertGreater(title.height(),title.fontMetrics().height());self.assertIn(a[:-3],title.text());self.assertIn(b[:-3],title.text())
                check(dialog);dialog.close()
                j=w.board.junctions;j.commit(note_endpoint(a,'top'),note_endpoint(b,'top'));identity=j.data()['branch_links'][0]['id']
                def cancel(dialog):check(dialog);return QDialog.DialogCode.Rejected
                with patch.object(QDialog,'exec',cancel):j.edit(identity)
            finally:w.close()
