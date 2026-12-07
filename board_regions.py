"""Canvas marquee selection, rigid group movement and named color regions."""
import uuid,math
from PyQt6.QtCore import Qt,QPointF,QRectF,QTimer
from PyQt6.QtGui import QColor,QPen,QContextMenuEvent
from PyQt6.QtWidgets import (QApplication,QFrame,QHBoxLayout,QPushButton,QMenu,QDialog,QLabel,QToolButton,QFormLayout,QLineEdit,QDoubleSpinBox,QDialogButtonBox,QColorDialog,QTableWidget,QTableWidgetItem,QHeaderView,QComboBox)


def validate_regions(data):
    regions=data.get('regions',[]);seen=set()
    level_filter=data.get('region_level_filter',0)
    if type(level_filter) is not int or not 0<=level_filter<=5:raise ValueError('Bộ lọc cấp khu vực không hợp lệ')
    if 'show_regions' in data and not isinstance(data['show_regions'],bool):raise ValueError('Tùy chọn hiển thị khu vực không hợp lệ')
    if not isinstance(regions,list):raise ValueError('Danh sách khu vực không hợp lệ')
    for region in regions:
        if not isinstance(region,dict):raise ValueError('Khu vực không hợp lệ')
        identity=region.get('id');rect=region.get('rect')
        if not isinstance(identity,str) or not identity or identity in seen:raise ValueError('Định danh khu vực không hợp lệ')
        seen.add(identity)
        if not isinstance(region.get('name'),str) or not region['name'].strip():raise ValueError('Tên khu vực không hợp lệ')
        if not isinstance(region.get('color'),str) or not QColor(region['color']).isValid():raise ValueError('Màu khu vực không hợp lệ')
        if type(region.get('level',1)) is not int or not 1<=region.get('level',1)<=5:raise ValueError('Cấp khu vực phải từ 1 đến 5')
        if not isinstance(rect,list) or len(rect)!=4 or not all(isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) for v in rect) or rect[2]<=0 or rect[3]<=0:raise ValueError('Kích thước khu vực không hợp lệ')

class RegionDialog(QDialog):
    def __init__(self,region,parent):
        super().__init__(parent);self.setWindowTitle('Khu vực kiến thức');self.color=region['color'];layout=QFormLayout(self)
        self.name=QLineEdit(region['name']);self.name.setPlaceholderText('Ví dụ: Chương I — Luật Thi hành án dân sự');layout.addRow('Tên / cờ',self.name)
        self.level=QComboBox();self.level.addItems(['Cấp '+str(i) for i in range(1,6)]);self.level.setCurrentIndex(region.get('level',1)-1);layout.addRow('Cấp khu vực',self.level)
        grid=QTableWidget(6,12);grid.horizontalHeader().hide();grid.verticalHeader().hide();grid.setEditTriggers(grid.EditTrigger.NoEditTriggers)
        grid.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch);grid.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch);grid.setFixedSize(360,174)
        for row,light in enumerate((.22,.34,.46,.60,.74,.88)):
            for col in range(12):
                color=QColor.fromHslF(col/11 if col<11 else 0,.65 if col<11 else 0,light)
                cell=QTableWidgetItem();cell.setBackground(color);cell.setToolTip(color.name());cell.setData(Qt.ItemDataRole.UserRole,color.name());grid.setItem(row,col,cell)
        self.swatch=QPushButton();self.swatch.clicked.connect(self.custom_color)
        grid.cellClicked.connect(lambda r,c:self.choose(grid.item(r,c).data(Qt.ItemDataRole.UserRole)))
        layout.addRow('Đậm → nhạt',grid);layout.addRow('Màu tùy chọn',self.swatch);self.choose(self.color)
        self.geometry_fields=[]
        for label,value in zip(('Vị trí X','Vị trí Y','Chiều rộng','Chiều cao'),region['rect']):
            field=QDoubleSpinBox();field.setRange(1 if len(self.geometry_fields)>1 else -1000000,1000000);field.setValue(value);layout.addRow(label,field);self.geometry_fields.append(field)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Save|QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept);buttons.rejected.connect(self.reject);layout.addRow(buttons)
        buttons.button(QDialogButtonBox.StandardButton.Save).setEnabled(bool(self.name.text().strip()))
        self.name.textChanged.connect(lambda value:buttons.button(QDialogButtonBox.StandardButton.Save).setEnabled(bool(value.strip())))
    def choose(self,color):
        self.color=color;self.swatch.setText(color);self.swatch.setStyleSheet('background:'+color+';color:'+('black' if QColor(color).lightness()>140 else 'white')+';padding:5px;')
    def custom_color(self):
        color=QColorDialog.getColor(QColor(self.color),self,'Chọn màu khu vực')
        if color.isValid():self.choose(color.name())
    def values(self):return {'name':self.name.text().strip(),'color':self.color,'level':self.level.currentIndex()+1,'rect':[field.value() for field in self.geometry_fields]}

