import tempfile,unittest
from PyQt6.QtWidgets import QApplication
from PyQt6.QtTest import QTest
from app import Window
from storage import Vault
from branch_graph import note_endpoint,edge_endpoint

class PowerFlowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();v=Vault(self.temp.name);self.a,self.b,self.c=[v.create(n) for n in ('A','B','C')]
        self.w=Window(self.temp.name);self.w.show();self.w.activateWindow();self.app.processEvents();self.board=self.w.board
        self.w.add_connection(self.a,self.b);self.w.set_board_view_only(True);self.board._camera_busy_until=0
    def tearDown(self):self.w.close();self.w.deleteLater();self.app.processEvents();self.temp.cleanup()
    def test_visible_board_animates_without_hover_and_stops_below_threshold(self):
        b=self.board;b.set_zoom(.4);b._camera_busy_until=0;phase=b.flow_phase;QTest.qWait(280)
        self.assertTrue(b.flow_timer.isActive());self.assertNotEqual(b.flow_phase,phase)
        self.assertEqual(b.edges[0]._flow_cache[0][1],b.flow_phase)
        b.set_zoom(.29);phase=b.flow_phase;QTest.qWait(280)
        self.assertFalse(b.flow_timer.isActive());self.assertEqual(b.flow_phase,phase)
        b.set_zoom(.30);self.assertTrue(b.flow_timer.isActive())
    def test_editor_pauses_and_return_to_board_resumes(self):
        b=self.board;b.set_zoom(.4);self.w.edit(self.a);self.app.processEvents()
        self.assertFalse(b.flow_timer.isActive());phase=b.flow_phase;QTest.qWait(180);self.assertEqual(phase,b.flow_phase)
        self.w.desk.board();self.app.processEvents();self.assertTrue(b.flow_timer.isActive())
    def test_branches_keep_ambient_animation_after_hover_leaves(self):
        b=self.board;self.w.set_board_view_only(False);b.junctions.commit(edge_endpoint((self.a,self.b)),note_endpoint(self.c,'top'));self.w.set_board_view_only(True);b.set_zoom(.4)
        identity=b.junctions.data()['branch_links'][0]['id'];b.junctions.highlight(identity)
        self.assertTrue(b.flow_timer.isActive());b.junctions.highlight(None);self.assertTrue(b.flow_timer.isActive())
    def test_hidden_and_minimized_stop_timer(self):
        b=self.board;b.set_hover_connection((self.a,self.b));b.hide();self.app.processEvents();self.assertFalse(b.flow_timer.isActive())
        b.show();self.w.showMinimized();self.app.processEvents();self.assertFalse(b.flow_timer.isActive())
