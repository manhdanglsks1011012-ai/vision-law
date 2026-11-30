import unittest
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QTextCursor,QTextFormat
from PyQt6.QtTest import QTest,QSignalSpy
from PyQt6.QtWidgets import QApplication,QTextBrowser
from live_editor import LiveEditor
from reading_view import render_markdown
from heading_folding import heading_level,base_size,style_headings

class HeadingFoldingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def editor(self,text):
        e=LiveEditor(text);e.resize(700,440);e.show();self.app.processEvents();self.addCleanup(e.close);return e
    def test_headings_have_equal_size_at_120_percent_and_scale_with_body(self):
        e=self.editor('\n\n'.join('#'*i+' Title '+str(i) for i in range(1,7)))
        def check():
            sizes=[];b=e.document().firstBlock()
            while b.isValid():
                if heading_level(b):
                    sizes.append(b.begin().fragment().charFormat().fontPointSize())
                    self.assertFalse(b.begin().fragment().charFormat().property(QTextFormat.Property.FontSizeAdjustment))
                b=b.next()
            self.assertEqual(len(sizes),6)
            for size in sizes:self.assertAlmostEqual(size,base_size(e)*1.2,places=2)
        check();e.setStyleSheet('font-size:20px');style_headings(e);check()
    def test_nested_arrow_retains_child_folds_ellipsis_expands_everything(self):
        source='# Parent\n\nintro\n\n## Child\n\ninside\n\n# Next\n\nafter';e=self.editor(source);f=e.heading_folding
        parent=e.document().find('Parent').block();child=e.document().find('Child').block();inside=e.document().find('inside').block();next_heading=e.document().find('Next').block()
        spy=QSignalSpy(e.textChanged);modified=e.document().isModified()
        f.toggle(child);self.assertFalse(inside.isVisible());f.toggle(parent);self.assertFalse(child.isVisible());self.assertTrue(next_heading.isVisible())
        f.toggle(parent);self.assertTrue(child.isVisible());self.assertFalse(inside.isVisible())
        f.toggle(parent);self.app.processEvents();self.assertTrue(any(all_children for _,_,all_children in f.hits))
        rect,_,_=next(hit for hit in f.hits if hit[1]==parent and hit[2]);QTest.mouseClick(e.viewport(),Qt.MouseButton.LeftButton,pos=rect.center().toPoint())
        self.assertTrue(child.isVisible());self.assertTrue(inside.isVisible());self.assertFalse(f.collapsed)
        self.assertEqual(e.toPlainText(),source);self.assertEqual(e.document().isModified(),modified);self.assertEqual(len(spy),0)
    def test_read_mode_folds_without_changing_content(self):
        view=QTextBrowser();view.resize(650,400);view.show();self.addCleanup(view.close);render_markdown(view,'# Main\n\nText\n\n## Sub\n\nMore')
        f=view.heading_folding;parent=view.document().firstBlock();f.toggle(parent)
        self.assertFalse(view.document().find('More').block().isVisible());self.assertIn('More',view.toPlainText());f.toggle(parent,True);self.assertTrue(view.document().find('More').block().isVisible())
    def test_folded_body_survives_edit_and_undo(self):
        source='# Title\n\nHidden content\n\n# Next';e=self.editor(source);e.heading_folding.toggle(e.document().firstBlock());e.moveCursor(QTextCursor.MoveOperation.End);e.insertPlainText('!')
        self.assertIn('Hidden content',e.toPlainText());e.undo();self.assertEqual(e.toPlainText(),source)

    def test_folding_hides_and_restores_table_grid_without_editing_markdown(self):
        source='# Parent\n\n| A | B |\n|---|---|\n| x | y |\n\n# Next'
        e=self.editor(source);f=e.heading_folding;table=e.tables()[0];border=table.format().border();padding=table.format().cellPadding();spy=QSignalSpy(e.textChanged)
        f.toggle(e.document().firstBlock());self.assertEqual(table.format().border(),0);self.assertEqual(table.format().cellPadding(),0);self.assertEqual(e.toPlainText(),source)
        f.toggle(e.document().firstBlock(),True);self.assertEqual(table.format().border(),border);self.assertEqual(table.format().cellPadding(),padding);self.assertEqual(len(spy),0)