class RegionFlag(QFrame):
    def __init__(self,manager,identity):
        super().__init__(manager.board.viewport());self.manager=manager;self.identity=identity
        self.setObjectName('regionFlag');self.setMaximumWidth(340)
        layout=QHBoxLayout(self);layout.setContentsMargins(9,6,5,6);layout.setSpacing(6)
        self.label=QLabel();self.label.setTextFormat(Qt.TextFormat.PlainText);self.label.setWordWrap(True);self.label.setMaximumWidth(285);layout.addWidget(self.label,1)
        self.remove_button=QToolButton();self.remove_button.setText('×');self.remove_button.setToolTip('Xóa khu vực (giữ nguyên ghi chú và đường nối)');self.remove_button.setFixedSize(22,22)
        self.remove_button.clicked.connect(lambda:manager.remove(identity));layout.addWidget(self.remove_button,0,Qt.AlignmentFlag.AlignTop)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu);self.customContextMenuRequested.connect(lambda pos:manager.flag_menu(identity,self.mapToGlobal(pos)))
        self.label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
    def mousePressEvent(self,event):
        if event.button()==Qt.MouseButton.LeftButton:self.manager.select_region(self.identity);event.accept();return
        super().mousePressEvent(event)
    def refresh(self, region, compact=False, available=340):
        name = region['name']
        level = region.get('level', 1)
        color = region['color']
        dot = compact and available < 34
        self.setToolTip(f'Cấp {level} · {name}')
        self.remove_button.hide()
        self.label.setWordWrap(not compact)
        self.layout().setContentsMargins(*( (2, 1, 2, 1) if dot else (5, 1, 5, 1) if compact else (9, 6, 5, 6) ))
        mode = (color, compact)
        if getattr(self, '_style_mode', None) != mode:
            self._style_mode = mode
            radius, font_size = (4, 11) if compact else (6, 13)
            self.setStyleSheet(
                f'QFrame#regionFlag {{background:#24252a;border:1px solid {color};border-radius:{radius}px;}}'
                f' QLabel {{background:transparent;border:none;color:{color};font-size:{font_size}px;font-weight:600;}}'
            )
        metrics = self.label.fontMetrics()
        if compact:
            text = '•' if dot else metrics.elidedText(name, Qt.TextElideMode.ElideRight, available - 12)
            self.setFixedWidth(min(available, metrics.horizontalAdvance(text) + (6 if dot else 12)))
            self.label.setText(text)
            self.setFixedHeight(min(20, metrics.height() + 4))
        else:
            self.setMinimumHeight(0)
            self.setMaximumHeight(16777215)
            self.label.setText(f'⚑ Cấp {level} · {name}')
            self.setFixedWidth(min(340, max(150, metrics.horizontalAdvance(self.label.text()) + 56)))
            self.adjustSize()

