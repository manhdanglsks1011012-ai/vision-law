import unittest,math
from PyQt6.QtWidgets import QApplication,QTextEdit
from PyQt6.QtCore import Qt,QPointF,QPoint
from PyQt6.QtGui import QTextCursor,QWheelEvent
from PyQt6.QtTest import QTest
from live_editor import LiveEditor
from reading_view import render_markdown

class EditorScrollTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def editor(self):
        e=LiveEditor('\n\n'.join('Paragraph '+str(i)+' — '+('long text '*14) for i in range(70)));e.resize(600,320);e.show();self.app.processEvents();self.addCleanup(e.close);return e
    def test_wheel_repairs_truncated_range_and_reaches_final_paragraph(self):
        e=self.editor();bar=e.verticalScrollBar();full=bar.maximum();self.assertGreater(full,1000)
        bar.setMaximum(120);bar.setValue(120);before=e.toPlainText();cursor=e.textCursor().position();states=len(e._states)
        point=QPointF(e.viewport().rect().center());wheel=QWheelEvent(point,point,QPoint(0,-80),QPoint(0,-120),Qt.MouseButton.NoButton,Qt.KeyboardModifier.NoModifier,Qt.ScrollPhase.ScrollUpdate,False)
        QApplication.sendEvent(e.viewport(),wheel);self.assertGreater(bar.maximum(),120);self.assertGreater(bar.value(),120)
        self.assertEqual(e.toPlainText(),before);self.assertEqual(e.textCursor().position(),cursor);self.assertEqual(len(e._states),states)
        bar.setValue(bar.maximum());last=e.document().documentLayout().blockBoundingRect(e.document().lastBlock())
        self.assertLessEqual(last.bottom()-bar.value(),e.viewport().height()+2)
    def test_content_changes_and_resize_reconcile_without_jumping(self):
        e=self.editor();e.verticalScrollBar().setValue(150);old=e.verticalScrollBar().value()
        e.verticalScrollBar().setMaximum(200);e.scroll_sync.schedule();QTest.qWait(90)
        self.assertGreater(e.verticalScrollBar().maximum(),200);self.assertEqual(e.verticalScrollBar().value(),old)
        e.resize(350,230);self.app.processEvents();e.scroll_sync.sync()
        required=math.ceil(e.document().documentLayout().documentSize().height())-e.viewport().height()
        self.assertGreaterEqual(e.verticalScrollBar().maximum(),required)
    def test_reading_view_is_repaired_too(self):
        e=QTextEdit();e.setReadOnly(True);render_markdown(e,'\n\n'.join('Reading paragraph '+str(i) for i in range(100)));e.resize(500,250);e.show();self.addCleanup(e.close);self.app.processEvents()
        e.verticalScrollBar().setMaximum(100);e.scroll_sync.sync();self.assertGreater(e.verticalScrollBar().maximum(),100)
    def test_folded_content_stays_folded(self):
        from heading_folding import install
        e=self.editor();e.setPlainText('# Heading\n\n'+('\n\n'.join('Paragraph '+str(i) for i in range(100))));install(e);self.app.processEvents()
        folding=e.heading_folding;folding.toggle(e.document().firstBlock());self.app.processEvents();self.assertFalse(e.document().lastBlock().isVisible())
        before=e.verticalScrollBar().maximum();e.scroll_sync.sync();self.assertFalse(e.document().lastBlock().isVisible());self.assertLessEqual(e.verticalScrollBar().maximum(),before+2)

    def test_scrollbar_and_page_down_also_reconcile_the_range(self):
        e=self.editor();bar=e.verticalScrollBar();bar.setMaximum(120);bar.setValue(120)
        QTest.keyClick(e,Qt.Key.Key_PageDown);self.assertGreater(bar.maximum(),120)
        bar.setMaximum(120);bar.setValue(0)
        QTest.mousePress(bar,Qt.MouseButton.LeftButton,pos=bar.rect().center());self.assertGreater(bar.maximum(),120)
        QTest.mouseRelease(bar,Qt.MouseButton.LeftButton,pos=bar.rect().center())
