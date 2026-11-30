import tempfile,unittest
from unittest.mock import patch
from PyQt6.QtWidgets import QApplication,QDialog
from PyQt6.QtGui import QContextMenuEvent
from app import Window,Card
from storage import Vault
from branch_graph import note_endpoint,edge_endpoint
from note_connect_picker import NoteConnectPicker,choose_connection


class NoteConnectTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();v=Vault(self.temp.name)
        self.a,self.b,self.c=[v.create(n) for n in ('A','B','C')]
        self.w=Window(self.temp.name);self.w.show();self.board=self.w.board
        for name,pos in zip((self.a,self.b,self.c),[(0,0),(650,0),(350,350)]):self.board.cards[name].setPos(*pos)
        self.w.fit();self.board.set_zoom(.8);self.app.processEvents()
    def tearDown(self):self.w.close();self.temp.cleanup()
    def select(self,name,port='left'):
        def choose(picker):
            picker.listing.setCurrentItem(picker.rows[name]);picker.target_port.setCurrentIndex(picker.target_port.findData(port))
            return QDialog.DialogCode.Accepted
        return patch.object(NoteConnectPicker,'exec',choose)
    def test_right_click_connects_and_undoes(self):
        point=self.board.mapFromScene(self.board.cards[self.a].mapToScene(Card.PORTS['right']))
        event=QContextMenuEvent(QContextMenuEvent.Reason.Mouse,point,self.board.viewport().mapToGlobal(point))
        with self.select(self.b):self.board.contextMenuEvent(event)
        self.assertIn((self.a,self.b),self.w.connections)
        self.assertEqual(self.w.boards.get(self.w.active_board)['ports'][self.a+'\n'+self.b],{'source':'right','target':'left'})
        self.board.history.step(-1);self.assertNotIn((self.a,self.b),self.w.connections)
    def test_existing_connection_is_not_rewired(self):
        self.w.add_connection(self.a,self.b,'right','top')
        with self.select(self.b):choose_connection(self.board,note_endpoint(self.a,'bottom'))
        self.assertEqual(self.w.boards.get(self.w.active_board)['ports'][self.a+'\n'+self.b],{'source':'right','target':'top'})
    def test_midpoint_creates_true_branch(self):
        self.w.add_connection(self.a,self.b,'right','left')
        with self.select(self.c,'top'):choose_connection(self.board,edge_endpoint((self.a,self.b)))
        self.assertEqual(self.w.connections,[(self.a,self.b)])
        link=self.w.boards.get(self.w.active_board)['branch_links'][0]
        self.assertEqual(link['source'],edge_endpoint((self.a,self.b)))
        self.assertEqual(link['target'],note_endpoint(self.c,'top'))
    def test_candidates_filters_cancel_and_guards(self):
        picker=NoteConnectPicker(self.board,note_endpoint(self.a,'right'))
        self.assertNotIn(self.a,picker.rows);picker.search.setText('B');self.assertEqual(picker.selected_name(),self.b);picker.close()
        with patch.object(NoteConnectPicker,'exec',return_value=QDialog.DialogCode.Rejected):choose_connection(self.board,note_endpoint(self.a,'right'))
        self.assertFalse(self.w.connections)
        for zoom,readonly in [(.5,False),(.8,True)]:
            self.board.set_zoom(zoom);self.w.set_board_view_only(readonly)
            with patch.object(NoteConnectPicker,'exec') as execute:choose_connection(self.board,note_endpoint(self.a,'right'));execute.assert_not_called()
