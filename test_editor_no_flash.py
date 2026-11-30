import tempfile,unittest
from unittest.mock import patch
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QTextCursor
from app import Window
from storage import Vault

class EditorNoFlashTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def test_body_save_does_not_rebuild_board_or_start_page_transition(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a=v.create('A');w=Window(root);w.show();w.prefs.set('autosave',True);w.edit(a);doc=w.documents[a]
            try:
                doc.input.insertPlainText('Nội dung đang soạn');self.app.processEvents();doc.input.setFocus();self.app.processEvents();position=doc.input.textCursor().position()
                with patch.object(w.board,'redraw_edges',wraps=w.board.redraw_edges) as redraw,patch.object(w.desk.motion,'play') as motion:
                    self.assertTrue(doc.save());redraw.assert_not_called();motion.assert_not_called()
                self.assertEqual(doc.input.textCursor().position(),position);self.assertTrue(doc.input.hasFocus());self.assertIn('Nội dung đang soạn',v.read(a)[0])
                doc.render()
                with patch('reading_view.render_markdown') as rendering:doc.render();rendering.assert_not_called()
            finally:w.close()
    def test_rename_refresh_is_atomic_and_preserves_editor_selection(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a=v.create('A');w=Window(root);w.show();w.prefs.set('autosave',True);w.edit(a);doc=w.documents[a]
            try:
                doc.input.setPlainText('abcdefghi');c=doc.input.textCursor();c.setPosition(2);c.setPosition(7,QTextCursor.MoveMode.KeepAnchor);doc.input.setTextCursor(c);doc.input.setFocus();self.app.processEvents();doc.title_field.setText('B')
                with patch.object(w,'load') as reload,patch.object(doc,'refresh_relations') as rebuild,patch.object(w.desk.motion,'play') as motion,patch.object(doc.input,'setPlainText',wraps=doc.input.setPlainText) as reset:
                    self.assertTrue(doc.save());reload.assert_not_called();rebuild.assert_not_called();motion.assert_not_called();reset.assert_not_called()
                self.assertTrue(w.updatesEnabled());self.assertTrue(doc.input.hasFocus());self.assertEqual(doc.input.textCursor().selectedText(),'cdefg');self.assertEqual(doc.name,'B.md');self.assertEqual(w.desk._motion_depth,0)
            finally:w.close()

    def test_title_draft_autosave_never_replaces_input_or_selection(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a=v.create('A');w=Window(root);w.show();w.prefs.set('autosave',True);w.edit(a);doc=w.documents[a]
            try:
                doc.title_field.setFocus();self.app.processEvents();doc.title_field.setText('Draft title');doc.title_field.setSelection(2,4)
                with patch.object(doc.title_field,'setText',wraps=doc.title_field.setText) as reset:
                    doc.save(automatic=True);reset.assert_not_called()
                self.assertEqual(doc.title_field.selectedText(),'aft ');self.assertEqual(doc.name,a)
                self.assertTrue(doc.title_field.hasFocus())
            finally:doc.title_field.setText('A');w.close()

    def test_summary_save_keeps_relation_widgets_and_cursor(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a=v.create('A');b=v.create('B');w=Window(root);w.show();w.prefs.set('autosave',True);w.add_connection(a,b);w.edit(a);doc=w.documents[a]
            try:
                rows=list(doc.relationship_cards);doc.summary_field.setText('Description being edited');doc.summary_field.setFocus();doc.summary_field.setCursorPosition(5);self.app.processEvents()
                with patch.object(doc,'refresh_relations',wraps=doc.refresh_relations) as rebuild:
                    self.assertTrue(doc.save(automatic=True));rebuild.assert_not_called()
                self.assertEqual(doc.relationship_cards,rows);self.assertEqual(doc.summary_field.cursorPosition(),5);self.assertTrue(doc.summary_field.hasFocus())
            finally:w.close()

    def test_rename_keeps_sidebar_rows_and_board_cards_alive(self):
        from boards import Boards
        from branch_graph import edge_endpoint,note_endpoint
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a,b,c=[v.create(n) for n in ('A','B','C')];w=Window(root);w.show();w.prefs.set('autosave',True)
            try:
                w.add_connection(a,b,'right','left');w.board.junctions.commit(edge_endpoint((a,b)),note_endpoint(c,'top'))
                w.edit(a);w.edit(b);doc=w.documents[a];other=w.documents[b]
                rows=list(other.relationship_cards);panels={side:panel[1] for side,panel in other.panels.items()};card=w.board.cards[a]
                row=next(r for r in rows if r.reference_record['other']==a)
                doc.title_field.setText('Renamed')
                with patch.object(w,'load') as reload,patch.object(other,'refresh_relations') as rebuild,patch.object(w,'setUpdatesEnabled') as updates:
                    self.assertTrue(doc.save());reload.assert_not_called();rebuild.assert_not_called();updates.assert_not_called()
                self.assertIs(w.board.cards['Renamed.md'],card);self.assertEqual(other.relationship_cards,rows)
                self.assertEqual({side:panel[1] for side,panel in other.panels.items()},panels)
                self.assertEqual(row.reference_record['other'],'Renamed.md');self.assertIn('Renamed',row.reference_link.text())
                with patch.object(w,'edit') as opened:
                    row.reference_link.linkActivated.emit('note');opened.assert_called_once_with('Renamed.md')
                self.assertIn(('Renamed.md',b),w.connections)
                w.boards.save();saved=Boards(v).get(w.active_board)
                self.assertIn(['Renamed.md',b],saved['edges']);self.assertEqual(saved['branch_links'][0]['source'],edge_endpoint(('Renamed.md',b)))
            finally:w.close()
