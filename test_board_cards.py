import tempfile
import unittest
from unittest.mock import patch

from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

from app import Window
from board_insert import BoardInsertPicker
from branch_graph import note_endpoint
from note_connect_picker import NoteConnectPicker
from storage import Vault


class BoardCardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_new_board_creates_only_a_board_row_and_file(self):
        with tempfile.TemporaryDirectory() as root:
            vault = Vault(root)
            window = Window(root)
            try:
                with patch('app.QInputDialog.getText',return_value=('How to ask',True)):
                    window.new_board()
                identity = window.active_board
                self.assertEqual(window.board_tree_items[identity].text(0),'How to ask')
                self.assertEqual(window.boards.relative_path(identity),'How to ask.vlaw')
                self.assertEqual(set(window.tree_items),set(vault.notes()))
                self.assertFalse((vault.root/'How to ask.md').exists())
            finally:
                window.close()

    def test_square_card_opens_target_tab_and_keeps_links_and_tier_after_rename(self):
        with tempfile.TemporaryDirectory() as root:
            vault = Vault(root)
            note = vault.create('Note')
            window = Window(root)
            window.show()
            try:
                parent = window.active_board
                target = window.boards.create('Nested')
                path = window.boards.relative_path(target)
                window.boards.data['open'].remove(target)
                window.show_board(parent)
                window.rebuild_tabs()

                picker = BoardInsertPicker(window, as_card=True)
                self.assertEqual(picker.selected_id(), target)
                self.assertTrue(picker.place.isEnabled())  # An empty board can be opened too.
                window.add_board_card(target)
                card = window.board.cards[path]
                self.assertEqual(card.rect().width(), card.rect().height())
                self.assertLess(card.rect().height(),window.board.cards[note].rect().width())
                self.assertGreater(card.rect().height(),window.board.cards[note].rect().height())
                self.assertEqual(card.PORTS['bottom'].y(),card.rect().height())
                self.assertFalse(BoardInsertPicker(window, as_card=True).place.isEnabled())
                window.set_vault_pref('note_open_filters', {'only_open': True})
                connector = NoteConnectPicker(window.board, note_endpoint(note, 'right'))
                self.assertEqual(connector.selected_name(), path)
                card.setPos(540, window.board.cards[note].rect().center().y()-card.rect().center().y())
                window.add_connection(note, path, 'right', 'left')
                window.add_connection(path, note, 'top', 'top')
                window.board.set_style(path, tier=4)
                self.assertEqual(len(window.connections), 2)
                self.assertEqual(window.board.edges[0].path().pointAtPercent(1),
                                 card.mapToScene(card.PORTS['left']))
                self.assertNotIn('Nested', vault.read(note)[0])

                from card_text import draw_compact_text
                for zoom in (.25,.45):
                    window.board.set_zoom(zoom)
                    window.board.centerOn(card)
                    with patch('card_text.draw_compact_text',wraps=draw_compact_text) as draw:
                        card.update()
                        window.board.viewport().grab()
                        self.assertTrue(any(call.args[1]=='Nested' and call.kwargs['width']==card.rect().width()
                                            for call in draw.call_args_list))
                window.board.set_zoom(1)
                window.board.centerOn(card)
                self.app.processEvents()
                point = window.board.mapFromScene(card.mapToScene(card.rect().center()))
                QTest.mouseClick(window.board.viewport(), Qt.MouseButton.LeftButton, pos=point)
                self.app.processEvents()
                self.assertEqual(window.active_board, parent)
                self.assertTrue(card.isSelected())
                QTest.mouseDClick(window.board.viewport(), Qt.MouseButton.LeftButton, pos=point)
                self.app.processEvents()
                self.assertEqual(window.active_board, target)
                self.assertEqual(window.tabs.count(), 2)
                self.assertTrue(window.list.relocate(path, 'Renamed.vlaw'))
                window.open_board_id(parent)
                self.assertEqual(window.board.cards['Renamed.vlaw'].title, 'Renamed')
                self.assertIn((note, 'Renamed.vlaw'), window.connections)
                self.assertIn(('Renamed.vlaw', note), window.connections)
                self.assertEqual(window.boards.get(parent)['styles']['Renamed.vlaw']['tier'], 4)
                window.edit(note)
                self.assertIn(note, window.documents)
            finally:
                window.close()
