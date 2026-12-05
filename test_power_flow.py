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
    def test_idle_has_no_animation_timer_or_phase_changes(self):
        b=self.board;phase=b.flow_phase;QTest.qWait(200)
        self.assertFalse(b.flow_timer.isActive());self.assertEqual(b.flow_phase,phase)
    def test_hover_starts_and_leave_stops_animation(self):
        b=self.board;b.set_hover_connection((self.a,self.b));self.assertTrue(b.flow_timer.isActive());phase=b.flow_phase
        QTest.qWait(180);self.assertNotEqual(b.flow_phase,phase)
        b.set_hover_connection(None);self.assertFalse(b.flow_timer.isActive())
        phase=b.flow_phase;QTest.qWait(180);self.assertEqual(b.flow_phase,phase)
    def test_branch_animates_only_selected_branch(self):
        b=self.board;self.w.set_board_view_only(False);b.junctions.commit(edge_endpoint((self.a,self.b)),note_endpoint(self.c,'top'));self.w.set_board_view_only(True)
        identity=b.junctions.data()['branch_links'][0]['id'];b.junctions.highlight(identity)
        self.assertIs(b.power_flow.target(),b.junctions.items[identity]);self.assertTrue(b.flow_timer.isActive())
        b.junctions.highlight(None);self.assertFalse(b.flow_timer.isActive())
    def test_hidden_and_minimized_stop_timer(self):
        b=self.board;b.set_hover_connection((self.a,self.b));b.hide();self.app.processEvents();self.assertFalse(b.flow_timer.isActive())
        b.show();self.w.showMinimized();self.app.processEvents();self.assertFalse(b.flow_timer.isActive())
