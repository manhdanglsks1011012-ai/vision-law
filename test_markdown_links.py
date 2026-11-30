import unittest,tempfile
from pathlib import Path
from unittest.mock import patch
from PyQt6.QtWidgets import QApplication,QTextBrowser
from PyQt6.QtCore import Qt,QMimeData,QSettings,QUrl
from PyQt6.QtGui import QTextCursor
from PyQt6.QtTest import QTest,QSignalSpy
from live_editor import LiveEditor
from markdown_links import ACCENT,normalize_pasted_links,follow_link
from reading_view import render_markdown
class MarkdownLinkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def test_typed_link_renders_on_leaving_line_and_roundtrips(self):
        e=LiveEditor('');self.addCleanup(e.close);e.insertPlainText('[Luật](https://example.com/law)');e.insertPlainText('\nDòng tiếp');e.refresh_cursor_blocks()
        self.assertEqual(e.visibleText(),'Luật\nDòng tiếp');self.assertEqual(e.toPlainText(),'[Luật](https://example.com/law)\nDòng tiếp')
        self.assertTrue(any(s.format.foreground().color().name()==ACCENT for s in e.extraSelections()))
    def test_ctrl_click_activates_link_without_typing_or_browsing(self):
        e=LiveEditor('[Luật](https://example.com/law)\n\nSau');e.resize(500,220);e.show();self.addCleanup(e.close);self.app.processEvents()
        c=QTextCursor(e.document());c.setPosition(1);point=e.cursorRect(c).center();spy=QSignalSpy(e.linkActivated);original=e.toPlainText()
        QTest.mouseClick(e.viewport(),Qt.MouseButton.LeftButton,Qt.KeyboardModifier.ControlModifier,point)
        self.assertEqual(len(spy),1);self.assertEqual(spy[0][0].toString(),'https://example.com/law');self.assertEqual(e.toPlainText(),original)
    def test_selected_text_paste_url_and_markdown_rich_paste(self):
        e=LiveEditor('Tên luật');self.addCleanup(e.close);e.selectAll();mime=QMimeData();mime.setText('https://example.com');e.insertFromMimeData(mime)
        self.assertEqual(e.toPlainText(),'[Tên luật](https://example.com)')
        e.setPlainText('');mime=QMimeData();mime.setText('Đầu\n\n[Luật](https://example.com)\n\nSau');mime.setHtml('<p>[Luật](<a href="https://example.com">https://example.com</a>)</p>');e.insertFromMimeData(mime);e.refresh_cursor_blocks()
        self.assertIn('Luật',e.visibleText());self.assertNotIn('[Luật]',e.visibleText());self.assertIn('[Luật](https://example.com)',e.toPlainText())
    def test_repair_previous_wrapper_is_narrow_and_preserves_code(self):
        broken=r'\[Luật\]([https://example.com](https://example.com))';self.assertEqual(normalize_pasted_links(broken),'[Luật](https://example.com)')
        code='```\n'+broken+'\n```';self.assertEqual(normalize_pasted_links(code),code);self.assertEqual(normalize_pasted_links('`'+broken+'`'),'`'+broken+'`')
        e=LiveEditor(broken);self.addCleanup(e.close);self.assertEqual(e.visibleText(),'Luật');self.assertEqual(e.toPlainText(),'[Luật](https://example.com)')
    def test_reading_accent_does_not_modify_source_or_document_dirty(self):
        view=QTextBrowser();render_markdown(view,'[Luật](https://example.com)');self.addCleanup(view.close)
        self.assertEqual(view.toPlainText(),'Luật');self.assertTrue(view.extraSelections());self.assertEqual(view.extraSelections()[0].format.foreground().color().name(),ACCENT)
        e=LiveEditor('**Đậm**\n\n[Luật](https://example.com)');self.addCleanup(e.close);source=e.toPlainText();modified=e.document().isModified();e.refresh_cursor_blocks();self.assertEqual(e.toPlainText(),source);self.assertEqual(e.document().isModified(),modified)
    def test_existing_broken_note_autosaves_repaired_markdown_with_backup(self):
        from storage import Vault
        from app import Window
        with tempfile.TemporaryDirectory() as d:
            QSettings.setDefaultFormat(QSettings.Format.IniFormat);QSettings.setPath(QSettings.Format.IniFormat,QSettings.Scope.UserScope,d+'/settings')
            v=Vault(d);a=v.create('A');text,rev=v.read(a);broken=text+r'\[Luật\]([https://example.com](https://example.com))';v.save(a,broken,rev)
            w=Window(d);w.prefs.set('autosave',True)
            try:
                w.edit(a);QTest.qWait(2300);self.assertIn('[Luật](https://example.com)',v.read(a)[0]);self.assertNotIn('\\[Luật',v.read(a)[0]);self.assertTrue((Path(d)/'.vision-law/backups'/a).exists())
                with patch('browser_launcher.QDesktopServices.openUrl',return_value=True) as opening:
                    w.documents[a].follow(QUrl('https://example.com'));opening.assert_called_once()
            finally:w.close()

    def test_links_in_table_and_numbered_list_keep_their_structure(self):
        e=LiveEditor('5. Mục năm');self.addCleanup(e.close);e.moveCursor(QTextCursor.MoveOperation.End);e.insertPlainText(' [Luật](https://example.com)')
        self.assertIsNone(e.document().firstBlock().textList());self.assertIn('5. Mục năm [Luật](https://example.com)',e.toPlainText());self.assertNotIn('[Luật]',e.visibleText())
        e.setPlainText('| A | B |\n|---|---|\n| x | y |');e.setTextCursor(e.tables()[0].cellAt(1,0).firstCursorPosition());e.insertPlainText('[Luật](https://example.com)')
        self.assertEqual(e.tables()[0].columns(),2);self.assertIn('[Luật](https://example.com)',e.toPlainText());self.assertNotIn('[Luật]',e.visibleText())

    def test_ctrl_k_dialog_preserves_selection_and_inserts_named_link(self):
        from PyQt6.QtCore import QTimer
        from PyQt6.QtWidgets import QLineEdit,QDialogButtonBox
        e=LiveEditor('Tên văn bản');e.show();e.selectAll();self.addCleanup(e.close)
        def fill():
            dialog=QApplication.activeModalWidget();fields=dialog.findChildren(QLineEdit);fields[0].setText('Luật thi hành án');fields[1].setText('https://example.com/law');dialog.findChild(QDialogButtonBox).accepted.emit()
        QTimer.singleShot(0,fill);QTest.keyClick(e,Qt.Key.Key_K,Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(e.toPlainText(),'[Luật thi hành án](https://example.com/law)')
