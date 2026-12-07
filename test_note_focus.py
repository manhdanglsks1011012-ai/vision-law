import tempfile,unittest
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QTextCursor
from PyQt6.QtWidgets import QApplication
from app import Window
from storage import Vault

class NoteFocusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def test_title_summary_and_body_restore_across_note_tabs_and_board(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a=v.create('A');b=v.create('B');w=Window(root);w.show();w.prefs.set('autosave',True)
            try:
                w.edit(a);doc=w.documents[a];self.app.processEvents();self.assertTrue(doc.input.hasFocus())
                for field in (doc.title_field,doc.summary_field,doc.input):
                    for board in (False,True):
                        with self.subTest(field=field,board=board):
                            field.setFocus();self.app.processEvents()
                            if field is doc.summary_field:field.setText('Description')
                            cursor=field.textCursor();cursor.setPosition(1 if field.document().characterCount()>1 else 0);field.setTextCursor(cursor)
                            position=cursor.position()
                            if board:w.show_board_page()
                            else:w.edit(b)
                            self.app.processEvents();w.edit(a);self.app.processEvents()
                            self.assertTrue(field.hasFocus());self.assertEqual(field.textCursor().position(),position)
                            # Repeated restores must not replace the remembered field.
                            w.show_board_page();w.edit(a);self.app.processEvents();self.assertTrue(field.hasFocus())
            finally:w.close()

    def test_edited_title_and_summary_selection_survive_tab_clicks(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a=v.create('A');b=v.create('B');w=Window(root);w.show();w.prefs.set('autosave',True)
            try:
                w.edit(a);doc=w.documents[a];w.edit(b);group=w.desk.groups[0]
                for field,text in ((doc.title_field,'New title'),(doc.summary_field,'Long description')):
                    group.left.setCurrentWidget(doc);self.app.processEvents();field.setFocus();field.setText(text);cursor=field.textCursor();cursor.setPosition(2);cursor.setPosition(6,QTextCursor.MoveMode.KeepAnchor);field.setTextCursor(cursor);self.app.processEvents()
                    group.left.setCurrentWidget(w.documents[b]);self.app.processEvents()
                    group.left.setCurrentWidget(doc);self.app.processEvents()
                    self.assertTrue(field.hasFocus());self.assertEqual(field.textCursor().selectedText(),text[2:6])
                self.assertEqual(doc.name,'New title.md')
            finally:w.close()

    def test_read_position_and_selection_survive_tabs_minimize_and_board(self):
        from PyQt6.QtTest import QTest
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a=v.create('Long A');b=v.create('Long B')
            for name in (a,b):
                _,revision=v.read(name);v.save(name,'\n\n'.join('Paragraph '+str(i)+' '+('content '*20) for i in range(160)),revision)
            w=Window(root);w.resize(1200,800);w.show();w.prefs.set('autosave',True)
            try:
                w.edit(a);doc=w.documents[a];w.edit(b);other=w.documents[b];group=w.desk.locate(doc)[0]
                for reading in (False,True):
                    group.left.setCurrentWidget(doc);doc.source_toggle.setChecked(reading);QTest.qWait(120)
                    field=doc.preview if reading else doc.input
                    field.setFocus();cursor=field.textCursor();cursor.setPosition(2);cursor.setPosition(8,QTextCursor.MoveMode.KeepAnchor);field.setTextCursor(cursor)
                    field.scroll_sync.sync();field.verticalScrollBar().setValue(field.verticalScrollBar().maximum()//2);self.app.processEvents()
                    expected=field.verticalScrollBar().value();self.assertGreater(expected,100)
                    for action in ('tab','board','minimize'):
                        if action=='tab':group.left.setCurrentWidget(other)
                        elif action=='board':w.desk.board()
                        else:w.desk.minimize(group)
                        QTest.qWait(80)
                        w.edit(a);QTest.qWait(150)
                        self.assertLessEqual(abs(field.verticalScrollBar().value()-expected),2,(reading,action,expected,field.verticalScrollBar().value()))
                        self.assertEqual((field.textCursor().position(),field.textCursor().anchor()),(8,2))
            finally:w.close()
