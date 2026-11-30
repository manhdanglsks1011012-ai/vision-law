import tempfile,unittest
from pathlib import Path
from PyQt6.QtCore import Qt,QSettings,QUrl,QMimeData
from PyQt6.QtGui import QTextCursor,QTextCharFormat
from PyQt6.QtWidgets import QApplication,QTextBrowser
from PyQt6.QtTest import QTest
from live_editor import LiveEditor
from footnotes import REF,DEFINITION,CONTINUATION,navigate,prepare
from reading_view import render_markdown

class FootnoteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def editor(self,text):
        e=LiveEditor(text);self.addCleanup(e.close);return e
    def test_existing_markdown_renders_superscript_and_roundtrips(self):
        source='Nội dung[^3] và phần sau[^4].\n\n[^3]: **Chú thích ba**\n\n[^4]: Chú thích bốn.'
        e=self.editor(source);self.assertNotIn('[^3]',e.visibleText());self.assertIn('3 ↩ Chú thích ba',e.visibleText());self.assertEqual(e.toPlainText(),source)
        it=e.document().firstBlock().begin();refs=[]
        while not it.atEnd():
            f=it.fragment();it+=1
            if f.charFormat().property(REF):refs.append(f.charFormat())
        self.assertEqual([f.property(REF) for f in refs],['3','4']);self.assertTrue(all(f.verticalAlignment()==QTextCharFormat.VerticalAlignment.AlignSuperScript for f in refs))
        e.moveCursor(QTextCursor.MoveOperation.Start);e.insertPlainText('Mới ');saved=e.toPlainText();self.assertIn('[^3]: **Chú thích ba**',saved);self.assertNotIn('vl-footnote',saved)
        again=self.editor(saved);self.assertEqual(again.visibleText(),e.visibleText())
    def test_ctrl_alt_f_inserts_unique_reference_and_definition_then_undo(self):
        e=self.editor('Nội dung[^4]\n\n[^4]: Đã có');e.show();e.setFocus();c=QTextCursor(e.document());c.movePosition(QTextCursor.MoveOperation.Start);e.setTextCursor(c);before=e.toPlainText()
        QTest.keyClick(e,Qt.Key.Key_F,Qt.KeyboardModifier.ControlModifier|Qt.KeyboardModifier.AltModifier)
        self.assertIn('[^5]',e.toPlainText());self.assertTrue(e.toPlainText().endswith('[^5]: '));self.assertEqual(e.textCursor().block().text(),'[^5]: ')
        e.undo();self.assertEqual(e.toPlainText(),before);e.redo();self.assertIn('[^5]: ',e.toPlainText())
        e.moveCursor(QTextCursor.MoveOperation.End);e.insertPlainText('Nội dung mới');e.clearFocus();e.refresh_cursor_blocks();self.assertIn('[^5]: Nội dung mới',e.toPlainText())
    def test_manually_typed_syntax_and_multiline_definition(self):
        source='Lời văn[^law].\n\n[^law]: Dòng đầu\n    Dòng tiếp theo\n\n    Đoạn tiếp.'
        e=self.editor(source);e.moveCursor(QTextCursor.MoveOperation.Start);e.insertPlainText('Thêm ');saved=e.toPlainText();self.assertIn('[^law]: Dòng đầu',saved);self.assertIn('    Dòng tiếp theo',saved);self.assertIn('    Đoạn tiếp.',saved)
        e=self.editor('');e.insertPlainText('Văn bản[^1]');e.insertPlainText('\n\n[^1]: Ghi chú');e.refresh_cursor_blocks()
        # Leaving the active source paragraph renders its marker without losing it.
        self.assertIn('[^1]: Ghi chú',e.toPlainText());self.assertIn('1 ↩ Ghi chú',e.visibleText())
    def test_reading_navigation_and_backlink_with_repeated_reference(self):
        view=QTextBrowser();self.addCleanup(view.close);render_markdown(view,'Đầu[^1].\n\nLần hai[^1].\n\n[^1]: Nội dung cuối.')
        second=view.document().find('Lần hai');view.setTextCursor(second);position=view.textCursor().position()
        self.assertTrue(navigate(view,QUrl('vl-footnote:1')));self.assertEqual(view.textCursor().blockFormat().property(DEFINITION),'1')
        self.assertTrue(navigate(view,QUrl('vl-footnote-back:1')));self.assertEqual(view.textCursor().position(),position)
        self.assertFalse(navigate(view,QUrl('vl-footnote:missing')))
    def test_code_and_escaped_markers_remain_literal(self):
        source='`[^1]`\n\n```\n[^2]: mã nguyên văn\n```\n\n\\[^3]'
        self.assertEqual(prepare(source),source);e=self.editor(source);self.assertIn('[^2]: mã nguyên văn',e.visibleText());self.assertEqual(e.toPlainText(),source)
    def test_footnotes_inside_lists_tables_and_pasted_text(self):
        e=self.editor('2. Mục');e.moveCursor(QTextCursor.MoveOperation.End);e.insertPlainText(' có[^a]');self.assertIn('2. Mục có[^a]',e.toPlainText());self.assertNotIn('[^a]',e.visibleText())
        e=self.editor('| A | B |\n|---|---|\n|x|y|');e.setTextCursor(e.tables()[0].cellAt(1,0).firstCursorPosition());e.insertPlainText('Ghi chú[^a]');self.assertIn('Ghi chú[^a]',e.toPlainText());self.assertEqual(len(e.tables()),1)
        e=self.editor('');mime=QMimeData();mime.setText('Văn bản[^a]\n\n[^a]: Nội dung cuối\n\nSau');e.insertFromMimeData(mime);e.refresh_cursor_blocks();self.assertIn('[^a]: Nội dung cuối',e.toPlainText());self.assertNotIn('[^a]',e.visibleText())
    def test_autosave_keeps_portable_footnotes_and_reopens(self):
        from app import Window
        from storage import Vault
        with tempfile.TemporaryDirectory() as d:
            QSettings.setDefaultFormat(QSettings.Format.IniFormat);QSettings.setPath(QSettings.Format.IniFormat,QSettings.Scope.UserScope,d+'/settings')
            v=Vault(d);a=v.create('A');w=Window(d);w.prefs.set('autosave',True)
            try:
                w.edit(a);doc=w.documents[a];doc.input.insertPlainText('Nội dung');doc.input.insert_footnote();doc.input.insertPlainText('Chú thích được lưu');QTest.qWait(2200)
                text=v.read(a)[0];self.assertIn('[^1]',text);self.assertIn('[^1]: Chú thích được lưu',text);self.assertNotIn('vl-footnote',text)
                doc.close();w.edit(a);self.assertIn('1 ↩ Chú thích được lưu',w.documents[a].input.visibleText())
            finally:w.close()

    def test_typing_next_to_reference_never_disappears_on_save(self):
        e=self.editor('[^1] đầu.\n\n[^1]: Cuối');e.moveCursor(QTextCursor.MoveOperation.Start);e.insertPlainText('Văn bản mới ')
        self.assertIn('Văn bản mới [^1] đầu.',e.toPlainText())
        again=self.editor(e.toPlainText());self.assertIn('Văn bản mới',again.visibleText())

    def test_old_escaped_footnote_pairs_repair_but_literal_examples_do_not(self):
        from footnotes import normalize_legacy_footnotes
        old=r'Văn bản\[^3\].'+'\n\n'+r'\[^3\]: Nội dung chú thích.'
        expected='Văn bản[^3].\n\n[^3]: Nội dung chú thích.'
        self.assertEqual(normalize_legacy_footnotes(old),expected);e=self.editor(old);self.assertEqual(e.toPlainText(),expected);self.assertIn('3 ↩',e.visibleText())
        literal=r'Chỉ ví dụ \[^3\]';self.assertEqual(normalize_legacy_footnotes(literal),literal)
        code='```\n'+old+'\n```';self.assertEqual(normalize_legacy_footnotes(code),code)
