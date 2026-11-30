import tempfile,unittest
from unittest.mock import patch
from PyQt6.QtWidgets import QMessageBox
from pathlib import Path
from PyQt6.QtCore import Qt,QMimeData,QUrl,QPoint
from PyQt6.QtGui import QImage,QColor,QTextCursor,QTextDocument
from PyQt6.QtWidgets import QApplication
from PyQt6.QtTest import QTest
from app import Window
from storage import Vault
from live_editor import LiveEditor

class NoteImageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def picture(self):
        image=QImage(400,200,QImage.Format.Format_ARGB32);image.fill(QColor('#6aabf5'));return image
    def images(self,editor):
        result=[];block=editor.document().firstBlock()
        while block.isValid():
            it=block.begin()
            while not it.atEnd():
                fragment=it.fragment();it+=1
                if fragment.isValid() and fragment.charFormat().isImageFormat():result.append((fragment.position(),fragment.charFormat().toImageFormat()))
            block=block.next()
        return result
    def test_clipboard_inline_save_reload_read_preview_and_resize_undo(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);v.create_folder('Chương I');a=v.create('A','Chương I');w=Window(root);w.show();w.edit(a);doc=w.documents[a];editor=doc.input
            try:
                image=self.picture();QApplication.clipboard().setImage(image);editor.setFocus();QTest.keyClick(editor,Qt.Key.Key_V,Qt.KeyboardModifier.ControlModifier)
                found=self.images(editor);self.assertEqual(len(found),1);position,fmt=found[0]
                self.assertEqual(fmt.width()/fmt.height(),2);self.assertTrue(fmt.name().startswith('data:image/png;base64,'))
                self.assertFalse((Path(root)/'_attachments').exists())
                cursor=QTextCursor(editor.document());cursor.setPosition(position);cursor.setPosition(position+1,QTextCursor.MoveMode.KeepAnchor);editor.images.show(cursor)
                editor.images.resize(240,120);source=editor.toPlainText();self.assertIn('Ảnh|240x120',source);self.assertIn('![Ảnh|',source)
                editor.undo();self.assertEqual(self.images(editor)[0][1].width(),fmt.width());editor.redo();self.assertEqual(self.images(editor)[0][1].width(),240)
                self.assertTrue(doc.save());stored=v.read(a)[0];self.assertIn('Ảnh|240x120',stored)
                reloaded=LiveEditor(editor.toPlainText(),vault_root=root,note_path=a);self.addCleanup(reloaded.close);loaded=self.images(reloaded)[0][1]
                self.assertEqual(loaded.width(),240);resource=reloaded.document().resource(QTextDocument.ResourceType.ImageResource,QUrl(loaded.name()));self.assertIsNotNone(resource)
                doc.render();self.assertEqual(len(self.images(doc.preview)),1)
                w.show_board_page();w.board.quick_preview.show_note(a);self.assertEqual(len(self.images(w.board.quick_preview.body)),1)
            finally:
                with patch('app.QMessageBox.question',return_value=QMessageBox.StandardButton.Discard):w.close()
    def test_local_file_drop_mime_dedup_and_atomic_undo(self):
        with tempfile.TemporaryDirectory() as root,tempfile.TemporaryDirectory() as external:
            v=Vault(root);a=v.create('A');e=LiveEditor('Intro',vault_root=root,note_path=a);e.show();e.moveCursor(QTextCursor.MoveOperation.End)
            try:
                image=self.picture();path=Path(external)/'ảnh có dấu.png';image.save(str(path));mime=QMimeData();mime.setUrls([QUrl.fromLocalFile(str(path)),QUrl.fromLocalFile(str(path))])
                self.assertTrue(e.canInsertFromMimeData(mime));e.insertFromMimeData(mime);self.assertEqual(len(self.images(e)),2);self.assertFalse((Path(root)/'_attachments').exists())
                e.undo();self.assertEqual(e.toPlainText(),'Intro');self.assertFalse(self.images(e));e.redo();self.assertEqual(len(self.images(e)),2);self.assertTrue(path.exists());path.unlink()
                reloaded=LiveEditor(e.toPlainText(),vault_root=root,note_path=a);self.addCleanup(reloaded.close)
                fmt=self.images(reloaded)[0][1];resource=reloaded.document().resource(QTextDocument.ResourceType.ImageResource,QUrl(fmt.name()));self.assertIsNotNone(resource);self.assertFalse(resource.isNull())
            finally:e.close()
    def test_resize_grip_and_move_note_keep_attachment(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a=v.create('A');v.create_folder('Folder');w=Window(root);w.show();w.edit(a);doc=w.documents[a];e=doc.input
            try:
                e.images.insert(self.picture());self.app.processEvents();pos,fmt=self.images(e)[0];c=QTextCursor(e.document());c.setPosition(pos);c.setPosition(pos+1,QTextCursor.MoveMode.KeepAnchor);e.images.show(c);self.app.processEvents()
                rect=e.images.rect(c,fmt);self.assertIsNotNone(e.images.at(rect.center().toPoint()));grip=e.images.grip
                before=e.toPlainText();QTest.mousePress(grip,Qt.MouseButton.LeftButton,pos=QPoint(6,6));QTest.mouseMove(grip,QPoint(56,31),30);QTest.mouseRelease(grip,Qt.MouseButton.LeftButton,pos=QPoint(56,31))
                self.assertNotEqual(e.toPlainText(),before);new=self.images(e)[0][1];self.assertAlmostEqual(new.width()/new.height(),2,delta=.02)
                e.undo();self.assertEqual(e.toPlainText(),before);e.redo();self.assertTrue(doc.save())
                from note_rename import relocate
                self.assertTrue(relocate(w,a,'Folder/A.md',doc));self.assertIn('data:image/png;base64,',doc.input.toPlainText())
                image_fmt=self.images(doc.input)[0][1];resource=doc.input.document().resource(QTextDocument.ResourceType.ImageResource,QUrl(image_fmt.name()));self.assertIsNotNone(resource)
                self.assertFalse((Path(root)/'_attachments').exists());doc.input.images.show(QTextCursor(doc.input.document()))
            finally:
                with patch('app.QMessageBox.question',return_value=QMessageBox.StandardButton.Discard):w.close()

    def test_real_file_drop_and_toolbar_chooser_delete_keeps_file(self):
        from PyQt6.QtGui import QDragEnterEvent,QDropEvent
        from PyQt6.QtCore import QPointF
        from live_editor import FormattingToolbar
        with tempfile.TemporaryDirectory() as root,tempfile.TemporaryDirectory() as external:
            v=Vault(root);a=v.create('A');path=Path(external)/'example.png';self.picture().save(str(path));editor=LiveEditor('',vault_root=root,note_path=a);editor.resize(700,500);editor.show();self.app.processEvents()
            try:
                mime=QMimeData();mime.setUrls([QUrl.fromLocalFile(str(path))]);point=QPoint(30,30)
                enter=QDragEnterEvent(point,Qt.DropAction.CopyAction,mime,Qt.MouseButton.LeftButton,Qt.KeyboardModifier.NoModifier)
                self.app.sendEvent(editor.viewport(),enter);self.assertTrue(enter.isAccepted())
                drop=QDropEvent(QPointF(point),Qt.DropAction.CopyAction,mime,Qt.MouseButton.LeftButton,Qt.KeyboardModifier.NoModifier)
                self.app.sendEvent(editor.viewport(),drop);self.assertEqual(len(self.images(editor)),1)
                toolbar=FormattingToolbar(editor);self.addCleanup(toolbar.close)
                with patch('note_images.QFileDialog.getOpenFileNames',return_value=([str(path)],'')):toolbar.buttons['▧'].click()
                self.assertEqual(len(self.images(editor)),2);pos,fmt=self.images(editor)[0];c=QTextCursor(editor.document());c.setPosition(pos);c.setPosition(pos+1,QTextCursor.MoveMode.KeepAnchor);editor.images.show(c)
                editor.images.remove();self.assertEqual(len(self.images(editor)),1);self.assertFalse((Path(root)/'_attachments').exists())
                editor.undo();self.assertEqual(len(self.images(editor)),2)
            finally:editor.close()

    def test_legacy_attachment_and_embedded_copy_to_another_vault(self):
        with tempfile.TemporaryDirectory() as root,tempfile.TemporaryDirectory() as destination:
            folder=Path(root)/'_attachments';folder.mkdir();self.picture().save(str(folder/'old.png'))
            editor=LiveEditor('![old](_attachments/old.png)',vault_root=root,note_path='A.md');self.addCleanup(editor.close)
            fmt=self.images(editor)[0][1]
            self.assertFalse(editor.document().resource(QTextDocument.ResourceType.ImageResource,QUrl(fmt.name())).isNull())
            editor.moveCursor(QTextCursor.MoveOperation.End);editor.images.insert(self.picture())
            source=editor.toPlainText();embedded=__import__('re').search(r'!\[[^\]]*\]\(<data:image/png;base64,[^>]+>\)',source)[0]
            path=Path(destination)/'B.md';path.write_text(embedded,encoding='utf-8')
            copied=LiveEditor(path.read_text(encoding='utf-8'),vault_root=destination,note_path='B.md');self.addCleanup(copied.close)
            fmt=self.images(copied)[0][1]
            self.assertFalse(copied.document().resource(QTextDocument.ResourceType.ImageResource,QUrl(fmt.name())).isNull())
            self.assertFalse((Path(destination)/'_attachments').exists())
