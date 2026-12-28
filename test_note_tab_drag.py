import tempfile
import unittest

from PyQt6.QtCore import QMimeData, QPointF, Qt
from PyQt6.QtGui import QDropEvent
from PyQt6.QtWidgets import QApplication

from app import Window
from storage import Vault


def drop_event(name, position):
    mime = QMimeData()
    mime.setData('application/x-vision-note', name.encode())
    event = QDropEvent(QPointF(position), Qt.DropAction.MoveAction, mime,
                       Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
    return event, mime


class NoteTabDragTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_drop_merges_into_tab_order_and_background_drop_detaches_live_note(self):
        with tempfile.TemporaryDirectory() as root:
            vault = Vault(root)
            first, second, third = [vault.create(name) for name in ('First', 'Second', 'Third')]
            window = Window(root)
            window.show()
            try:
                for name in (first, second, third):
                    window.edit(name)
                desk = window.desk
                editor = window.documents[third]
                desk.detach(editor)
                editor.input.setPlainText('Unsaved draft')
                destination = desk.groups[0]
                bar = destination.left.tabBar()
                event, mime = drop_event(third, bar.tabRect(0).topLeft())
                bar.dropEvent(event)
                self.assertTrue(event.isAccepted())
                self.assertEqual(len(desk.groups), 1)
                self.assertIs(destination.left.widget(0), editor)
                self.assertIs(destination.left.currentWidget(), editor)

                destination.sub.resize(700, 500)
                destination.sub.move(120, 100)
                self.app.processEvents()
                point = desk.area.viewport().rect().topLeft()
                event, mime = drop_event(third, point)
                desk.area.dropEvent(event)
                self.assertTrue(event.isAccepted())
                self.assertEqual(len(desk.groups), 2)
                self.assertIs(desk.current.left.currentWidget(), editor)
                self.assertEqual(editor.input.toPlainText(), 'Unsaved draft')
                self.assertTrue(editor.save())

                source = desk.current
                desk.move_document(window.documents[second], source.left)
                desk.merge_groups(source, destination)
                self.assertEqual(len(desk.groups), 1)
                self.assertEqual([destination.left.widget(i).name for i in range(3)],
                                 [first, third, second])
            finally:
                window.close()
