import tempfile,unittest
from unittest.mock import patch
from PyQt6.QtCore import Qt,QPoint,QPointF,QSettings
from PyQt6.QtWidgets import QApplication,QMessageBox
from PyQt6.QtGui import QContextMenuEvent
from PyQt6.QtTest import QTest
from app import Window
from storage import Vault
from board_selection import selected,trash

class BoardMultiSelectTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.settings=tempfile.TemporaryDirectory();cls.addClassCleanup(cls.settings.cleanup)
        QSettings.setDefaultFormat(QSettings.Format.IniFormat);QSettings.setPath(QSettings.Format.IniFormat,QSettings.Scope.UserScope,cls.settings.name)
        cls.app=QApplication.instance() or QApplication([])
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.v=Vault(self.temp.name);self.names=[self.v.create(n) for n in ('A','B','C')]
        self.w=Window(self.temp.name);self.w.show();self.w.activateWindow();self.app.processEvents();self.b=self.w.board
        for i,n in enumerate(self.names):self.b.cards[n].setPos(i*500,0)
        self.w.add_connection(*self.names[:2]);self.w.fit();self.b.set_zoom(.7);self.b.history.commit()
    def tearDown(self):self.w.close();self.temp.cleanup()
    def point(self,name):return self.b.mapFromScene(self.b.cards[name].pos()+QPointF(100,60))
    def click(self,name):QTest.mouseClick(self.b.viewport(),Qt.MouseButton.LeftButton,Qt.KeyboardModifier.ControlModifier,pos=self.point(name))
    def test_ctrl_click_toggles_without_preview_or_connections(self):
        self.click(self.names[0]);self.click(self.names[1]);self.assertEqual(set(selected(self.b)),set(self.names[:2]));self.assertFalse(self.b.quick_preview.isVisible())
        self.click(self.names[0]);self.assertEqual(selected(self.b),[self.names[1]]);self.assertIsNone(self.b.connecting)
    def test_palette_color_button_receives_click_above_connected_port(self):
        from PyQt6.QtWidgets import QPushButton
        from card_visuals import COLORS, style_for

        source, target = self.names[:2]
        self.b.centerOn(self.b.cards[source])
        self.b.show_palette(source)
        palette = self.b.palette
        button = palette.widget().findChildren(QPushButton)[1]
        self.app.processEvents()
        center = button.mapTo(palette.widget(), button.rect().center())
        scene_point = palette.mapToScene(QPointF(center))
        card = self.b.cards[target]
        card.setPos(scene_point - card.PORTS['left'])
        point = self.b.mapFromScene(scene_point)
        self.assertEqual(self.b.port_at(point), (target, 'left'))
        QTest.mouseClick(self.b.viewport(), Qt.MouseButton.LeftButton, pos=point)
        self.assertEqual(style_for(self.w, source)['color'], COLORS[1])
        self.assertIsNone(self.b.connecting)
        self.assertIsNone(self.b.junctions.pending)

    def test_single_mouse_drag_clears_selection(self):
        name = self.names[0]
        card = self.b.cards[name]
        before = card.pos()
        start = self.point(name)
        end = start + QPoint(45, 30)
        QTest.mousePress(self.b.viewport(), Qt.MouseButton.LeftButton, pos=start)
        QTest.mouseMove(self.b.viewport(), end, 30)
        QTest.mouseRelease(self.b.viewport(), Qt.MouseButton.LeftButton, pos=end)
        self.assertNotEqual(card.pos(), before)
        self.assertEqual(selected(self.b), [])

    def test_drag_group_and_delete_are_single_undo_steps(self):
        self.click(self.names[0]);self.click(self.names[1]);before={n:QPointF(c.pos()) for n,c in self.b.cards.items()}
        start=self.point(self.names[0]);end=start+QPoint(45,30)
        QTest.mousePress(self.b.viewport(),Qt.MouseButton.LeftButton,pos=start);QTest.mouseMove(self.b.viewport(),end,30);QTest.mouseRelease(self.b.viewport(),Qt.MouseButton.LeftButton,pos=end)
        delta=self.b.cards[self.names[0]].pos()-before[self.names[0]];self.assertGreater(delta.manhattanLength(),10)
        self.assertEqual(self.b.cards[self.names[1]].pos()-before[self.names[1]],delta);self.assertEqual(self.b.cards[self.names[2]].pos(),before[self.names[2]])
        self.assertEqual(selected(self.b), [])
        QTest.keyClick(self.b,Qt.Key.Key_Z,Qt.KeyboardModifier.ControlModifier);self.assertEqual({n:c.pos() for n,c in self.b.cards.items()},before)
        self.click(self.names[0]);self.click(self.names[1]);QTest.keyClick(self.b,Qt.Key.Key_Delete)
        self.assertEqual(set(self.b.cards),{self.names[2]});self.assertTrue(all(self.v.path(n).exists() for n in self.names));self.assertEqual(self.w.connections,[])
        QTest.keyClick(self.b,Qt.Key.Key_Z,Qt.KeyboardModifier.ControlModifier);self.assertEqual(set(self.b.cards),set(self.names));self.assertIn(tuple(self.names[:2]),self.w.connections)
    def test_context_menu_for_group_and_explicit_trash_confirmation(self):
        self.click(self.names[0]);self.click(self.names[1]);point=self.point(self.names[0]);event=QContextMenuEvent(QContextMenuEvent.Reason.Mouse,point,self.b.mapToGlobal(point))
        labels=[]
        with patch('board_selection.QMenu.exec',lambda menu,pos:labels.extend(a.text() for a in menu.actions())):self.b.contextMenuEvent(event)
        self.assertTrue(any('2 ghi chú' in t and 'giữ tệp' in t for t in labels));self.assertTrue(any('khỏi vault' in t for t in labels))
        with patch('board_selection.QMessageBox.question',return_value=QMessageBox.StandardButton.No):trash(self.b,self.names[:2])
        self.assertTrue(all(self.v.path(n).exists() for n in self.names))
        from trash import _local_move,legacy_entries
        with patch('board_selection.QMessageBox.question',return_value=QMessageBox.StandardButton.Yes),patch('trash.move',side_effect=_local_move):trash(self.b,self.names[:2])
        self.assertEqual(len(legacy_entries(self.v)),2);self.assertEqual(set(self.b.cards),{self.names[2]})
