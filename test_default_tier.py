import tempfile,unittest
from PyQt6.QtCore import QPointF
from PyQt6.QtWidgets import QApplication
from app import Window
from storage import Vault
from boards import Boards
from card_visuals import style_for,COLORS

class DefaultTierTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def test_new_and_inserted_notes_start_at_t10_without_changing_existing_tiers(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a=v.create('A');w=Window(root);w.show();w.prefs.set('autosave',True)
            try:
                w.board.set_style(a,tier=3);created=w.create_at(QPointF(500,300));self.assertEqual(style_for(w,created)['tier'],10);self.assertEqual(style_for(w,created)['color'],COLORS[9]);self.assertEqual(style_for(w,a)['tier'],3)
                w.show_board_page();b=v.create('B');w.reload(preserve_documents=True);w.add_to_board([b]);self.assertEqual(style_for(w,b)['tier'],10);self.assertEqual(Boards(v).get(w.active_board)['styles'][b]['tier'],10)
                w.add_to_board([a]);self.assertEqual(style_for(w,a)['tier'],3)
                identity=w.boards.create('Other');w.show_board(identity);w.add_to_board([a]);self.assertEqual(style_for(w,a)['tier'],10)
            finally:w.close()
