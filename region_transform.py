"""Screen-sized Word-style handles for resizing a saved board region."""
from PyQt6.QtCore import Qt,QRectF,QPointF
from PyQt6.QtGui import QPainter,QPen,QColor
from PyQt6.QtWidgets import QWidget,QPushButton,QLabel,QHBoxLayout,QFrame,QMessageBox,QLineEdit,QComboBox,QColorDialog

class RegionTransform(QWidget):
    def __init__(self,manager,region,draft=False):
        super().__init__(manager.board.viewport());self.manager=manager;self.board=manager.board;self.region=region;self.drag=None
        self.draft=draft;self.has_rect=not draft
        self.setObjectName('regionTransform');self.setStyleSheet('QWidget#regionTransform {background:transparent;}')
        self.setMouseTracking(True);self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        self.toolbar=QFrame(self);self.toolbar.setStyleSheet('QFrame {background:#29252f;border:1px solid #a88bfa;border-radius:5px;} QLabel {border:none;color:#e2dbea;}')
        row=QHBoxLayout(self.toolbar);row.setContentsMargins(8,5,5,5)
        if draft:
            self.name=QLineEdit();self.name.setPlaceholderText('Tên khu vực…');self.name.setFixedWidth(180);row.addWidget(self.name)
            self.level=QComboBox();self.level.addItems(['Cấp '+str(i) for i in range(1,6)]);self.level.setCurrentIndex(region.get('level',1)-1);row.addWidget(self.level)
            self.color_button=QPushButton('Màu');self.color_button.clicked.connect(self.choose_color);row.addWidget(self.color_button)
            self.done=QPushButton('Xác nhận');self.done.clicked.connect(self.confirm);self.done.setEnabled(False);row.addWidget(self.done)
            cancel=QPushButton('Hủy');cancel.clicked.connect(manager.end_frame_edit);row.addWidget(cancel)
            self.name.textChanged.connect(self.update_confirm)
            self.name.returnPressed.connect(self.confirm)
        else:
            row.addWidget(QLabel('Kéo góc/cạnh để đổi kích thước · Kéo bên trong để di chuyển khung'))
            done=QPushButton('Xong');done.clicked.connect(manager.end_frame_edit);row.addWidget(done)
        self.setGeometry(self.parentWidget().rect());self.show();self.raise_();self.setFocus();self.reposition()
    def reposition(self):
        self.setGeometry(self.parentWidget().rect());self.toolbar.adjustSize();self.toolbar.move(max(0,(self.width()-self.toolbar.width())//2),8);self.update()
    def screen_rect(self):return QRectF(self.board.mapFromScene(QRectF(*self.region['rect'])).boundingRect())
    def handles(self):
        r=self.screen_rect();x,y=r.center().x(),r.center().y()
        return {'nw':r.topLeft(),'n':QPointF(x,r.top()),'ne':r.topRight(),'e':QPointF(r.right(),y),'se':r.bottomRight(),'s':QPointF(x,r.bottom()),'sw':r.bottomLeft(),'w':QPointF(r.left(),y)}
    def hit(self,point):
        if not self.has_rect:return None
        for key,center in self.handles().items():
            if QRectF(center.x()-8,center.y()-8,16,16).contains(point):return key
        return 'move' if self.screen_rect().contains(point) else None
    def paintEvent(self,event):
        if not self.has_rect:
            painter=QPainter(self);painter.setPen(QColor('#c5a7ff'));painter.drawText(self.rect().adjusted(20,60,-20,-20),Qt.AlignmentFlag.AlignTop|Qt.AlignmentFlag.AlignHCenter,'Giữ chuột trái và kéo để vẽ khu vực · Esc để hủy');return
        painter=QPainter(self);painter.setRenderHint(QPainter.RenderHint.Antialiasing);painter.setPen(QPen(QColor('#c5a7ff'),2,Qt.PenStyle.DashLine));painter.setBrush(Qt.BrushStyle.NoBrush);painter.drawRect(self.screen_rect())
        if self.draft:
            color=QColor(self.region['color']);color.setAlpha(35);painter.fillRect(self.screen_rect(),color)
        painter.setPen(QPen(QColor('#c5a7ff'),1.5));painter.setBrush(QColor('#29252f'))
        for center in self.handles().values():painter.drawRoundedRect(QRectF(center.x()-5,center.y()-5,10,10),2,2)
    def mousePressEvent(self,event):
        if event.button()!=Qt.MouseButton.LeftButton:event.accept();return
        key=self.hit(event.position())
        if self.draft and key is None:key='draw'
        if key is None:self.manager.end_frame_edit();event.accept();return
        if not self.draft:self.board.history.commit();self.board.history.tim.stop();self.board.window.layout_timer.stop()
        self.drag=(key,self.board.mapToScene(event.position().toPoint()),QRectF(*self.region['rect']));event.accept()
    def mouseMoveEvent(self,event):
        if self.drag:
            key,start,original=self.drag;delta=self.board.mapToScene(event.position().toPoint())-start;r=QRectF(original)
            if key=='draw':r=QRectF(start,self.board.mapToScene(event.position().toPoint())).normalized();self.has_rect=True
            elif key=='move':r.translate(delta)
            else:
                minimum=32
                if 'w' in key:r.setLeft(min(original.right()-minimum,original.left()+delta.x()))
                if 'e' in key:r.setRight(max(original.left()+minimum,original.right()+delta.x()))
                if 'n' in key:r.setTop(min(original.bottom()-minimum,original.top()+delta.y()))
                if 's' in key:r.setBottom(max(original.top()+minimum,original.bottom()+delta.y()))
            self.region['rect']=[r.x(),r.y(),r.width(),r.height()];self.board.viewport().update();self.manager.update_flags();self.update()
            if self.draft:self.update_confirm()
            event.accept();return
        key=self.hit(event.position());cursor={'nw':Qt.CursorShape.SizeFDiagCursor,'se':Qt.CursorShape.SizeFDiagCursor,'ne':Qt.CursorShape.SizeBDiagCursor,'sw':Qt.CursorShape.SizeBDiagCursor,'n':Qt.CursorShape.SizeVerCursor,'s':Qt.CursorShape.SizeVerCursor,'e':Qt.CursorShape.SizeHorCursor,'w':Qt.CursorShape.SizeHorCursor,'move':Qt.CursorShape.SizeAllCursor}
        self.setCursor(cursor.get(key,Qt.CursorShape.ArrowCursor));event.accept()
    def mouseReleaseEvent(self,event):
        if event.button()==Qt.MouseButton.LeftButton and self.drag:
            self.mouseMoveEvent(event);_,_,original=self.drag
            if self.draft:self.drag=None;self.update_confirm();event.accept();return
            try:self.board.window.boards.save()
            except Exception as error:
                self.region['rect']=[original.x(),original.y(),original.width(),original.height()];self.drag=None;self.manager.update_flags();self.update();QMessageBox.warning(self,'Chưa lưu được khu vực',str(error));return
            self.drag=None;self.board.history.commit()
        event.accept()
    def cancel_pending(self):
        if self.drag:
            _,_,r=self.drag;self.region['rect']=[r.x(),r.y(),r.width(),r.height()];self.drag=None;self.board.viewport().update()
    def keyPressEvent(self,event):
        if self.draft:
            if event.key()==Qt.Key.Key_Escape:self.manager.end_frame_edit();event.accept();return
            if event.key() in (Qt.Key.Key_Return,Qt.Key.Key_Enter):self.confirm();event.accept();return
            if event.modifiers()&Qt.KeyboardModifier.ControlModifier and event.key() in (Qt.Key.Key_Z,Qt.Key.Key_Y):event.accept();return
        if event.key() in (Qt.Key.Key_Escape,Qt.Key.Key_Return,Qt.Key.Key_Enter):self.manager.end_frame_edit();event.accept();return
        self.board.keyPressEvent(event)
    def wheelEvent(self,event):self.board.wheelEvent(event);self.reposition()
    def contextMenuEvent(self,event):event.accept()
    def update_confirm(self,*_):
        self.done.setEnabled(bool(self.name.text().strip()) and self.has_rect and self.region['rect'][2]>=32 and self.region['rect'][3]>=32 and self.drag is None)
    def choose_color(self):
        color=QColorDialog.getColor(QColor(self.region['color']),self,'Chọn màu khu vực')
        if color.isValid():self.region['color']=color.name();self.color_button.setStyleSheet('background:'+color.name()+';');self.update()
    def confirm(self):
        self.update_confirm()
        if not self.done.isEnabled():return
        self.region.update(name=self.name.text().strip(),level=self.level.currentIndex()+1)
        self.manager.confirm_creation(self.region)
