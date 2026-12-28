"""Internal document windows with movable tabs and content-only split panes."""
from pathlib import Path
from sheet_motion import SheetMotion,smooth_sheet
from PyQt6.QtCore import Qt,QMimeData,QPoint,QEvent,QTimer,QRect
from PyQt6.QtGui import QDrag,QColor,QMouseEvent,QRegion
from PyQt6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QPushButton,QTabWidget,QTabBar,
 QSplitter,QMdiArea,QMdiSubWindow,QMenu,QApplication,QLabel,QSizeGrip)

class NoteTabBar(QTabBar):
    def __init__(self,tabs,manager):
        super().__init__(tabs);self.tabs=tabs;self.manager=manager;self.start=None;self.window_anchor=None;self.drag_document=None
        self.plus=QPushButton('＋',self);self.plus.setFixedSize(25,26);self.plus.setStyleSheet('padding:0;border:none;font-size:19px;');self.plus.setToolTip('Mở thêm ghi chú');self.plus.clicked.connect(lambda:self.tabs.group.open_note())
        self.setMovable(True);self.setExpanding(False);self.setAcceptDrops(True)
        self.setElideMode(Qt.TextElideMode.ElideRight)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self.menu)
    def resizeEvent(self,event):
        super().resizeEvent(event);self.position_plus()
    def tabLayoutChange(self):
        super().tabLayoutChange()
        if hasattr(self,'plus'):self.position_plus()
    def position_plus(self):
        end=self.tabRect(self.count()-1).right()+4 if self.count() else 0
        self.plus.move(min(end,max(0,self.width()-27)),0);self.plus.raise_()
    def sizeHint(self):
        value=super().sizeHint();value.setWidth(value.width()+31);return value
    def mousePressEvent(self,event):
        self.start=event.position().toPoint()
        index = self.tabAt(self.start)
        self.drag_document = self.tabs.widget(index) if index>=0 and event.button()==Qt.MouseButton.LeftButton else None
        self.window_anchor=event.globalPosition().toPoint()-self.tabs.group.sub.pos() if index<0 else None
        super().mousePressEvent(event)
    def mouseMoveEvent(self,event):
        pos=event.position().toPoint()
        if self.window_anchor is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.tabs.group.sub.move(event.globalPosition().toPoint()-self.window_anchor);return
        if self.drag_document is not None and self.start is not None and event.buttons() & Qt.MouseButton.LeftButton and (pos-self.start).manhattanLength()>QApplication.startDragDistance() and not self.rect().adjusted(-10,-8,10,8).contains(pos):
            document = self.drag_document
            index = self.tabs.indexOf(document)
            if index>=0:
                image = self.grab(self.tabRect(index))
                # Finish Qt's local tab reorder before entering the cross-window drag.
                release = QMouseEvent(QEvent.Type.MouseButtonRelease,event.position(),event.globalPosition(),
                                      Qt.MouseButton.LeftButton,Qt.MouseButton.NoButton,event.modifiers())
                self.mouseReleaseEvent(release)
                mime=QMimeData();mime.setData('application/x-vision-note',document.name.encode())
                drag=QDrag(self);drag.setMimeData(mime);drag.setPixmap(image)
                drag.exec(Qt.DropAction.MoveAction)
                return
        super().mouseMoveEvent(event)
    def mouseReleaseEvent(self,event):self.start=None;self.window_anchor=None;self.drag_document=None;super().mouseReleaseEvent(event)
    def dragEnterEvent(self,event):
        if self.manager.dragged_note(event):event.acceptProposedAction()
    def dragMoveEvent(self,event):
        if self.manager.dragged_note(event):event.acceptProposedAction()
    def dropEvent(self,event):
        document = self.manager.dragged_note(event)
        if document:
            position = event.position().toPoint()
            index = self.tabAt(position)
            if index>=0 and position.x()>self.tabRect(index).center().x():index+=1
            self.manager.drop_document(document,self.tabs,index)
            event.acceptProposedAction()
    def menu(self,pos):
        index=self.tabAt(pos)
        if index<0:return
        document=self.tabs.widget(index);menu=QMenu(self)
        menu.addAction('Tách thành cửa sổ mới',lambda:self.manager.detach(document))
        others = [group for group in self.manager.groups if group is not self.tabs.group]
        if others:
            move = menu.addMenu('Chuyển tab sang cửa sổ')
            merge = menu.addMenu('Gộp cửa sổ vào')
            for group in others:
                label = group.sub.windowTitle()
                move.addAction(label,lambda checked=False,g=group:self.manager.drop_document(document,g.active_tabs or g.left))
                merge.addAction(label,lambda checked=False,g=group:self.manager.merge_groups(self.tabs.group,g))
        menu.addAction('Chuyển sang nửa còn lại',lambda:self.tabs.group.move_to_other(document))
        menu.addAction('Đóng ghi chú',document.close)
        menu.exec(self.mapToGlobal(pos))

