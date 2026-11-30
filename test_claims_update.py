"""Integration checks for the accepted 1–16 development changes."""
import json,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from PyQt6.QtCore import Qt,QSettings,QPointF
from PyQt6.QtGui import QTextCursor,QTextLength,QTextCharFormat
from PyQt6.QtWidgets import QApplication,QMessageBox
from PyQt6.QtTest import QTest
from app import Window,Card
from storage import Vault
from boards import Boards
from card_visuals import COLORS,with_details
from portable_refs import note_reference,read_manifest,strip_references
from live_editor import LiveEditor,RAW

class ClaimIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.settings=tempfile.TemporaryDirectory();cls.addClassCleanup(cls.settings.cleanup)
        QSettings.setDefaultFormat(QSettings.Format.IniFormat);QSettings.setPath(QSettings.Format.IniFormat,QSettings.Scope.UserScope,cls.settings.name)
        cls.app=QApplication.instance() or QApplication([])
    def window(self,root):
        w=Window(root);w.prefs.set('autosave',True);w.show();self.app.processEvents()
        def cleanup():
            if not Path(root).exists():
                w.prefs.set('autosave',False);w.vault=None;w.boards=None
            with patch('app.QMessageBox.question',return_value=QMessageBox.StandardButton.Discard):w.close()
        self.addCleanup(cleanup);return w

    def test_test_profile_never_opens_original_and_copies_once(self):
        from test_profile import isolated_vault
        with tempfile.TemporaryDirectory() as d:
            source=Path(d)/'real';source.mkdir();(source/'A.md').write_text('Original')
            base=Path(d)/'testing'
            with patch.dict(os.environ,{'VISION_LAW_TEST_ROOT':str(base)}):
                copied=isolated_vault(source);v=Vault(copied);text,rev=v.read('A.md');v.save('A.md','Test only',rev)
                self.assertEqual((source/'A.md').read_text(),'Original')
                self.assertEqual(isolated_vault(source),copied)
                self.assertEqual((copied/'A.md').read_text(),'Test only')
                prefs=__import__('preferences').Preferences();self.assertTrue(Path(prefs.store.fileName()).is_relative_to(base))
                w=Window(source)
                try:self.assertEqual(w.vault.root,copied)
                finally:w.close()

    def test_card_preview_current_title_tier_and_target_pipe(self):
        with tempfile.TemporaryDirectory() as d:
            v=Vault(d);a=v.create('Old');b=v.create('B');w=self.window(d);w.add_connection(a,b)
            text,rev=v.read(a);v.save(a,with_details('Nội dung\n\n'+'Dài\n'*80,'Tên mới đầy đủ','Mô tả mới'),rev)
            card=w.board.cards[a];card.reload_text();self.assertIn('Tên mới đầy đủ',card.toolTip());self.assertNotIn('Old.md',card.toolTip())
            w.board.centerOn(card);QTest.mouseClick(w.board.viewport(),Qt.MouseButton.LeftButton,pos=w.board.mapFromScene(card.mapToScene(QPointF(100,60))));self.app.processEvents();preview=w.board.quick_preview
            self.assertTrue(preview.isVisible());self.assertEqual(preview.title.text(),'Tên mới đầy đủ');self.assertIn('Nội dung',preview.body.toPlainText())
            self.assertGreater(preview.body.verticalScrollBar().maximum(),0)
            for i,color in enumerate(COLORS):
                w.board.set_style(b,color=color);self.assertEqual(w.boards.get(w.active_board)['styles'][b]['tier'],i+1);self.assertEqual(w.board.edges[0].color.name(),color)
                w.board.set_style(b,tier=10-i);self.assertEqual(w.board.edges[0].color.name(),COLORS[9-i])
            w.close()

    def test_one_way_provenance_delete_preserves_other_board_and_manual(self):
        with tempfile.TemporaryDirectory() as d:
            v=Vault(d);a=v.create('A');b=v.create('B');store=Boards(v);identity=store.data['active'];first=store.get(identity)
            note_reference(v,a,b,['Giải thích']);store._reference_signature=None;store.save();self.assertEqual(first['edges'],[])
            store.connect(identity,a,b);second=store.make('Second',{a:[0,0],b:[300,0]});second['edges']=[[a,b]];store.data['boards'].append(second);store.save()
            first['edges']=[];store.save();self.assertIn('[[B]]',v.read(a)[0]);self.assertIn(second['id'],read_manifest(v.read(a)[0])[b])
            second['edges']=[];store.save();self.assertIn('[[B]]',v.read(a)[0]);self.assertEqual(set(read_manifest(v.read(a)[0])[b]),{'note:manual'})
            note_reference(v,a,b,remove=True);self.assertNotIn('[[B]]',v.read(a)[0])
            store.connect(identity,a,b);self.assertIn('[[B]]',v.read(a)[0]);first['edges']=[];store.save();self.assertNotIn('[[B]]',v.read(a)[0])

    def test_left_incoming_right_outgoing_and_note_only_add(self):
        with tempfile.TemporaryDirectory() as d:
            v=Vault(d);a=v.create('A');b=v.create('B');c=v.create('C');w=self.window(d);w.add_connection(a,b);w.add_connection(b,c);w.edit(b);doc=w.documents[b]
            self.assertIs(doc.split.widget(0),doc.panels['in'][0]);self.assertIs(doc.split.widget(2),doc.panels['out'][0])
            doc.add_relation('out','example',a);self.assertNotIn((b,a),w.connections);self.assertIn('[[A]]',v.read(b)[0])
            record={'pair':(b,a)};doc.import_relation(record);self.assertIn((b,a),w.connections)
            w.close()

    def test_untitled_at_zoom_sort_filter_autosave_and_window_buttons(self):
        with tempfile.TemporaryDirectory() as d:
            v=Vault(d);a=v.create('A');w=self.window(d)
            one=w.create_at(QPointF(450,320));two=w.create_at(QPointF(750,320));self.assertEqual(one,'Chưa đặt tên.md');self.assertEqual(two,'Chưa đặt tên 1.md')
            self.assertEqual(w.board.cards[one].pos(),QPointF(450,320))
            doc=w.documents[two];doc.title_field.setText('Tự lưu tiêu đề');doc.input.setPlainText('Nội dung được tự lưu');QTest.qWait(2200)
            two=doc.name
            self.assertIn('Nội dung được tự lưu',v.read(two)[0]);self.assertIn('Tự lưu tiêu đề',v.read(two)[0])
            w.type_filter.setCurrentIndex(2);self.assertTrue(w.tree_items[one].isHidden());self.assertFalse(w.board_tree_items[w.active_board].isHidden())
            w.type_filter.setCurrentIndex(1);self.assertFalse(w.tree_items[one].isHidden());self.assertTrue(w.board_tree_items[w.active_board].isHidden())
            w.list.set_sort('name-desc');names=[w.list.topLevelItem(i).text(0) for i in range(w.list.topLevelItemCount())];self.assertEqual(names,sorted(names,key=str.casefold,reverse=True))
            group,tabs=w.desk.locate(doc);tips=[b.toolTip() for b in group.findChildren(__import__('PyQt6.QtWidgets',fromlist=['QPushButton']).QPushButton)]
            self.assertIn('Thu nhỏ',tips);self.assertIn('Đóng cửa sổ ghi chú',tips);self.assertIsNotNone(tabs.tabBar().plus)
            w.close()

    def test_ctrl_snap_axes_and_rewire_preserves_relation(self):
        with tempfile.TemporaryDirectory() as d:
            v=Vault(d);a=v.create('A');b=v.create('B');w=self.window(d);card=w.board.cards[b]
            w.board.cards[a].setPos(0,0);card.setPos(500,300)
            snapped=w.board.snap_position(card,QPointF(.5,303),True);self.assertEqual(snapped.x(),0);self.assertEqual(snapped.y(),303)
            snapped=w.board.snap_position(card,QPointF(500,.5),True);self.assertEqual(snapped.y(),0)
            free=w.board.snap_position(card,QPointF(30,30));self.assertEqual(free,QPointF(30,30))
            w.add_connection(a,b,'right','left');old=v.read(a)[0];w.board.begin_rewire((a,b),'target');self.assertTrue(w.board.finish_rewire((b,'bottom')))
            self.assertEqual(v.read(a)[0],old);self.assertEqual(w.boards.get(w.active_board)['ports'][a+'\n'+b]['target'],'bottom')
            w.close()

    def test_visual_markdown_reveal_without_dirty_and_table_resize_roundtrip(self):
        source='**Tiêu đề**\n\n1\\. Mục đầu\n\n| A | B |\n|---|---|\n| x | y |'
        editor=LiveEditor(source);editor.resize(650,440);editor.show();self.addCleanup(editor.close)
        self.assertNotIn('**',editor.visibleText());self.assertIn('1. Mục đầu',editor.visibleText());self.assertEqual(len(editor.tables()),1)
        editor.setFocus();editor.moveCursor(QTextCursor.MoveOperation.Start);QTest.qWait(60)
        self.assertIn('**Tiêu đề**',editor.visibleText());self.assertEqual(editor.toPlainText(),source)
        editor.moveCursor(QTextCursor.MoveOperation.End);QTest.qWait(60);self.assertNotIn('**Tiêu đề**',editor.visibleText());self.assertEqual(editor.toPlainText(),source)
        table=editor.tables()[0];editor.set_table_widths(table,[70,30]);text=editor.toPlainText();reloaded=LiveEditor(text);self.addCleanup(reloaded.close)
        self.assertEqual([c.rawValue() for c in reloaded.tables()[0].format().columnWidthConstraints()],[70,30])
        self.assertIn('x',reloaded.visibleText());reloaded.setTextCursor(reloaded.tables()[0].cellAt(1,1).firstCursorPosition());reloaded.insertPlainText('Changed')
        text=reloaded.toPlainText();again=LiveEditor(text);self.addCleanup(again.close);self.assertIn('Changed',again.visibleText());self.assertEqual(again.tables()[0].columns(),2)
        reloaded.undo();self.assertNotIn('Changed',reloaded.visibleText());reloaded.redo();self.assertIn('Changed',reloaded.visibleText())

    def test_toolbar_and_context_commands_preserve_selection(self):
        editor=LiveEditor('Nội dung');editor.selectAll();editor.wrap('==');self.assertIn('==Nội dung==',editor.toPlainText())
        menu=editor.contextMenu();self.assertEqual([a.text() for a in menu.actions()][:3],['Định dạng','Đoạn văn','Chèn'])
        self.assertIn('Dán dưới dạng văn bản thuần',[a.text() for a in menu.actions()])
        editor.setPlainText('');table=editor.insert_table(2,3);self.assertEqual(table.columns(),3);editor.table_operation('column-add');self.assertEqual(table.columns(),4)
        editor.table_operation('row-add');self.assertEqual(table.rows(),3);editor.close()

    def test_table_drag_resizes_columns_and_preserves_markdown(self):
        from PyQt6.QtCore import QPoint
        editor=LiveEditor('| A | B |\n|---|---|\n| x | y |');editor.resize(800,420);editor.show();self.addCleanup(editor.close);self.app.processEvents()
        table=editor.tables()[0];rect=editor.document().documentLayout().frameBoundingRect(table)
        point=QPoint(round(rect.left()+rect.width()/2),round(rect.center().y()))
        self.assertIsNotNone(editor._table_boundary(point))
        QTest.mousePress(editor.viewport(),Qt.MouseButton.LeftButton,pos=point);QTest.mouseMove(editor.viewport(),point+QPoint(50,0));QTest.mouseRelease(editor.viewport(),Qt.MouseButton.LeftButton,pos=point+QPoint(50,0))
        widths=[c.rawValue() for c in table.format().columnWidthConstraints()];self.assertGreater(widths[0],50);self.assertAlmostEqual(sum(widths),100,places=3)
        again=LiveEditor(editor.toPlainText());self.addCleanup(again.close);self.assertIn('x',again.visibleText());self.assertEqual(again.tables()[0].rows(),2)

    def test_entered_markdown_and_numbered_list_start_survive_editing(self):
        editor=LiveEditor('');self.addCleanup(editor.close);editor.insertPlainText('**Gõ trực tiếp**');editor.insertPlainText('\nDòng sau');editor.refresh_cursor_blocks()
        self.assertNotIn('**Gõ trực tiếp**',editor.visibleText());self.assertIn('**Gõ trực tiếp**',editor.toPlainText())
        editor.setPlainText('5. Mục năm\n6. Mục sáu');editor.moveCursor(QTextCursor.MoveOperation.End);editor.insertPlainText('!');self.assertIn('5. Mục năm',editor.toPlainText());self.assertIn('6. Mục sáu!',editor.toPlainText())

    def test_code_wikilinks_are_literal_and_other_references_stay_hidden(self):
        editor=LiveEditor('```text\n[[literal]]\n```\n\n[[real]]');self.addCleanup(editor.close)
        self.assertIn('[[literal]]',editor.visibleText());self.assertNotIn('[[real]]',editor.visibleText())
        editor.moveCursor(QTextCursor.MoveOperation.End);editor.insertPlainText('Bổ sung')
        source=editor.toPlainText();self.assertIn('```text\n[[literal]]\n```',source);self.assertIn('[[real]]',source)
