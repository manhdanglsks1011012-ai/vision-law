import unittest
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt,QMimeData
from PyQt6.QtGui import QTextCursor,QInputMethodEvent
from PyQt6.QtTest import QTest,QSignalSpy
from live_editor import LiveEditor

class EditorUndoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def editor(self,text=''):
        e=LiveEditor(text);self.addCleanup(e.close);return e
    def test_typing_formatting_and_typing_are_distinct_even_when_fast(self):
        e=self.editor();QTest.keyClicks(e,'hello');typed=e.toPlainText()
        e.selectAll();e.wrap('**');formatted=e.toPlainText();e.moveCursor(QTextCursor.MoveOperation.End)
        QTest.keyClicks(e,'!');finished=e.toPlainText()
        e.undo();self.assertEqual(e.toPlainText(),formatted)
        e.undo();self.assertEqual(e.toPlainText(),typed)
        e.undo();self.assertEqual(e.toPlainText(),'')
        for expected in (typed,formatted,finished):e.redo();self.assertEqual(e.toPlainText(),expected)
    def test_selection_replacement_restores_selection_and_redo_cursor(self):
        e=self.editor('abcdef');c=e.textCursor();c.setPosition(1);c.setPosition(4,QTextCursor.MoveMode.KeepAnchor);e.setTextCursor(c)
        QTest.keyClicks(e,'X');after=e.toPlainText();pos=e.textCursor().position()
        e.undo();self.assertEqual(e.toPlainText(),'abcdef');self.assertEqual(e.textCursor().selectedText(),'bcd')
        e.redo();self.assertEqual(e.toPlainText(),after);self.assertEqual(e.textCursor().position(),pos)
    def test_paste_is_atomic_and_does_not_merge_with_typing(self):
        e=self.editor();QTest.keyClicks(e,'before');before=e.toPlainText()
        mime=QMimeData();mime.setText('First\n\n**Second**');e.insertFromMimeData(mime);after=e.toPlainText()
        e.undo();self.assertEqual(e.toPlainText(),before);e.redo();self.assertEqual(e.toPlainText(),after)
    def test_table_creation_and_column_change_are_single_steps(self):
        e=self.editor('Intro');e.moveCursor(QTextCursor.MoveOperation.End);before=e.toPlainText()
        e.insert_table(2,2);created=e.toPlainText();e.table_operation('column-add');expanded=e.toPlainText()
        e.undo();self.assertEqual(e.toPlainText(),created);self.assertEqual(e.tables()[0].columns(),2)
        e.undo();self.assertEqual(e.toPlainText(),before);self.assertFalse(e.tables())
        for text in (created,expanded):e.redo();self.assertEqual(e.toPlainText(),text)
        self.assertEqual(e.tables()[0].columns(),3)
    def test_move_cursor_starts_new_step_and_new_edit_discards_redo(self):
        e=self.editor();QTest.keyClicks(e,'abc');e.moveCursor(QTextCursor.MoveOperation.Start);QTest.keyClicks(e,'X')
        e.undo();self.assertEqual(e.toPlainText(),'abc');QTest.keyClicks(e,'Y');changed=e.toPlainText();e.redo();self.assertEqual(e.toPlainText(),changed)
    def test_undo_emits_only_completed_change_and_retains_literal_view(self):
        e=self.editor();e.show();e.setFocus();QTest.keyClicks(e,'[abc]');QTest.qWait(50)
        e.insertPlainText(' more');spy=QSignalSpy(e.textChanged)
        e.undo();self.assertEqual(len(spy),1);self.assertEqual(e.visibleText(),'[abc]');self.assertEqual(e.textCursor().position(),5)
        e.redo();self.assertEqual(e.visibleText(),'[abc] more');self.assertEqual(e.textCursor().position(),10)
    def test_ime_commit_is_separate_from_previous_typing(self):
        e=self.editor();QTest.keyClicks(e,'abc');before=e.toPlainText()
        event=QInputMethodEvent();event.setCommitString(' luật');QApplication.sendEvent(e,event)
        after=e.toPlainText();e.undo();self.assertEqual(e.toPlainText(),before);e.redo();self.assertEqual(e.toPlainText(),after)