class WindowHandle(QLabel):
    def __init__(self,group):
        super().__init__('⠿');self.group=group;self.anchor=None
        self.setFixedSize(24,28);self.setToolTip('Kéo để di chuyển cửa sổ; nhấp đúp để phóng lớn')
        self.setCursor(Qt.CursorShape.SizeAllCursor)
    def mousePressEvent(self,event):self.anchor=event.globalPosition().toPoint()-self.group.sub.pos()
    def mouseMoveEvent(self,event):
        if self.anchor is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.group.sub.move(event.globalPosition().toPoint()-self.anchor)
    def mouseReleaseEvent(self,event):self.anchor=None
    def mouseDoubleClickEvent(self,event):
        sub=self.group.sub
        sub.showNormal() if sub.isMaximized() else sub.showMaximized()

class NoteGroup(QWidget):
    def __init__(self,manager):
        super().__init__();self.manager=manager;self.sub=None;self.split_mode=False;self.active_tabs=None
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        root=QVBoxLayout(self);root.setContentsMargins(0,0,0,0);root.setSpacing(0)
        self.splitter=QSplitter();root.addWidget(self.splitter,1)
        self.left=self.make_tabs();self.right=self.make_tabs();self.right.hide()
        self.splitter.addWidget(self.left);self.splitter.addWidget(self.right)
        corner=QWidget();tools=QHBoxLayout(corner);tools.setContentsMargins(0,0,3,0);tools.setSpacing(0)
        self.split_button=QPushButton('◫');self.split_button.setFixedSize(26,28);self.split_button.setToolTip('Chia đôi nội dung')
        self.split_button.clicked.connect(self.toggle_split);tools.addWidget(self.split_button)
        for text,tip,callback in [('−','Thu nhỏ',lambda:self.manager.minimize(self)),('□','Phóng to / Khôi phục',lambda:self.sub.showNormal() if self.sub.isMaximized() else self.sub.showMaximized()),('×','Đóng cửa sổ ghi chú',lambda:self.sub.close())]:
            button=QPushButton(text);button.setFixedSize(28,28);button.setToolTip(tip);button.clicked.connect(callback);tools.addWidget(button)
        for button in corner.findChildren(QPushButton):button.setStyleSheet('padding:0; font-size:17px; border:none;')
        self.left.setCornerWidget(corner,Qt.Corner.TopRightCorner)
        footer=QWidget();footer.setFixedHeight(9)
        line=QHBoxLayout(footer);line.setContentsMargins(0,0,0,0);line.addStretch()
        self.size_grip=QSizeGrip(self);self.size_grip.setFixedSize(12,9);line.addWidget(self.size_grip)
        root.addWidget(footer)

    def window_menu(self):
        menu=QMenu(self)
        menu.addAction('Về bảng · Tab + Space',self.manager.window.show_board_page)
        menu.addAction('Chia đôi / Gộp nội dung',self.toggle_split)
        menu.addAction('Thu gọn cửa sổ',lambda:self.manager.minimize(self))
        menu.addAction('Phóng lớn / Khôi phục',lambda:self.sub.showNormal() if self.sub.isMaximized() else self.sub.showMaximized())
        menu.addAction('Đóng cửa sổ',self.sub.close)
        menu.exec(self.cursor().pos())

    def make_tabs(self):
        tabs=QTabWidget();tabs.setObjectName('noteTabs');tabs.group=self;tabs.setTabBar(NoteTabBar(tabs,self.manager))
        tabs.setTabsClosable(True);tabs.setDocumentMode(True)
        tabs.tabCloseRequested.connect(lambda index:tabs.widget(index).close())
        tabs.currentChanged.connect(lambda _:self.changed(tabs))
        return tabs
    def changed(self,tabs):
        document=tabs.currentWidget()
        if document:
            self.active_tabs=tabs
            self.manager.window.current_document=document.name
            document.focus_content()
            self.update_title()
    def update_title(self):
        names=[d.card_title for d in self.documents()]
        if self.sub:self.sub.setWindowTitle(' / '.join(names) or 'Ghi chú')
        for tabs in (self.left,self.right):
            for index in range(tabs.count()):
                document=tabs.widget(index)
                tabs.setTabText(index,document.card_title);tabs.setTabToolTip(index,document.name)
                button=QPushButton('×');button.setFixedSize(18,18);button.setToolTip('Đóng ghi chú')
                button.setStyleSheet('QPushButton { padding:0; border:none; color:#9e98aa; font-size:17px; } QPushButton:hover { color:#fff; background:#4a4156; }')
                button.clicked.connect(lambda checked=False,d=document:d.close())
                tabs.tabBar().setTabButton(index,QTabBar.ButtonPosition.RightSide,button)
    def documents(self):return [tabs.widget(i) for tabs in (self.left,self.right) for i in range(tabs.count())]
    def open_note(self):
        from note_open_picker import NoteOpenPicker
        picker=NoteOpenPicker(self.manager.window)
        try:
            if picker.exec()==picker.DialogCode.Accepted:
                name=picker.selected_name()
                if name:
                    # Open into the window whose + was pressed.
                    self.manager.current=self
                    self.manager.window.edit(name)
        finally:picker.deleteLater()
    def toggle_split(self):
        if self.split_mode:
            for i in range(self.right.count()-1,-1,-1):self.manager.move_document(self.right.widget(i),self.left,cleanup=False)
            self.split_mode=False;self.right.hide()
        else:
            if self.left.count()<2:
                self.open_note()
            if self.left.count()<2:return
            self.split_mode=True;self.right.show()
            self.manager.move_document(self.left.widget(self.left.count()-1),self.right,cleanup=False)
        self.refresh_mode()
    def refresh_mode(self):
        if not self.right.count():self.split_mode=False;self.right.hide()
        self.split_button.setToolTip('Thoát chia đôi' if self.split_mode else 'Chia đôi nội dung')
        for d in self.documents():d.set_content_only(self.split_mode)
        self.splitter.setSizes([self.width()//2,self.width()//2])
    def move_to_other(self,document):
        target=self.right if self.left.indexOf(document)>=0 else self.left
        self.split_mode=True;self.right.show();self.manager.move_document(document,target,cleanup=False);self.refresh_mode()

class NoteSubWindow(QMdiSubWindow):
    def __init__(self,manager):
        super().__init__();self.manager=manager
        self.floating_geometry = QRect()
        self.setWindowFlags(Qt.WindowType.SubWindow | Qt.WindowType.FramelessWindowHint)
        self.setObjectName('noteSubWindow')
    def resizeEvent(self,event):
        super().resizeEvent(event)
        if not self.isMaximized() and not self.isMinimized():
            self.floating_geometry = self.geometry()
    def moveEvent(self,event):
        super().moveEvent(event)
        viewport = self.parentWidget()
        if viewport is not None and self.isVisible() and event.oldPos()!=event.pos():
            # Repaint both locations instead of leaving the copied backing-store
            # pixels in place. Include the border at fractional display scales.
            current = self.rect().translated(event.pos()).adjusted(-1,-1,1,1)
            previous = current.translated(event.oldPos()-event.pos())
            viewport.update(QRegion(previous).united(QRegion(current)))
        if self.isMaximized() or self.isMinimized():return
        area=self.manager.area
        x=max(0,min(self.x(),max(0,area.width()-self.width())))
        y=max(0,min(self.y(),max(0,area.height()-self.height())))
        if x!=self.x() or y!=self.y():self.move(x,y)
        self.floating_geometry = self.geometry()
    def closeEvent(self,event):
        for document in list(self.widget().documents()):
            if not document.close():event.ignore();return
        event.accept()

class NoteArea(QMdiArea):
    def __init__(self,manager):
        super().__init__(manager.window)
        self.manager=manager
        self.setAcceptDrops(True)
        self.viewport().setAcceptDrops(True)

    def dragEnterEvent(self,event):
        if self.manager.dragged_note(event):event.acceptProposedAction()

    def dragMoveEvent(self,event):
        if self.manager.dragged_note(event) and self.viewport().childAt(event.position().toPoint()) is None:
            event.acceptProposedAction()
        else:event.ignore()

    def dropEvent(self,event):
        document = self.manager.dragged_note(event)
        point = event.position().toPoint()
        if document and self.viewport().childAt(point) is None:
            self.manager.detach(document,point)
            event.acceptProposedAction()


class DocumentDesk:
    def __init__(self,window):
        self.window=window;self.groups=[];self.mru=[None];self.current=None
        self._motion_depth=0;self.motion=SheetMotion(window)
        self.area=NoteArea(self);self.area.setBackground(QColor('#19181e'))
        self.area.setStyleSheet('QMdiArea { border: 1px solid #39333f; }')
        self.area.subWindowActivated.connect(self.activated)
        self.area.hide()

    def session_state(self):
        groups = []
        for group in self.groups:
            panes = []
            for tabs in (group.left,group.right):
                notes = []
                for index in range(tabs.count()):
                    doc = tabs.widget(index)
                    field = doc.preview if doc.source_toggle.isChecked() else doc.input
                    cursor = field.textCursor()
                    scroll = (field.horizontalScrollBar().value(),field.verticalScrollBar().value())
                    if not field.isVisible() and hasattr(doc,'note_focus'):
                        scroll = doc.note_focus.scrolls.get(field,scroll)
                    notes.append({'name':doc.name,'reading':doc.source_toggle.isChecked(),
                                  'cursor':[cursor.position(),cursor.anchor()],'scroll':list(scroll)})
                panes.append({'notes':notes,'current':tabs.currentIndex()})
            sub = group.sub
            rect = sub.floating_geometry if sub.isMaximized() or sub.isMinimized() else sub.geometry()
            groups.append({'panes':panes,'right_active':group.active_tabs is group.right,
                           'rect':list(rect.getRect()),'split_sizes':group.splitter.sizes(),
                           'maximized':sub.isMaximized(),'minimized':sub.isMinimized()})
        return {'groups':groups,'active':self.groups.index(self.current) if self.current in self.groups else -1,
                'visible':self.area.isVisible()}

    def restore_session(self,state):
        if not state.get('groups') or not self.window.active_board or self.groups:return
        available = set(self.window.names)
        restored = {}
        editor_states = []
        self._motion_depth += 1
        try:
            self.resize()
            self.area.show()
            for index, config in enumerate(state.get('groups',[])):
                panes = config['panes']
                if not any(note['name'] in available for pane in panes for note in pane['notes']):continue
                group = self.new_group()
                restored[index] = group
                current_tabs = []
                for pane, tabs in zip(panes,(group.left,group.right)):
                    current = None
                    for number, note in enumerate(pane['notes']):
                        name = note['name']
                        if name not in available:continue
                        available.remove(name)
                        self.current = group
                        self.window.edit(name)
                        doc = self.window.documents.get(name)
                        if doc is None:continue
                        if tabs is group.right:self.move_document(doc,tabs,cleanup=False)
                        if number == pane['current']:current = doc
                        doc.source_toggle.setChecked(note['reading'])
                        editor_states.append((doc,note))
                    if current is not None:current_tabs.append((tabs,current))
                for tabs,current in current_tabs:tabs.setCurrentWidget(current)
                group.split_mode = bool(group.right.count())
                group.right.setVisible(group.split_mode)
                group.refresh_mode()
                group.active_tabs = group.right if group.split_mode and config['right_active'] else group.left
                x,y,width,height = config['rect']
                if width>0 and height>0:group.sub.setGeometry(x,y,width,height)
                if config['maximized']:group.sub.showMaximized()
                elif config['minimized']:group.sub.showMinimized()
                if group.split_mode and config.get('split_sizes'):
                    group.splitter.setSizes(config['split_sizes'])
            active = restored.get(state.get('active'))
            if state.get('visible') and restored:
                if active is None:active = next(iter(restored.values()))
                self.area.setActiveSubWindow(active.sub)
                self.activated(active.sub)
            else:self.board()
        finally:
            self._motion_depth -= 1
        if editor_states:QTimer.singleShot(0,lambda:self.restore_editor_states(editor_states))

    def restore_editor_states(self,states):
        for doc,state in states:
            if self.window.documents.get(doc.name) is not doc:continue
            field = doc.preview if state['reading'] else doc.input
            position,anchor = state['cursor']
            limit = field.document().characterCount()-1
            cursor = field.textCursor()
            cursor.setPosition(max(0,min(anchor,limit)))
            cursor.setPosition(max(0,min(position,limit)),cursor.MoveMode.KeepAnchor)
            field.setTextCursor(cursor)
            focus = doc.note_focus
            focus.last = field
            focus.cursors[field] = (cursor.position(),cursor.anchor())
            focus.scrolls[field] = tuple(state['scroll'])
            if field.isVisible():focus.apply_scrolls()
    def resize(self):
        self.area.setGeometry(self.window.centralWidget().geometry())
        # Clamp floating windows when the desk shrinks.
        for group in self.groups:
            sub=group.sub
            if sub.isMaximized():continue
            sub.resize(min(sub.width(),self.area.width()),min(sub.height(),self.area.height()))
            sub.move(max(0,min(sub.x(),self.area.width()-sub.width())),max(0,min(sub.y(),self.area.height()-sub.height())))
    def activated(self,sub):
        if not sub:return
        group=sub.widget();self.current=group
        self.touch(group)
        document=(group.active_tabs.currentWidget() if group.active_tabs else None) or group.left.currentWidget() or group.right.currentWidget()
        if document:self.window.current_document=document.name
        if document:document.focus_content()
    def touch(self,group):
        if group in self.mru:self.mru.remove(group)
        self.mru.insert(0,group)
        self.window.board.open_notes_button.refresh()
    def new_group(self):
        group=NoteGroup(self);sub=NoteSubWindow(self);group.sub=sub;sub.setWidget(group)
        self.area.addSubWindow(sub);self.groups.append(group)
        margin=50;sub.resize(max(620,self.area.width()-margin*2),max(440,self.area.height()-margin*2))
        offset=(len(self.groups)-1)%4*18;sub.move(35+offset,35+offset)
        sub.show();return group
    def locate(self,document):
        for group in self.groups:
            for tabs in (group.left,group.right):
                if tabs.indexOf(document)>=0:return group,tabs
        return None,None
    @smooth_sheet
    def open(self,document,new_window=False):
        self.resize();self.area.show();self.area.raise_();self.window.board.power_flow.sync()
        group,tabs=self.locate(document)
        if group is None:
            group=self.new_group() if new_window or self.current not in self.groups else self.current
            tabs=group.left;tabs.addTab(document,Path(document.name).stem)
        group.active_tabs=tabs
        tabs.setCurrentWidget(document);document.show();document.set_content_only(group.split_mode)
        self.area.setActiveSubWindow(group.sub);group.sub.showNormal() if group.sub.isMinimized() else None
        group.sub.raise_();self.current=group;self.touch(group)
        self.window.current_document=document.name;document.focus_content();group.update_title()
    @smooth_sheet
    def minimize(self,group):
        group.sub.showMinimized()
        self.board()

    @smooth_sheet
    def board(self):
        self.area.hide();self.current=None;self.window.current_document=None
        self.touch(None);self.window.board.setFocus();self.window.board.power_flow.sync()
    def dragged_note(self,event):
        mime = event.mimeData()
        if not mime.hasFormat('application/x-vision-note'):return None
        name = bytes(mime.data('application/x-vision-note')).decode(errors='replace')
        return self.window.documents.get(name)

    def detach(self,document,position=None):
        group=self.new_group();self.move_document(document,group.left);self.open(document)
        if position is not None:group.sub.move(position-QPoint(24,12))

    def drop_document(self,document,target,index=-1):
        self.move_document(document,target,index=index)
        group = target.group
        group.active_tabs = target
        target.setCurrentWidget(document)
        self.area.setActiveSubWindow(group.sub)
        group.sub.raise_()
        self.activated(group.sub)

    def merge_groups(self,source,destination):
        if source is destination:return
        target = destination.active_tabs or destination.left
        selected = source.active_tabs.currentWidget() if source.active_tabs else None
        for document in source.documents():self.move_document(document,target)
        if selected:self.drop_document(selected,target)

    def move_document(self,document,target,cleanup=True,index=-1):
        group,source=self.locate(document)
        if source is target:
            if index>=0:
                old = source.indexOf(document)
                source.tabBar().moveTab(old,index-1 if old<index else index)
            return
        if source:source.removeTab(source.indexOf(document))
        target.insertTab(index,document,Path(document.name).stem);target.setCurrentWidget(document)
        document.show();document.set_content_only(target.group.split_mode)
        document.focus_content()
        if group:
            if cleanup:self.cleanup(group)
            else:group.update_title()
        target.group.update_title()
    def cleanup(self,group):
        if not group.documents():
            self.groups.remove(group)
            if group in self.mru:self.mru.remove(group)
            group.sub.hide();self.area.removeSubWindow(group.sub);group.sub.deleteLater()
            if self.current is group:self.current=None
        else:group.refresh_mode();group.update_title()
        self.window.board.open_notes_button.refresh()
    @smooth_sheet
    def document_closed(self,name):
        document=self.window.documents.pop(name,None)
        if name in self.window.document_order:self.window.document_order.remove(name)
        if document:
            group,tabs=self.locate(document)
            if tabs:tabs.removeTab(tabs.indexOf(document));self.cleanup(group)
        if not self.groups:self.board()
        else:
            group=self.current if self.current in self.groups else self.groups[-1]
            candidate=(group.active_tabs.currentWidget() if group.active_tabs else None) or group.left.currentWidget() or group.right.currentWidget()
            if candidate:self.open(candidate)
    def activate(self,group):
        if group is None:self.board();return
        if group in self.groups:
            document=(group.active_tabs.currentWidget() if group.active_tabs else None) or group.left.currentWidget() or group.right.currentWidget()
            if document:self.open(document)
