import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PyQt6.QtCore import Qt
from storage import Vault
import test_sidebar
from app import Window

class RelocationTests(unittest.TestCase):
    def test_move_folder_rewrites_incoming_outgoing_links_and_positions(self):
        with tempfile.TemporaryDirectory() as directory:
            v=Vault(directory)
            v.create_folder('Luật'); v.create_folder('Khác')
            a=v.create('A','Luật'); b=v.create('B','Luật'); c=v.create('C')
            text,rev=v.read(a); v.save(a,'[[B#Điều 1|xem B]]\n[[C]]',rev)
            text,rev=v.read(c); v.save(c,'[[Luật/A|xem A]]',rev)
            v.save_layout({a:[21,34],b:[3,4]})
            v.relocate('Luật','Khác/Luật')
            self.assertEqual(v.read('Khác/Luật/A.md')[0],'[[Khác/Luật/B#Điều 1|xem B]]\n[[C]]')
            self.assertEqual(v.read(c)[0],'[[Khác/Luật/A|xem A]]')
            self.assertEqual(v.layout()['Khác/Luật/A.md'],[21,34])
            self.assertFalse((v.root/'Luật').exists())
            with self.assertRaises(ValueError): v.relocate('Khác','Khác/Luật/Bad')
            with self.assertRaises(ValueError): v.relocate('Khác/Luật/A.md','Khác/Luật/B.md')

    def test_failure_rolls_back_files(self):
        with tempfile.TemporaryDirectory() as directory:
            v=Vault(directory); a=v.create('A'); b=v.create('B'); v.connect(a,b)
            original=v.read(a)[0]
            with patch.object(v,'save_layout',side_effect=OSError('test disk error')):
                with self.assertRaises(OSError): v.relocate(b,'C.md')
            self.assertTrue(v.path(b).exists())
            self.assertFalse(v.path('C.md').exists())
            self.assertEqual(v.read(a)[0],original)

    def test_batch_rollback_restores_both_files_and_links(self):
        with tempfile.TemporaryDirectory() as root:
            vault = Vault(root)
            a, b, reference = [vault.create(name) for name in ('A', 'B', 'Reference')]
            vault.create_folder('Đích')
            _, revision = vault.read(reference)
            original = '[[A]] và [[B]]'
            vault.save(reference, original, revision)
            moves = [(name, 'Đích/' + name) for name in (a, b)]
            with patch.object(vault, 'save_layout', side_effect=OSError('test disk error')):
                with self.assertRaises(OSError):
                    vault.relocate_paths(moves)
            self.assertEqual(vault.read(reference)[0], original)
            for source, destination in moves:
                self.assertTrue(vault.path(source).exists())
                self.assertFalse(vault.path(destination).exists())
            vault.relocate_paths(moves)
            self.assertEqual(vault.read(reference)[0], '[[Đích/A]] và [[Đích/B]]')


class ExplorerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        test_sidebar.SidebarTests.setUpClass()
        cls.app = test_sidebar.SidebarTests.app
    def test_ctrl_click_and_group_menu_move_without_opening_notes(self):
        from PyQt6.QtTest import QTest
        from PyQt6.QtWidgets import QDialog

        with tempfile.TemporaryDirectory() as root:
            vault = Vault(root)
            names = [vault.create(name) for name in ('A', 'B')]
            vault.create_folder('Đích')
            window = Window(root)
            window.show()
            self.app.processEvents()
            tree = window.list
            try:
                with patch.object(window, 'edit') as edit:
                    for name in names:
                        point = tree.visualItemRect(window.tree_items[name]).center()
                        QTest.mouseClick(tree.viewport(), Qt.MouseButton.LeftButton,
                                         Qt.KeyboardModifier.ControlModifier, point)
                    edit.assert_not_called()
                QTest.mouseClick(tree.viewport(), Qt.MouseButton.RightButton, pos=point)
                self.assertCountEqual(tree.selected_notes(), names)
                def select_move(menu, _):
                    next(action for action in menu.actions()
                         if action.text() == 'Di chuyển đến…').trigger()
                def pick_folder(picker):
                    picker.tree.setCurrentItem(picker.items['Đích'])
                    self.assertTrue(picker.valid())
                    return QDialog.DialogCode.Accepted
                with patch('explorer.QMenu.exec', select_move), patch('move_picker.MovePicker.exec', pick_folder), patch.object(window, 'load', wraps=window.load) as reload:
                    tree.menu(point)
                    reload.assert_called_once()
                for name in names:
                    self.assertTrue(vault.path('Đích/' + name).exists())
                    self.assertFalse(vault.path(name).exists())
            finally:
                window.close()

    def test_folder_scope_tree_and_collapsible_search(self):
        from folder_scope import FolderScopePopup

        with tempfile.TemporaryDirectory() as root:
            vault = Vault(root)
            vault.create_folder('Luật')
            vault.create_folder('Chương II', 'Luật')
            vault.create_folder('Kho khóa')
            window = Window(root)
            window.show()
            try:
                window.toggle_folder_lock('Kho khóa')
                button = window.folder_filter
                popup = FolderScopePopup(button)
                child = popup.rows['Luật/Chương II']
                self.assertEqual(child.text(0), 'Chương II')
                self.assertIs(child.parent(), popup.rows['Luật'])
                self.assertFalse(popup.rows['Kho khóa'].isDisabled())
                popup.search.setText('chương ii')
                self.assertFalse(child.isHidden())
                self.assertTrue(child.parent().isExpanded())
                self.assertTrue(popup.rows['Kho khóa'].isHidden())
                child.setCheckState(0, Qt.CheckState.Checked)
                popup.search.clear()
                popup.rows['Kho khóa'].setCheckState(0, Qt.CheckState.Checked)
                self.assertFalse(window.folder_items['Luật'].isExpanded())
                self.assertEqual(popup.presets['all'].checkState(0), Qt.CheckState.Unchecked)
                self.assertCountEqual(button.scopes, ['Luật/Chương II', 'Kho khóa'])
                self.assertIn('Luật/Chương II', button.toolTip())
                window.focus_note_search()
                window.search.setText('Điều')
                window.search_toggle.click()
                self.assertTrue(window.search_controls.isHidden())
                window.focus_note_search()
                self.assertTrue(window.search_controls.isVisible())
                self.assertEqual(window.search.text(), 'Điều')
                self.assertCountEqual(button.scopes, ['Luật/Chương II', 'Kho khóa'])
                window.close()
                window = Window(root)
                self.assertCountEqual(window.folder_filter.scopes, ['Luật/Chương II', 'Kho khóa'])
            finally:
                window.close()

    def test_empty_folder_is_visible_in_file_filters_within_scope(self):
        with tempfile.TemporaryDirectory() as root:
            vault = Vault(root)
            folder = vault.create_folder('Bộ Luật Lao Động')
            window = Window(root)
            try:
                window.folder_filter.set_scopes([], 'unlocked')
                for kind in (1, 2):
                    window.type_filter.setCurrentIndex(kind)
                    self.assertFalse(window.folder_items[folder].isHidden())
                window.search.setText('Điều 1')
                self.assertTrue(window.folder_items[folder].isHidden())
                window.search.clear()
                window.folder_filter.set_scopes([], 'locked')
                self.assertTrue(window.folder_items[folder].isHidden())
            finally:
                window.close()

    def test_folder_lock_keeps_notes_readable_and_excludes_search_and_insertion(self):
        from PyQt6.QtCore import QPointF
        from note_picker import NotePicker

        with tempfile.TemporaryDirectory() as root:
            vault = Vault(root)
            vault.create_folder('Luật')
            vault.create_folder('Con', 'Luật')
            vault.create_folder('Khác')
            locked = vault.create('Điều 1', 'Luật/Con')
            available = vault.create('Điều 2', 'Khác')
            window = Window(root)
            try:
                window.add_to_board([locked])
                window.toggle_folder_lock('Luật')
                self.assertFalse(window.tree_items[locked].isHidden())
                window.search.setText('Điều')
                self.assertFalse(window.tree_items[locked].isHidden())
                self.assertFalse(window.tree_items[available].isHidden())
                window.folder_filter.set_scopes([], 'unlocked')
                self.assertTrue(window.tree_items[locked].isHidden())
                self.assertFalse(window.tree_items[available].isHidden())
                window.folder_filter.set_scopes([], 'locked')
                self.assertFalse(window.tree_items[locked].isHidden())
                self.assertTrue(window.tree_items[available].isHidden())
                window.folder_filter.set_scopes(['Luật', 'Khác'])
                self.assertFalse(window.tree_items[locked].isHidden())
                self.assertFalse(window.tree_items[available].isHidden())
                window.search.clear()
                window.folder_filter.set_scopes(['Khác'])
                self.assertTrue(window.tree_items[locked].isHidden())
                self.assertFalse(window.tree_items[available].isHidden())
                picker = NotePicker(window)
                self.assertNotIn(locked, picker.rows)
                self.assertIn(available, picker.rows)
                picker.close()
                card = window.board.cards[locked]
                old_position = card.pos()
                card.setPos(old_position + QPointF(50, 50))
                self.assertEqual(card.pos(), old_position)
                window.edit(locked)
                document = window.documents[locked]
                self.assertTrue(document.input.isReadOnly())
                self.assertTrue(document.title_field.isReadOnly())
                with self.assertRaises(PermissionError):
                    window.vault.create('Mới', 'Luật/Con')
                with self.assertRaises(PermissionError):
                    window.vault.relocate(locked, 'Khác/Điều 1.md')
                from trash import move
                with self.assertRaises(PermissionError):
                    move(window.vault, locked)
                window.reload()
                self.assertTrue(window.vault.is_locked(locked))
                window.toggle_folder_lock('Luật')
                window.edit(locked)
                self.assertFalse(window.documents[locked].input.isReadOnly())
            finally:
                window.close()

    def test_collapse_button_closes_two_deepest_levels_then_all(self):
        with tempfile.TemporaryDirectory() as root:
            vault = Vault(root)
            parent = ''
            folders = []
            for name in ('A', 'B', 'C', 'D'):
                parent = vault.create_folder(name, parent)
                folders.append(parent)
            window = Window(root)
            try:
                items = [window.folder_items[path] for path in folders]
                for item in items:
                    item.setExpanded(True)
                for expected in ((True, True, True, False), (True, True, False, False),
                                 (False, False, False, False), (True, False, False, False),
                                 (True, True, False, False), (True, True, True, True)):
                    window.list.collapse_folder_level()
                    self.assertEqual(tuple(item.isExpanded() for item in items), expected)
            finally:
                window.close()

    def test_sort_expand_remember_and_relocate(self):
        with tempfile.TemporaryDirectory() as d:
            v=Vault(d); v.create_folder('Z'); v.create_folder('A'); n=v.create('First')
            w=Window(d)
            try:
                self.assertEqual(w.list.topLevelItem(0).text(0),'A')
                self.assertEqual(w.list.topLevelItem(1).text(0),'Z')
                w.folder_items['A'].setExpanded(True)
                w.reload()
                self.assertTrue(w.folder_items['A'].isExpanded())
                self.assertFalse(w.folder_items['Z'].isExpanded())
                with patch.object(w,'edit') as focus:
                    w.list.activate(w.tree_items[n],0)
                    focus.assert_called_once_with(n)
                w.board.cards[n].setPos(99,88)
                w.list.relocate(n,'A/First.md')
                self.assertIn('A/First.md',w.names)
                self.assertEqual(w.board.cards['A/First.md'].x(),99)
            finally: w.close()
