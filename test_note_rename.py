import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from PyQt6.QtCore import QSettings, Qt
from PyQt6.QtWidgets import QApplication
from PyQt6.QtTest import QTest
from app import Window
from storage import Vault
from boards import Boards
from card_visuals import details
from portable_refs import read_manifest

class RenameIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.settings=tempfile.TemporaryDirectory();cls.addClassCleanup(cls.settings.cleanup)
        QSettings.setDefaultFormat(QSettings.Format.IniFormat);QSettings.setPath(QSettings.Format.IniFormat,QSettings.Scope.UserScope,cls.settings.name)
        cls.app=QApplication.instance() or QApplication([])
    def test_can_shorten_a_note_with_a_255_byte_filename(self):
        with tempfile.TemporaryDirectory() as root:
            vault = Vault(root)
            old = vault.create('ệ' * 84)
            self.assertEqual(len(old.encode('utf-8')), 255)
            original, _ = vault.read(old)
            window = Window(root)
            try:
                window.edit(old)
                document = window.documents[old]
                document.input.setPlainText('Nội dung đã chỉnh')
                document.title_field.setText('Điều 35')
                self.assertTrue(document.save())
                self.assertFalse(vault.path(old).exists())
                self.assertIn('Nội dung đã chỉnh', vault.read('Điều 35.md')[0])
                backup = vault.root / '.vision-law' / 'backups' / old
                self.assertEqual(backup.read_text(encoding='utf-8'), original)
            finally:
                window.close()

    def test_title_can_end_in_a_period(self):
        with tempfile.TemporaryDirectory() as root:
            vault = Vault(root)
            self.assertEqual(vault.create('Điều 1.'), 'Điều 1..md')
            window = Window(root)
            try:
                window.edit('Điều 1..md')
                document = window.documents['Điều 1..md']
                document.title_field.setText('Điều 2.')
                self.assertTrue(document.save())
                self.assertEqual(document.name, 'Điều 2..md')
                self.assertTrue(vault.path(document.name).is_file())
            finally:
                window.close()

    def test_title_rename_updates_file_live_tabs_references_all_boards_and_drafts(self):
        with tempfile.TemporaryDirectory() as d:
            v=Vault(d);a=v.create('Chưa đặt tên');b=v.create('B');c=v.create('C')
            text,rev=v.read(b);v.save(b,text+'[[Chưa đặt tên|tên riêng]]\n[Chưa đặt tên](Ch%C6%B0a%20%C4%91%E1%BA%B7t%20t%C3%AAn.md)\n',rev)
            w=Window(d);w.prefs.set('autosave',True);w.show();w.add_connection(b,a)
            first=w.active_board;second=w.boards.make('Second',{a:[10,20],c:[310,20]});second['edges']=[[a,c]];w.boards.data['boards'].append(second);w.boards.save()
            try:
                w.edit(b);other=w.documents[b];other.input.insertPlainText('Bản nháp đang viết.\n')
                w.edit(a);doc=w.documents[a];doc.input.setPlainText('Nội dung luật');group,tabs=w.desk.locate(doc)
                from note_picker import NotePicker
                picker=NotePicker(w);picker.rows[a].setCheckState(0, Qt.CheckState.Checked)
                doc.title_field.setText('Luật thi hành án dân sự');self.assertTrue(doc.save());new=doc.name
                self.assertEqual(picker.selected_names(),[new]);self.assertIn(new,picker.rows);self.assertNotIn(a,picker.rows);picker.close()
                self.assertEqual(new,'Luật thi hành án dân sự.md');self.assertFalse(v.path(a).exists());self.assertTrue(v.path(new).exists())
                self.assertIs(w.documents[new],doc);self.assertIs(w.documents[b],other);self.assertNotIn(a,w.documents)
                self.assertEqual(tabs.tabText(tabs.indexOf(doc)),'Luật thi hành án dân sự');self.assertEqual(tabs.tabToolTip(tabs.indexOf(doc)),new)
                self.assertIn(new,w.tree_items);self.assertNotIn(a,w.tree_items);self.assertIn(new,w.board.cards)
                self.assertIn('Luật thi hành án dân sự',w.board.cards[new].toolTip());self.assertIn((b,new),w.connections)
                self.assertEqual(details(v.read(new)[0],new)[0],'Luật thi hành án dân sự');self.assertIn('Nội dung luật',v.read(new)[0])
                self.assertIn('Bản nháp đang viết.',other.input.toPlainText());self.assertIn('Bản nháp đang viết.',v.read(b)[0]);self.assertIn('[[Luật thi hành án dân sự|tên riêng]]',v.read(b)[0])
                self.assertIn('Lu%E1%BA%ADt%20thi%20h%C3%A0nh%20%C3%A1n%20d%C3%A2n%20s%E1%BB%B1.md',v.read(b)[0])
                self.assertIn(new,read_manifest(v.read(b)[0]));self.assertNotIn(a,read_manifest(v.read(b)[0]))
                stored=Boards(v);self.assertIn([new,c],stored.get(second['id'])['edges']);self.assertIn([b,new],stored.get(first)['edges'])
                for (root,key),(states,index) in w.board.history.entries.items():
                    for state in states:self.assertNotIn(a,state['data']['positions'])
            finally:w.close()
    def test_explorer_rename_keeps_open_editor_and_updates_title(self):
        with tempfile.TemporaryDirectory() as d:
            v=Vault(d);a=v.create('Old');w=Window(d);w.prefs.set('autosave',True);w.edit(a);doc=w.documents[a];doc.input.insertPlainText('Draft')
            try:
                w.list.relocate(a,'New.md');self.assertEqual(doc.name,'New.md');self.assertIs(w.documents['New.md'],doc)
                self.assertEqual(doc.title_field.text(),'New');self.assertIn('Draft',doc.input.toPlainText());self.assertIn('Draft',v.read('New.md')[0])
            finally:w.close()
    def test_duplicate_name_does_not_overwrite_or_discard_input(self):
        with tempfile.TemporaryDirectory() as d:
            v=Vault(d);a=v.create('A');b=v.create('B');original_b=v.read(b)[0];w=Window(d);w.prefs.set('autosave',True);w.edit(a);doc=w.documents[a]
            try:
                doc.input.setPlainText('Không được mất');doc.title_field.setText('B')
                with patch('app.QMessageBox.warning'):self.assertFalse(doc.save())
                self.assertEqual(doc.name,a);self.assertEqual(v.read(b)[0],original_b);self.assertEqual(doc.input.toPlainText(),'Không được mất')
                doc.title_field.setText('C');self.assertTrue(doc.save());self.assertIn('Không được mất',v.read('C.md')[0])
            finally:w.close()
    def test_relative_markdown_links_and_literal_code_on_folder_move(self):
        with tempfile.TemporaryDirectory() as d:
            v=Vault(d);v.create_folder('One');v.create_folder('Two');a=v.create('A','One');b=v.create('B')
            text,rev=v.read(a);v.save(a,'[B](../B.md#section)\n`[[B]]`\n```\n[[B]]\n```',rev)
            text,rev=v.read(b);v.save(b,'[A](One/A.md)\n[[One/A#Section|alias]]',rev)
            v.relocate('One','Two/One');self.assertIn('[B](../../B.md#section)',v.read('Two/One/A.md')[0]);self.assertIn('`[[B]]`',v.read('Two/One/A.md')[0])
            self.assertIn('[A](Two/One/A.md)',v.read(b)[0]);self.assertIn('[[Two/One/A#Section|alias]]',v.read(b)[0])

    def test_failed_move_keeps_saved_content_and_can_retry(self):
        with tempfile.TemporaryDirectory() as d:
            v=Vault(d);a=v.create('A');w=Window(d);w.prefs.set('autosave',True);w.edit(a);doc=w.documents[a]
            try:
                doc.input.setPlainText('Nội dung phải giữ');doc.title_field.setText('New')
                with patch.object(w.vault,'save_layout',side_effect=OSError('disk error')),patch('app.QMessageBox.warning'):
                    self.assertFalse(doc.save())
                self.assertTrue(v.path(a).exists());self.assertFalse(v.path('New.md').exists());self.assertIn('Nội dung phải giữ',v.read(a)[0]);self.assertEqual(doc.name,a)
                self.assertEqual(details(v.read(a)[0],a)[0],'A')
                self.assertTrue(doc.save());self.assertEqual(doc.name,'New.md');self.assertIn('Nội dung phải giữ',v.read('New.md')[0])
            finally:w.close()
    def test_renaming_one_note_does_not_publish_another_notes_draft_title(self):
        with tempfile.TemporaryDirectory() as root:
            vault = Vault(root)
            first = vault.create('First')
            second = vault.create('Second')
            window = Window(root)
            try:
                window.edit(first)
                window.edit(second)
                other = window.documents[first]
                other.title_field.setText('Draft')
                current = window.documents[second]
                current.title_field.setText('Renamed')
                self.assertTrue(current.save())
                self.assertEqual(details(vault.read(first)[0], first)[0], 'First')
                self.assertEqual(other.title_field.text(), 'Draft')
                self.assertEqual(current.name, 'Renamed.md')
                other.title_field.setText('First')
            finally:
                window.close()

    def test_board_undo_after_rename_uses_new_identity(self):
        with tempfile.TemporaryDirectory() as d:
            v=Vault(d);a=v.create('A');b=v.create('B');w=Window(d);w.prefs.set('autosave',True)
            try:
                w.board.history.activate();w.add_connection(a,b);w.board.history.commit();w.edit(a);doc=w.documents[a];doc.title_field.setText('New');self.assertTrue(doc.save())
                w.board.history.step(-1);self.assertIn('New.md',w.board.cards);self.assertNotIn(a,w.board.cards)
                w.board.history.step(1);self.assertIn(('New.md',b),w.connections);self.assertTrue(v.path('New.md').exists());self.assertFalse(v.path(a).exists())
            finally:w.close()
