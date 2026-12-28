import tempfile,unittest
from unittest.mock import patch
from PyQt6.QtCore import Qt,QPointF,QEvent
from PyQt6.QtGui import QHelpEvent
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication
from app import Window
from storage import Vault
from card_visuals import orthogonal_path

class PipeInteractionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def test_nearest_pipe_hover_and_tooltip_at_low_zoom_beats_stacking(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a,b,c=[v.create(n) for n in ('A','B','C')];w=Window(root);w.show()
            try:
                board=w.board
                for name,pos in zip((a,b,c),[(0,0),(800,0),(1300,0)]):board.cards[name].setPos(*pos)
                w.add_connection(a,b,'top','top');w.add_connection(a,c,'top','top');w.fit();board.set_zoom(.25);board.centerOn(500,-60);self.app.processEvents()
                short,long=board.edges
                short.setPath(orthogonal_path(QPointF(130,0),QPointF(930,0),'top','top',-64))
                long.setPath(orthogonal_path(QPointF(130,0),QPointF(1430,0),'top','top',-84))
                point=board.mapFromScene(QPointF(500,-88))
                self.assertIs(board.itemAt(point),long);w.set_board_view_only(True)
                QTest.mouseMove(board.viewport(),point,30);self.app.processEvents();self.assertEqual(board.hovered_connection,(a,c))
                event=QHelpEvent(QEvent.Type.ToolTip,point,board.viewport().mapToGlobal(point))
                self.app.sendEvent(board.viewport(),event)
                panel = board.pipe_preview_panel
                self.assertTrue(panel.isVisible())
                board.quick_preview.show_note(a)
                self.assertTrue(board.quick_preview.isVisible())
                self.assertFalse(panel.isVisible())
                self.app.sendEvent(board.viewport(),event)
                self.assertFalse(panel.isVisible())
                board.quick_preview.hide()
                self.app.sendEvent(board.viewport(),event)
                self.assertTrue(panel.isVisible())
                from PyQt6.QtWidgets import QLabel, QToolButton
                labels = [label.text() for label in panel.findChildren(QLabel)]
                for label in ('Từ', 'Đến', 'A', 'C', long.label):
                    self.assertIn(label, labels)
                original_geometry = panel.geometry()
                original_button = panel.findChildren(QToolButton,'openPipeNote')[0]
                panel.show_pipe(long, point + QPointF(20, 15).toPoint())
                self.assertEqual(panel.geometry(), original_geometry)
                inside = panel.mapToGlobal(panel.rect().center())
                with patch('pipe_preview.QCursor.pos', return_value=inside):
                    panel.dismiss_if_outside()
                    panel.show_pipe(short, point)
                    self.assertTrue(panel.isVisible())
                    self.assertEqual(panel.geometry(), original_geometry)
                    self.assertIs(panel.findChildren(QToolButton,'openPipeNote')[0], original_button)
                with patch('pipe_preview.QCursor.pos',return_value=panel.mapToGlobal(panel.rect().topLeft())-QPointF(20,20).toPoint()):
                    panel.show_pipe(short,point)
                self.assertIn('B',[label.text() for label in panel.findChildren(QLabel) if label.isVisible()])
                self.assertGreater(panel.height(),100)
                with patch.object(w,'edit') as edit:
                    button = panel.findChildren(QToolButton,'openPipeNote')[0]
                    QTest.mouseClick(button, Qt.MouseButton.LeftButton)
                    edit.assert_called_once_with(a)
                self.app.sendEvent(board.viewport(),event)
                button = panel.findChildren(QToolButton,'goPipeNote')[1]
                QTest.mouseClick(button, Qt.MouseButton.LeftButton)
                self.assertTrue(board.cards[c].isSelected())
                self.assertAlmostEqual(board.transform().m11(), .8)
                center = board.mapToScene(board.viewport().rect().center())
                self.assertLess((center - board.cards[c].sceneBoundingRect().center()).manhattanLength(), 5)
                long.setPath(orthogonal_path(QPointF(130,0),QPointF(1430,0),'top','top',-64))
                self.assertIs(board.itemAt(board.mapFromScene(QPointF(500,-64))),short)
            finally:w.close()
    def test_u_and_inverted_u_have_same_edit_delete_and_branch_gesture_paths(self):
        from branch_graph import edge_endpoint,note_endpoint
        for side in ('top','bottom','left','right'):
            with self.subTest(side=side),tempfile.TemporaryDirectory() as root:
                v=Vault(root);a,b,c=[v.create(n) for n in ('A','B','C')];w=Window(root);w.show()
                try:
                    board=w.board
                    positions=[(0,0),(900,0),(350,350)] if side in ('top','bottom') else [(0,0),(0,900),(500,350)]
                    for name,pos in zip((a,b,c),positions):board.cards[name].setPos(*pos)
                    w.add_connection(a,b,side,side);w.fit();board.set_zoom(.7);self.app.processEvents();edge=board.edges[0]
                    path=edge.path();self.assertEqual(path.elementCount(),4)
                    if side=='bottom':self.assertEqual(path.elementAt(1).y,168)  # Distant C does not block this rail.
                    elif side=='top':self.assertLess(path.elementAt(1).y,0)
                    elif side=='left':self.assertLess(path.elementAt(1).x,0)
                    else:self.assertEqual(path.elementAt(1).x,324)  # Keep the test.74 non-blocking-card rule.
                    point=board.mapFromScene(path.pointAtPercent(.3))
                    w.set_board_view_only(True);QTest.mouseMove(board.viewport(),point,30);self.app.processEvents();self.assertEqual(board.hovered_connection,(a,b));w.set_board_view_only(False)
                    with patch.object(board,'edit_connection') as edit:
                        QTest.mouseClick(board.viewport(),Qt.MouseButton.LeftButton,pos=point)
                        for _ in range(100):
                            if edit.called:break
                            QTest.qWait(20)
                        edit.assert_called_once_with((a,b))
                    j=board.junctions;start=board.mapFromScene(j.point(edge_endpoint((a,b))));end=board.mapFromScene(board.cards[c].mapToScene(board.cards[c].PORTS['left']))
                    QTest.mouseClick(board.viewport(),Qt.MouseButton.LeftButton,pos=start);QTest.mouseClick(board.viewport(),Qt.MouseButton.LeftButton,pos=end)
                    self.assertEqual(len(j.data()['branch_links']),1)
                    point=board.mapFromScene(board.edges[0].path().pointAtPercent(.15));w.prefs.set('triple_click_unlink',True)
                    QTest.mouseClick(board.viewport(),Qt.MouseButton.LeftButton,pos=point);QTest.mouseDClick(board.viewport(),Qt.MouseButton.LeftButton,pos=point);QTest.mouseClick(board.viewport(),Qt.MouseButton.LeftButton,pos=point)
                    self.assertEqual(w.connections,[]);self.assertFalse(j.data()['branch_links'])
                finally:w.close()
