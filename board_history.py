"""Bounded, session-only snapshots of a visual board and its camera."""
from copy import deepcopy
from PyQt6.QtCore import QTimer,QPointF,Qt
from PyQt6.QtWidgets import QApplication
import logging
PRESENTATION=('view_only','show_regions','region_level_filter','visible_tier','visible_tiers')

class BoardHistory:
    def __init__(self,board):
        self.board=board;self.tim=QTimer(board);self.tim.setSingleShot(True);self.tim.setInterval(700)
        self.tim.timeout.connect(self.commit);self.entries={};self.restoring=False;self.key=None
    def snapshot(self):
        window=self.board.window
        if not window.boards or not window.active_board:return None
        data=deepcopy(window.boards.get(window.active_board))
        for field in PRESENTATION:data.pop(field,None)
        for field in ('ports','edge_styles','edge_categories','branch_links','regions','hidden_references','styles','dossiers'):
            if data.get(field) in ({},[]):data.pop(field,None)
        # A drag may not yet have reached the debounced disk save.
        positions=data['positions']
        for name,card in self.board.cards.items():positions[name]=[round(card.x(),4),round(card.y(),4)]
        center=self.board.mapToScene(self.board.viewport().rect().center())
        scale=round(self.board.transform().m11(),7);position=[round(center.x(),3),round(center.y(),3)]
        data['view']={'scale':scale,'center':position}
        return {'data':data,'scale':scale,'center':position}
    def activate(self):
        self.tim.stop()
        window=self.board.window
        self.key=(str(window.vault.root),window.active_board) if window.vault and window.active_board else None
        if self.key:
            snapshot=self.snapshot()
            if self.key not in self.entries:self.entries[self.key]=([snapshot],0)
            else:
                states,index=self.entries[self.key]
                # Opening a board is not an undoable edit.
                states[index]=snapshot
    def changed(self):
        if not self.restoring and self.key:self.tim.start()
    def dragging(self):
        item=self.board.scene().mouseGrabberItem()
        regions=getattr(self.board,'regions',None)
        editor=getattr(regions,'frame_editor',None)
        active=(item is not None and getattr(item,'_dragging',False)) or (regions is not None and regions.moving is not None) or (editor is not None and editor.drag is not None)
        if not active:return False
        if QApplication.mouseButtons()&Qt.MouseButton.LeftButton:return True
        # Release can be delivered outside this view (focus loss, popup or an
        # interrupted mouse grab). Stale gesture flags must not lock history
        # for the remainder of the session. Keep the last displayed geometry.
        if item is not None and getattr(item,'_dragging',False):
            item._dragging=False;item._snap_ctrl=False;item.ungrabMouse()
        if regions is not None and regions.moving is not None:
            regions.moving=None;regions.move_started=False
        if editor is not None and editor.drag is not None:editor.drag=None
        self.board.guides=[];self.board.viewport().update()
        logging.getLogger(__name__).info('Recovered interrupted board drag with no mouse button held')
        return False
    def equivalent(self,a,b):
        if a is None or b is None:return a is b
        da={k:v for k,v in a['data'].items() if k!='view'};db={k:v for k,v in b['data'].items() if k!='view'}
        if da!=db or abs(a['scale']-b['scale'])>1e-7:return False
        return max(abs(x-y)*a['scale'] for x,y in zip(a['center'],b['center']))<=1.1
    def commit(self):
        if self.restoring or not self.key:return
        if self.dragging():self.tim.start();return
        snapshot=self.snapshot()
        if snapshot is None:return
        window=self.board.window
        if self.key!=(str(window.vault.root),window.active_board):return
        if self.key not in self.entries:self.entries[self.key]=([snapshot],0);return
        states,index=self.entries[self.key]
        if self.equivalent(snapshot,states[index]):return
        previous=states[index]['data']
        for key,value in snapshot['data'].items():
            if value==previous.get(key):snapshot['data'][key]=previous[key]
            elif key=='positions':
                for name,position in value.items():
                    if position==previous.get(key,{}).get(name):value[name]=previous[key][name]
        states=states[:index+1]+[snapshot]
        if len(states)>100:states=states[-100:]
        self.entries[self.key]=(states,len(states)-1)
    def apply_view(self,state):
        board=self.board;window=board.window;data=window.boards.get(window.active_board)
        board.regions.clear();board.cancel_connection();board.cancel_edge_click();board.show_palette(None)
        board.quick_preview.hide();board.guides=[];board._snap_card=None;board._snap_cache=None;board.hovered_card=None
        wanted=set(data['positions'])&set(window.board_item_paths())
        scene=board.scene();blocked=scene.blockSignals(True);board.batch_moving=True
        try:
            scene.clearSelection()
            for name in set(board.cards)-wanted:scene.removeItem(board.cards.pop(name))
            from app import Card
            for name in wanted:
                if name not in board.cards:
                    card=Card(board,name,data['positions'][name]);board.cards[name]=card;scene.addItem(card)
                else:
                    card=board.cards[name];card._dragging=False;card._hovered=False;card.setPos(*data['positions'][name]);card.update()
        finally:board.batch_moving=False;scene.blockSignals(blocked)
        window.refresh_links()
        board.resetTransform();board.scale(state['scale'],state['scale']);board.centerOn(QPointF(*state['center']))
        center=board.mapToScene(board.viewport().rect().center())
        # centerOn rounds using viewport dimensions, whereas snapshots use the
        # integer viewport center. Correct the scrollbar rounding so repeated
        # undo/redo never accumulates camera drift or phantom history states.
        scale=board.transform().m11()
        board.horizontalScrollBar().setValue(board.horizontalScrollBar().value()+round((state['center'][0]-center.x())*scale))
        board.verticalScrollBar().setValue(board.verticalScrollBar().value()+round((state['center'][1]-center.y())*scale))
        center=board.mapToScene(board.viewport().rect().center())
        data['view']={'scale':board.transform().m11(),'center':[center.x(),center.y()]}
        window.update_zoom_display()
        for document in window.documents.values():document.refresh_relations()
    def step(self,delta):
        window=self.board.window
        if self.restoring:
            logging.getLogger(__name__).info('Board history request ignored during restore');return False
        if self.board.view_only:
            window.statusBar().showMessage('Tắt Chế độ xem để hoàn tác / làm lại',3000);return False
        if not self.key:
            logging.getLogger(__name__).info('Board history request ignored: no active history')
            window.statusBar().showMessage('Chưa có bảng để hoàn tác / làm lại',3000);return False
        if self.dragging():
            window.statusBar().showMessage('Thả chuột để dùng hoàn tác / làm lại',3000);return False
        self.tim.stop();self.commit()
        states,index=self.entries[self.key];target=index+delta
        logging.getLogger(__name__).info('Board history delta=%s index=%s target=%s states=%s',delta,index,target,len(states))
        if not 0<=target<len(states):
            window.statusBar().showMessage('Không còn thao tác để hoàn tác' if delta<0 else 'Không còn thao tác để làm lại',3000);return False
        state=deepcopy(states[target]);data=window.boards.get(window.active_board);before=deepcopy(data)
        presentation={field:data[field] for field in PRESENTATION if field in data}
        window.layout_timer.stop();self.board.edge_redraw_timer.stop();self.restoring=True
        try:
            data.clear();data.update(deepcopy(state['data']));data.update(presentation)
            # Commit storage before touching scene objects. A failed save keeps
            # the camera, cards, documents and history cursor intact.
            try:window.boards.save()
            except Exception as error:
                data.clear();data.update(before)
                logging.getLogger(__name__).warning('Board undo/redo save failed: %s',error)
                window.statusBar().showMessage('Chưa thể hoàn tác / làm lại: '+str(error),8000);return False
            self.apply_view(state)
            self.entries[self.key]=(states,target);states[target]=self.snapshot()
        finally:
            self.restoring=False;self.tim.stop();window.layout_timer.stop();self.board.edge_redraw_timer.stop()
        window.statusBar().showMessage('Hoàn tác bảng' if delta<0 else 'Làm lại bảng')
        return True
