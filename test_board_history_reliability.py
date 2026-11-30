import copy,tempfile,unittest
from unittest.mock import patch
from PyQt6.QtCore import Qt,QPointF,QPoint,QSettings
from PyQt6.QtWidgets import QApplication
from PyQt6.QtTest import QTest
from app import Window
from storage import Vault

class BoardHistoryReliabilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.settings=tempfile.TemporaryDirectory();cls.addClassCleanup(cls.settings.cleanup)
        QSettings.setDefaultFormat(QSettings.Format.IniFormat)
        QSettings.setPath(QSettings.Format.IniFormat,QSettings.Scope.UserScope,cls.settings.name)
        cls.app=QApplication.instance() or QApplication([])
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();v=Vault(self.temp.name);self.a=v.create('A');self.n2=v.create('B');self.w=Window(self.temp.name);self.w.prefs.set('autosave',True);self.w.show();self.w.activateWindow();self.app.processEvents();self.b=self.w.board;self.h=self.b.history;self.h.commit()
    def tearDown(self):self.w.close();self.temp.cleanup()
    def test_undo_keeps_card_objects_and_open_unsaved_document(self):
        card=self.b.cards[self.a];before=QPointF(card.pos());self.w.edit(self.a);doc=self.w.documents[self.a];doc.input.insertPlainText('UNSAVED DRAFT');doc.autosave_timer.stop();cursor=doc.input.textCursor().position();self.w.show_board_page()
        card.setPos(before+QPointF(200,100));self.w.save_layout();self.h.commit()
        with patch.object(self.w,'close_documents') as close,patch.object(self.b.scene(),'clear') as clear:
            self.assertTrue(self.h.step(-1));close.assert_not_called();clear.assert_not_called()
        self.assertIs(self.b.cards[self.a],card);self.assertEqual(card.pos(),before);self.assertIs(self.w.documents[self.a],doc);self.assertIn('UNSAVED DRAFT',doc.input.toPlainText());self.assertEqual(doc.input.textCursor().position(),cursor)
        self.assertTrue(self.h.step(1));self.assertIs(self.b.cards[self.a],card)
    def test_empty_metadata_and_pixel_rounding_do_not_destroy_redo(self):
        before=QPointF(self.b.cards[self.a].pos());self.b.cards[self.a].setPos(before+QPointF(200,100));self.h.commit();self.h.step(-1)
        state_count=len(self.h.entries[self.h.key][0]);data=self.w.boards.get(self.w.active_board)
        for key in ('ports','edge_styles','regions','branch_links'):data.setdefault(key,{} if key in ('ports','edge_styles') else [])
        self.b.horizontalScrollBar().setValue(self.b.horizontalScrollBar().value()+1);self.h.commit()
        self.assertEqual(len(self.h.entries[self.h.key][0]),state_count);self.assertTrue(self.h.step(1));self.assertEqual(self.b.cards[self.a].pos(),before+QPointF(200,100))
    def test_save_failure_keeps_model_scene_and_history_index(self):
        self.b.cards[self.a].setPos(333,222);self.h.commit();before=copy.deepcopy(self.w.boards.get(self.w.active_board));index=self.h.entries[self.h.key][1];card=self.b.cards[self.a]
        with patch.object(self.w.boards,'save',side_effect=OSError('test disk failure')):self.assertFalse(self.h.step(-1))
        self.assertEqual(self.w.boards.get(self.w.active_board),before);self.assertEqual(self.h.entries[self.h.key][1],index);self.assertIs(self.b.cards[self.a],card);self.assertEqual(card.pos(),QPointF(333,222));self.assertFalse(self.h.restoring)
        self.assertTrue(self.h.step(-1));self.assertTrue(self.h.step(1))
    def test_tier_popup_and_shift_redo_receive_shortcuts(self):
        before=QPointF(self.b.cards[self.a].pos());self.b.cards[self.a].setPos(before+QPointF(200,100));self.h.commit()
        combo=self.w.tier_filter_combo;combo.showPopup();self.app.processEvents()
        QTest.keyClick(combo.view(),Qt.Key.Key_Z,Qt.KeyboardModifier.ControlModifier);self.assertEqual(self.b.cards[self.a].pos(),before)
        QTest.keyClick(self.b,Qt.Key.Key_Z,Qt.KeyboardModifier.ControlModifier|Qt.KeyboardModifier.ShiftModifier);self.assertEqual(self.b.cards[self.a].pos(),before+QPointF(200,100))
    def test_long_mixed_sequence_restores_every_committed_state(self):
        # All states remain within the documented 100-state session limit.
        states=[self.h.snapshot()]
        for i in range(36):
            if i%4==0:self.b.cards[self.a].setPos(100+i*50,100+i*20)
            elif i%4==1:self.b.set_zoom(.35+(i%9)*.05)
            elif i%4==2:self.b.set_style(self.a,tier=i%10+1)
            elif (self.a,self.n2) in self.w.connections:self.w.remove_connection((self.a,self.n2))
            else:self.w.add_connection(self.a,self.n2,'right','left')
            self.h.commit();self.b.regions.toggle(i%2==0);self.b.tiers.set(i%3);self.b.regions.set_level_filter(i%5+1);self.w.layout_timer.timeout.emit();self.h.tim.timeout.emit()
            current=self.h.snapshot()
            if not self.h.equivalent(current,states[-1]):states.append(current)
        for expected in reversed(states[:-1]):
            self.assertTrue(self.h.step(-1));self.app.processEvents();self.assertTrue(self.h.equivalent(self.h.snapshot(),expected),str({'keys':[k for k in set(self.h.snapshot()['data'])|set(expected['data']) if self.h.snapshot()['data'].get(k)!=expected['data'].get(k)],'actual_view':self.h.snapshot()['data']['view'],'expected_view':expected['data']['view'],'index':self.h.entries[self.h.key][1],'expected_states':len(states),'actual_states':len(self.h.entries[self.h.key][0])}));self.w.layout_timer.timeout.emit();self.h.tim.timeout.emit()
        for expected in states[1:]:
            self.assertTrue(self.h.step(1));self.app.processEvents();self.assertTrue(self.h.equivalent(self.h.snapshot(),expected));self.h.tim.timeout.emit()

    def test_drag_after_undo_and_redo_still_records_one_complete_move(self):
        card=self.b.cards[self.a];original=QPointF(card.pos())
        card.setPos(original+QPointF(180,100));self.w.save_layout();self.h.commit()
        self.h.step(-1);self.h.step(1);self.w.fit();self.h.commit()
        before=QPointF(card.pos());start=self.b.mapFromScene(before+QPointF(100,60));end=start+QPoint(50,30)
        QTest.mousePress(self.b.viewport(),Qt.MouseButton.LeftButton,pos=start)
        QTest.mouseMove(self.b.viewport(),end,30)
        self.assertTrue(self.h.dragging())
        QTest.keyClick(self.b,Qt.Key.Key_Z,Qt.KeyboardModifier.ControlModifier)
        QTest.mouseRelease(self.b.viewport(),Qt.MouseButton.LeftButton,pos=end)
        after=QPointF(card.pos());self.assertNotEqual(before,after)
        QTest.keyClick(self.b,Qt.Key.Key_Z,Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(card.pos(),before)
        QTest.keyClick(self.b,Qt.Key.Key_Y,Qt.KeyboardModifier.ControlModifier)
        self.assertLess((card.pos()-after).manhattanLength(),.0002)

    def test_remove_card_undo_redo_keeps_other_cards_and_note_file(self):
        kept=self.b.cards[self.a];self.w.add_connection(self.a,self.n2);self.h.commit()
        self.w.remove_from_board(self.n2);self.h.commit()
        self.assertNotIn(self.n2,self.b.cards)
        self.assertTrue(self.h.step(-1));self.assertIn(self.n2,self.b.cards)
        self.assertEqual(self.w.connections,[(self.a,self.n2)])
        self.assertIs(self.b.cards[self.a],kept)
        self.assertTrue(self.h.step(1));self.assertNotIn(self.n2,self.b.cards)
        self.assertEqual(self.w.connections,[])
        self.assertTrue((self.w.vault.root/self.n2).exists())
    def test_release_outside_board_does_not_lock_undo_forever(self):
        before=QPointF(self.b.cards[self.a].pos());card=self.b.cards[self.a]
        self.w.fit();self.h.commit();start=self.b.mapFromScene(card.pos()+QPointF(100,60));end=start+QPoint(60,30)
        QTest.mousePress(self.b.viewport(),Qt.MouseButton.LeftButton,pos=start)
        QTest.mouseMove(self.b.viewport(),end,30)
        self.assertTrue(self.h.dragging())
        # Mouse release delivered to another surface after a lost mouse grab.
        QTest.mouseRelease(self.w.regions_button,Qt.MouseButton.LeftButton)
        self.assertFalse(QApplication.mouseButtons()&Qt.MouseButton.LeftButton)
        self.assertFalse(self.h.dragging())
        QTest.keyClick(self.b,Qt.Key.Key_Z,Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(card.pos(),before)
    def test_visible_note_window_does_not_disable_focused_board_shortcuts(self):
        card=self.b.cards[self.a];before=QPointF(card.pos());card.setPos(before+QPointF(180,100));self.w.save_layout();self.h.commit()
        self.w.edit(self.a);self.assertTrue(self.w.desk.area.isVisible())
        self.w.zoom_display.setFocus();QTest.keyClick(self.w.zoom_display,Qt.Key.Key_Z,Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(card.pos(),before)

    def test_interrupted_group_drag_recovers_without_restart(self):
        from PyQt6.QtCore import QRectF
        self.b.cards[self.a].setPos(0,0);self.b.cards[self.n2].setPos(500,0);self.w.save_layout();self.w.fit();self.h.commit()
        before={n:QPointF(c.pos()) for n,c in self.b.cards.items()}
        self.b.regions.select(QRectF(-30,-30,820,220))
        start=self.b.mapFromScene(QPointF(360,160));end=start+QPoint(70,30)
        QTest.mousePress(self.b.viewport(),Qt.MouseButton.LeftButton,pos=start);QTest.mouseMove(self.b.viewport(),end,30)
        self.assertTrue(self.h.dragging());QTest.mouseRelease(self.w.zoom_display,Qt.MouseButton.LeftButton)
        QTest.keyClick(self.b,Qt.Key.Key_Z,Qt.KeyboardModifier.ControlModifier)
        self.assertEqual({n:c.pos() for n,c in self.b.cards.items()},before)
        self.assertIsNone(self.b.regions.moving)
    def test_interrupted_region_resize_recovers_without_restart(self):
        region={'id':'r','name':'Region','color':'#86bc83','rect':[-100,-100,800,600]}
        self.w.boards.get(self.w.active_board)['regions']=[region];self.w.boards.save();self.h.commit()
        self.b.regions.begin_frame_edit('r');self.app.processEvents();editor=self.b.regions.frame_editor
        start=editor.handles()['se'].toPoint();QTest.mousePress(editor,Qt.MouseButton.LeftButton,pos=start);QTest.mouseMove(editor,start+QPoint(40,30),30)
        self.assertTrue(self.h.dragging());QTest.mouseRelease(self.w.zoom_display,Qt.MouseButton.LeftButton)
        QTest.keyClick(editor,Qt.Key.Key_Z,Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(self.w.boards.get(self.w.active_board)['regions'][0]['rect'],[-100,-100,800,600])
    def test_rename_then_delete_connection_can_undo_without_restart(self):
        from note_rename import relocate
        self.w.add_connection(self.a,self.n2,'right','left');self.h.commit()
        self.assertTrue(relocate(self.w,self.a,'Renamed.md'))
        self.assertIsNotNone(self.h.key)
        self.w.remove_connection(('Renamed.md',self.n2))
        QTest.keyClick(self.b,Qt.Key.Key_Z,Qt.KeyboardModifier.ControlModifier)
        self.assertIn(('Renamed.md',self.n2),self.w.connections)
        QTest.keyClick(self.b,Qt.Key.Key_Y,Qt.KeyboardModifier.ControlModifier)
        self.assertNotIn(('Renamed.md',self.n2),self.w.connections)
    def test_quick_create_delete_connection_are_separate_undo_steps(self):
        self.w.add_connection(self.a,self.n2,'right','left')
        self.w.remove_connection((self.a,self.n2))
        QTest.keyClick(self.b,Qt.Key.Key_Z,Qt.KeyboardModifier.ControlModifier)
        self.assertIn((self.a,self.n2),self.w.connections)
        QTest.keyClick(self.b,Qt.Key.Key_Z,Qt.KeyboardModifier.ControlModifier)
        self.assertNotIn((self.a,self.n2),self.w.connections)
    def test_editor_title_rename_then_unlink_restores_pipe_metadata_and_branches(self):
        from branch_graph import edge_endpoint,note_endpoint
        c=self.w.vault.create('C');self.w.reload();self.h=self.b.history;self.w.add_to_board([c])
        self.w.add_connection(self.a,self.n2,'bottom','top')
        self.b.junctions.commit(edge_endpoint((self.a,self.n2)),note_endpoint(c,'left'))
        data=self.w.boards.get(self.w.active_board)
        data.setdefault('edge_styles',{})[self.a+'\n'+self.n2]={'label':'private note','show_note':True,'route_gap':128}
        self.w.boards.save();self.h.commit()
        self.w.edit(self.a);doc=self.w.documents[self.a];doc.title_field.setText('Changed');self.assertTrue(doc.save());self.w.show_board_page()
        self.w.remove_connection(('Changed.md',self.n2))
        self.assertEqual(data.get('branch_links',[]),[])
        QTest.keyClick(self.b,Qt.Key.Key_Z,Qt.KeyboardModifier.ControlModifier)
        self.assertIn(('Changed.md',self.n2),self.w.connections)
        self.assertEqual(data['ports']['Changed.md\n'+self.n2],{'source':'bottom','target':'top'})
        self.assertEqual(data['edge_styles']['Changed.md\n'+self.n2]['label'],'private note')
        self.assertEqual(len(data['branch_links']),1)
        self.assertIn('[[B]]',self.w.vault.read('Changed.md')[0])
        branch=data['branch_links'][0]['id'];self.b.junctions.remove(branch)
        QTest.keyClick(self.b,Qt.Key.Key_Z,Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(data['branch_links'][0]['id'],branch)