class BoardRegions:
    def __init__(self,board):
        self.board=board;self.selection=None;self.origin=None;self.screen_start=None;self.moving=None;self.suppress_context=False;self.key=None;self.context_bypass=False;self.flags={};self.frame_editor=None;self.bounds=None;self.pending_rect=None
        self.selection_timer=QTimer(board);self.selection_timer.setSingleShot(True);self.selection_timer.setInterval(16);self.selection_timer.timeout.connect(self.flush_selection)
        self.bar=QFrame(board.viewport());self.bar.setStyleSheet('QFrame {background:#29252f;border:1px solid #625275;border-radius:5px;}');layout=QHBoxLayout(self.bar);layout.setContentsMargins(4,4,4,4)
        self.create_button=QPushButton('⚑ Tạo khu vực');self.create_button.clicked.connect(self.start_create);layout.addWidget(self.create_button)
        clear=QPushButton('Bỏ chọn');clear.clicked.connect(self.clear);layout.addWidget(clear);self.bar.hide()
        self.selected_region=None;self.region_click=None
        self.region_bar=QFrame(board.viewport());self.region_bar.setStyleSheet('QFrame {background:#29252f;border:1px solid #847099;border-radius:5px;} QPushButton {padding:3px;}');tools=QHBoxLayout(self.region_bar);tools.setContentsMargins(6,4,6,4)
        self.region_name=QLabel();self.region_name.setTextFormat(Qt.TextFormat.PlainText);self.region_name.setFixedWidth(180);tools.addWidget(self.region_name)
        from icons import icon
        self.region_actions={}
        for name,symbol,tip,callback in [('frame','region-plus','Chỉnh khung: kéo cạnh/góc',lambda:self.begin_frame_edit(self.selected_region)),('edit','settings','Đổi tên, màu và cấp khu vực',lambda:self.edit(self.selected_region)),('notes','board','Chọn các ghi chú trong khu vực',self.select_region_notes),('delete','trash','Xóa khu vực, giữ ghi chú',lambda:self.remove(self.selected_region)),('clear','collapse','Bỏ chọn khu vực',self.clear)]:
            button=QPushButton();button.setIcon(icon(symbol));button.setFixedSize(28,28);button.setToolTip(tip);button.setAccessibleName(tip);button.clicked.connect(callback);tools.addWidget(button);self.region_actions[name]=button
        self.region_bar.hide()
    def data(self):
        w=self.board.window
        return w.boards.get(w.active_board) if w.boards and w.active_board else None
    def sync(self):
        data=self.data();key=(str(self.board.window.vault.root),data['id']) if data else None
        if self.key!=key or self.board.view_only:self.clear();self.key=key
        self.update_flags();self.board.viewport().update()
    def clear(self):
        self.selected_region=None;self.region_click=None;self.region_bar.hide()
        self.end_frame_edit()
        if self.origin is not None:self.suppress_context=True
        self.selection_timer.stop();self.pending_rect=None;self.bounds=None
        self.selection=None;self.origin=None;self.screen_start=None;self.moving=None;self.bar.hide()
        scene=self.board.scene();blocked=scene.blockSignals(True)
        try:scene.clearSelection()
        finally:scene.blockSignals(blocked)
        self.board.show_palette(None);self.board.viewport().update()
    def cancel_drag(self):
        if self.moving:
            _,positions,_=self.moving;self.board.batch_moving=True
            try:
                for name,pos in positions.items():
                    if name in self.board.cards:self.board.cards[name].setPos(pos)
            finally:self.board.batch_moving=False
            self.board.redraw_edges()
        self.clear()
    def flush_selection(self):
        rect=self.pending_rect;self.pending_rect=None
        if rect is not None:self.select(rect)
    def select(self,rect):
        self.selection=QRectF(rect).normalized();scene=self.board.scene();blocked=scene.blockSignals(True)
        try:
            bounds=self.bounds if self.bounds is not None else {name:card.mapRectToScene(card.rect()) for name,card in self.board.cards.items()}
            for name,bound in bounds.items():
                card=self.board.cards.get(name)
                if card is None:continue
                selected=card.isVisible() and self.selection.intersects(bound)
                if card.isSelected()!=selected:card.setSelected(selected)
        finally:scene.blockSignals(blocked)
        self.board.viewport().update()
        if self.origin is None:self.board.show_palette(None);self.position_bar()
    def position_bar(self):
        if self.selection is None or self.origin is not None or self.board.view_only:self.bar.hide();return
        self.bar.adjustSize();point=self.board.mapFromScene(self.selection.topLeft())
        self.bar.move(max(0,min(point.x(),self.board.viewport().width()-self.bar.width())),max(0,min(point.y()-self.bar.height()-6,self.board.viewport().height()-self.bar.height())))
        self.bar.show();self.bar.raise_()
    def press(self,event):
        self.region_click=None
        if event.button()==Qt.MouseButton.RightButton:self.suppress_context=False
        if not self.data() or self.board.view_only:return False
        pos=event.position().toPoint();item=self.board.itemAt(pos)
        if event.button()==Qt.MouseButton.LeftButton and item is not None and self.selected_region:
            self.selected_region=None;self.region_bar.hide();self.board.viewport().update()
        if event.button()==Qt.MouseButton.RightButton and item is None:
            self.selected_region=None;self.region_bar.hide()
            self.suppress_context=False;self.board.cancel_connection();self.board.cancel_edge_click();self.board.quick_preview.hide();self.board.show_palette(None);self.bar.hide()
            self.bounds={name:card.mapRectToScene(card.rect()) for name,card in self.board.cards.items()}
            self.screen_start=pos;self.origin=self.board.mapToScene(pos);event.accept();return True
        if event.button()==Qt.MouseButton.LeftButton and self.selection is not None and not self.board.connecting and not self.board.rewiring:
            selected={name:QPointF(card.pos()) for name,card in self.board.cards.items() if card.isSelected()}
            if selected and self.selection.contains(self.board.mapToScene(pos)) and self.board.port_at(pos) is None:
                self.board.history.commit();self.board.history.tim.stop();self.board.window.layout_timer.stop();self.moving=(self.board.mapToScene(pos),selected,QRectF(self.selection));self.move_screen=pos;self.move_started=False;self.bar.hide();self.board.quick_preview.hide();event.accept();return True
            if item is None:self.clear()
        if event.button()==Qt.MouseButton.LeftButton and item is None and not self.board.connecting and not self.board.rewiring:
            point=self.board.mapToScene(pos)
            regions=[r for r in self.data().get('regions',[]) if self.visible(r) and QRectF(*r['rect']).adjusted(-6,-6,6,6).contains(point)]
            if regions:
                region=min(regions,key=lambda r:(-r.get('level',1),r['rect'][2]*r['rect'][3]));self.region_click=(region['id'],pos)
            elif self.selected_region:self.selected_region=None;self.region_bar.hide();self.board.viewport().update()
        return False
    def move(self,event):
        if self.origin is not None:
            self.pending_rect=QRectF(self.origin,self.board.mapToScene(event.position().toPoint()))
            if not self.selection_timer.isActive():self.selection_timer.start()
            event.accept();return True
        if self.moving:
            if not self.move_started:
                if (event.position().toPoint()-self.move_screen).manhattanLength()<QApplication.startDragDistance():event.accept();return True
                self.move_started=True
            start,positions,rect=self.moving;delta=self.board.mapToScene(event.position().toPoint())-start
            self.board.batch_moving=True
            try:
                for name,pos in positions.items():
                    if name in self.board.cards:self.board.cards[name].setPos(pos+delta)
            finally:self.board.batch_moving=False
            self.selection=rect.translated(delta)
            if not self.board.edge_redraw_timer.isActive():self.board.edge_redraw_timer.start()
            self.board.viewport().update();event.accept();return True
        return False
    def release(self,event):
        if event.button()==Qt.MouseButton.LeftButton and self.region_click:
            identity,start=self.region_click;self.region_click=None
            if (event.position().toPoint()-start).manhattanLength()<QApplication.startDragDistance():self.select_region(identity)
        if event.button()==Qt.MouseButton.RightButton and self.origin is not None:
            dragged=(event.position().toPoint()-self.screen_start).manhattanLength()>=QApplication.startDragDistance()
            if dragged:
                self.pending_rect=QRectF(self.origin,self.board.mapToScene(event.position().toPoint()));self.selection_timer.stop();self.flush_selection()
            else:self.selection_timer.stop();self.pending_rect=None
            self.origin=None;self.screen_start=None;self.bounds=None;self.suppress_context=True
            if dragged:self.position_bar()
            else:
                position=event.position().toPoint();global_position=event.globalPosition().toPoint()
                QTimer.singleShot(0,lambda:self.open_context(position,global_position))
            event.accept();return True
        if event.button()==Qt.MouseButton.LeftButton and self.moving:
            self.move(event);self.moving=None
            if self.move_started:
                self.board.edge_redraw_timer.stop();self.board.redraw_edges(geometry_only=True);self.board.window.save_layout();self.board.history.commit();self.board.window.statusBar().showMessage('Đã di chuyển nhóm · Ctrl+Z để hoàn tác',2500)
            self.position_bar();event.accept();return True
        return False
    def paint(self,painter):
        data=self.data()
        if not data:return
        painter.save()
        if data.get('show_regions',True):
            for region in data.get('regions',[]):
                if not self.visible(region):continue
                rect=QRectF(*region['rect']);color=QColor(region['color']);fill=QColor(color);fill.setAlpha(28);border=QColor(color);border.setAlpha(140)
                pen=QPen(border,1.3);pen.setCosmetic(True);painter.setPen(pen);painter.setBrush(fill);painter.drawRoundedRect(rect,8,8)
        painter.restore()
    def update_flags(self):
        data=self.data();regions=data.get('regions',[]) if data else [];by_id={r['id']:r for r in regions}
        for identity in list(self.flags):
            if identity not in by_id:
                flag=self.flags.pop(identity);flag.hide();flag.deleteLater()
        occupied = []
        viewport = self.board.viewport().rect()
        compact = abs(self.board.transform().m11()) < .30
        for region in regions:
            identity = region['id']
            flag = self.flags.get(identity)
            if flag is None:
                flag = RegionFlag(self, identity)
                self.flags[identity] = flag
            screen_rect = self.board.mapFromScene(QRectF(*region['rect'])).boundingRect()
            visible_rect = screen_rect.intersected(viewport)
            if not self.visible(region) or visible_rect.isEmpty():
                flag.hide()
                continue
            available = min(180, visible_rect.width() - 4) if compact else 340
            if compact and (available < 10 or visible_rect.height() < 22):
                flag.hide()
                continue
            signature = (region['name'], region['color'], region.get('level', 1), compact, available)
            if getattr(flag, 'signature', None) != signature:
                flag.refresh(region, compact, available)
                flag.signature = signature
            if compact:
                x, y = visible_rect.left() + 2, visible_rect.top() + 2
            else:
                x = max(6, min(screen_rect.left() + 8, viewport.width() - flag.width() - 6))
                y = max(6, min(screen_rect.top() + 8, viewport.height() - flag.height() - 6))
            box = flag.rect().translated(x, y)
            if compact and any(box.intersects(old) for old in occupied):
                flag.hide()
                continue
            while not compact and any(box.intersects(old) for old in occupied) and box.bottom() + flag.height() + 6 < viewport.height():
                y += flag.height() + 6
                box.moveTop(y)
            occupied.append(box)
            flag.move(x, y)
            flag.show()
            flag.raise_()
        if self.frame_editor is not None:self.frame_editor.reposition();self.frame_editor.raise_()
        self.position_region_bar()
    def select_region(self,identity):
        region=next((r for r in (self.data() or {}).get('regions',[]) if r['id']==identity),None)
        if region is None or self.board.view_only or not self.visible(region):return
        self.clear();self.board.quick_preview.hide();self.selected_region=identity;self.region_name.setText(region['name']);self.region_name.setToolTip(region['name']);self.position_region_bar();self.board.viewport().update()
    def position_region_bar(self):
        region=next((r for r in (self.data() or {}).get('regions',[]) if r['id']==self.selected_region),None)
        if region is None or not self.visible(region) or self.board.view_only:self.region_bar.hide();return
        self.region_name.setText(region['name']);self.region_name.setToolTip(region['name'])
        rect=self.board.mapFromScene(QRectF(*region['rect'])).boundingRect();self.region_bar.adjustSize()
        self.region_bar.move(max(4,min(rect.left(),self.board.viewport().width()-self.region_bar.width()-4)),max(4,min(rect.top()-self.region_bar.height()-6,self.board.viewport().height()-self.region_bar.height()-4)));self.region_bar.show();self.region_bar.raise_()
    def select_region_notes(self):
        region=next((r for r in (self.data() or {}).get('regions',[]) if r['id']==self.selected_region),None)
        if region:self.selected_region=None;self.region_bar.hide();self.select(QRectF(*region['rect']))
    def flag_menu(self,identity,position):
        menu=QMenu(self.board)
        transform=menu.addAction('Chỉnh khung khu vực (kéo cạnh / góc)…',lambda:self.begin_frame_edit(identity));transform.setEnabled(not self.board.view_only)
        edit=menu.addAction('Đổi tên / màu / kích thước…',lambda:self.edit(identity));edit.setEnabled(not self.board.view_only)
        remove=menu.addAction('Xóa khu vực (giữ ghi chú)',lambda:self.remove(identity));remove.setEnabled(not self.board.view_only)
        menu.exec(position)

    def foreground(self,painter):
        region=next((r for r in (self.data() or {}).get('regions',[]) if r['id']==self.selected_region),None)
        if region and self.visible(region):
            painter.save();pen=QPen(QColor('#d6baff'),2,Qt.PenStyle.DashLine);pen.setCosmetic(True);painter.setPen(pen);painter.setBrush(Qt.BrushStyle.NoBrush);painter.drawRect(QRectF(*region['rect']));painter.restore()
        if self.selection is None:return
        painter.save();color=QColor('#b69af3');pen=QPen(color,1,Qt.PenStyle.DashLine);pen.setCosmetic(True);painter.setPen(pen);color.setAlpha(24);painter.setBrush(color);painter.drawRect(self.selection);painter.restore()
    def begin_frame_edit(self,identity):
        if self.board.view_only or self.data() is None:return
        region=next((r for r in self.data().get('regions',[]) if r['id']==identity),None)
        if region is None:return
        self.clear();self.board.cancel_connection();self.board.quick_preview.hide()
        if not self.data().get('show_regions',True):self.toggle(True)
        if self.data().get('region_level_filter',0) not in (0,region.get('level',1)):self.set_level_filter(region.get('level',1))
        screen=self.board.mapFromScene(QRectF(*region['rect'])).boundingRect()
        if not self.board.viewport().rect().adjusted(20,50,-20,-20).contains(screen) or screen.width()<100 or screen.height()<80:
            self.board.fitInView(QRectF(*region['rect']),Qt.AspectRatioMode.KeepAspectRatio)
            self.board.scale(.8,.8);self.board.centerOn(QRectF(*region['rect']).center())
            self.board.set_zoom(self.board.transform().m11());self.board.window.update_zoom_display()
        from region_transform import RegionTransform
        self.frame_editor=RegionTransform(self,region)
    def end_frame_edit(self):
        editor=self.frame_editor
        if editor is not None:
            self.frame_editor=None;editor.cancel_pending();editor.hide();editor.deleteLater();self.board.setFocus();self.update_flags();self.board.viewport().update()

    def create(self):
        if self.board.view_only or self.selection is None:return
        rect=self.selection
        if rect.width()<1 or rect.height()<1:return
        region={'id':uuid.uuid4().hex,'name':'','color':'#86bc83','level':self.data().get('region_level_filter',0) or 1,'rect':[rect.x(),rect.y(),rect.width(),rect.height()]}
        dialog=RegionDialog(region,self.board)
        if dialog.exec()==QDialog.DialogCode.Accepted:
            self.board.history.commit();region.update(dialog.values());self.data().setdefault('regions',[]).append(region);self.board.window.boards.save();self.clear();self.update_flags();self.board.history.commit()
    def edit(self,identity):
        if self.board.view_only:return
        region=next((r for r in self.data().get('regions',[]) if r['id']==identity),None)
        if region is None:return
        dialog=RegionDialog(region,self.board)
        if dialog.exec()==QDialog.DialogCode.Accepted:
            self.board.history.commit();region.update(dialog.values());self.board.window.boards.save();self.update_flags();self.board.viewport().update();self.board.history.commit()
    def remove(self,identity):
        if self.board.view_only:return
        if self.selected_region==identity:self.selected_region=None;self.region_bar.hide()
        if self.frame_editor is not None and self.frame_editor.region['id']==identity:self.end_frame_edit()
        self.board.history.commit();self.data()['regions']=[r for r in self.data().get('regions',[]) if r['id']!=identity];self.board.window.boards.save();self.update_flags();self.board.viewport().update();self.board.history.commit()
    def toggle(self,enabled):
        if self.data() is None:return
        if not enabled:self.end_frame_edit()
        self.data()['show_regions']=bool(enabled);self.board.window.boards.save();self.update_flags();self.board.viewport().update()
    def visible(self,region):
        data=self.data()
        return bool(data and data.get('show_regions',True) and data.get('region_level_filter',0) in (0,region.get('level',1)))
    def set_level_filter(self,level):
        if self.data() is None:return
        self.end_frame_edit();self.data()['region_level_filter']=level
        self.board.window.boards.save();self.update_flags();self.board.viewport().update()
    def start_create(self):
        if self.data() is None or self.board.view_only:return
        if hasattr(self.board,'placement'):self.board.placement.cancel()
        self.clear();self.board.cancel_connection();self.board.quick_preview.hide();self.board.show_palette(None)
        region={'id':uuid.uuid4().hex,'name':'','color':'#86bc83','level':self.data().get('region_level_filter',0) or 1,'rect':[0,0,0,0]}
        from region_transform import RegionTransform
        self.frame_editor=RegionTransform(self,region,draft=True)
    def confirm_creation(self,region):
        if self.data() is None or self.board.view_only:return
        present={key:key in self.data() for key in ('regions','show_regions','region_level_filter')}
        self.board.history.commit();regions=self.data().setdefault('regions',[]);regions.append(dict(region))
        previous_show=self.data().get('show_regions',True);previous_filter=self.data().get('region_level_filter',0)
        self.data()['show_regions']=True
        if previous_filter not in (0,region['level']):self.data()['region_level_filter']=region['level']
        try:self.board.window.boards.save()
        except Exception as error:
            regions.pop();self.data()['show_regions']=previous_show;self.data()['region_level_filter']=previous_filter
            for key,existed in present.items():
                if not existed:self.data().pop(key,None)
            QMessageBox.warning(self.board,'Chưa lưu được khu vực',str(error));return
        self.end_frame_edit();self.update_flags();self.board.history.commit()
    def menu(self,position):
        data=self.data()
        if data is None:return
        menu=QMenu(self.board);show=menu.addAction('Hiện khu vực');show.setCheckable(True);show.setChecked(data.get('show_regions',True));show.toggled.connect(self.toggle)
        create=menu.addAction('＋ Tạo khu vực…',self.start_create);create.setEnabled(not self.board.view_only)
        filters=menu.addMenu('Hiển thị theo cấp')
        from PyQt6.QtGui import QActionGroup
        group=QActionGroup(filters);group.setExclusive(True)
        for level in range(6):
            action=filters.addAction('Tất cả các cấp' if level==0 else 'Chỉ cấp '+str(level));action.setCheckable(True);action.setChecked(data.get('region_level_filter',0)==level);group.addAction(action)
            action.triggered.connect(lambda checked=False,n=level:self.set_level_filter(n))
        menu.exec(position)
    def open_context(self,position,global_position):
        self.context_bypass=True
        try:self.board.contextMenuEvent(QContextMenuEvent(QContextMenuEvent.Reason.Mouse,position,global_position))
        finally:self.context_bypass=False
    def context(self,event):
        if self.context_bypass:return False
        if self.origin is not None or self.suppress_context:
            event.accept();return True
        return False
