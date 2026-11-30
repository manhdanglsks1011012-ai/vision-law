"""Lightweight native drag preview and animated folder drop feedback."""
from PyQt6.QtCore import Qt,QVariantAnimation,QEasingCurve,QRectF
from PyQt6.QtGui import QPainter,QColor,QPen,QPixmap,QFont,QFontMetrics
from PyQt6.QtWidgets import QWidget
from icons import icon
MIME='application/x-vision-law-explorer'

class DropHint(QWidget):
    def __init__(self,tree):
        super().__init__(tree.viewport());self.tree=tree;self.folder=None;self.destination=None;self.valid=True;self.success=False;self.opacity=0.;self.row_rect=None
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents);self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground);self.setStyleSheet('background:transparent;')
        self.animation=QVariantAnimation(self);self.animation.setEasingCurve(QEasingCurve.Type.OutCubic);self.animation.valueChanged.connect(self.change);self.animation.finished.connect(self.finished)
        self.slide=QVariantAnimation(self);self.slide.setDuration(170);self.slide.setEasingCurve(QEasingCurve.Type.OutCubic);self.slide.valueChanged.connect(self.slide_row);self.hide()
    def slide_row(self,value):self.row_rect=value;self.update()
    def target_rect(self):
        item=self.tree.window.tree_items.get(self.destination) if self.destination else self.tree.window.folder_items.get(self.folder)
        rect=self.tree.visualItemRect(item) if item is not None else self.rect().adjusted(5,self.height()-35,-5,-5)
        return QRectF(4,rect.top()+1,max(1,self.width()-8),max(25,rect.height()-2))
    def change(self,value):self.opacity=float(value);self.update()
    def finished(self):
        if self.opacity<.01:self.hide()
    def show_target(self,folder,valid=True,destination=None,success=False):
        changed=(self.folder,self.valid,self.destination,self.success)!=(folder,valid,destination,success)
        self.folder=folder;self.valid=valid;self.destination=destination;self.success=success;self.setGeometry(self.tree.viewport().rect());self.show();self.raise_()
        target=self.target_rect()
        if changed:
            self.slide.stop();self.slide.setStartValue(self.row_rect or target);self.slide.setEndValue(target);self.slide.start()
        if success:self.animation.stop();self.opacity=1.
        elif changed or self.opacity==0:
            self.animation.stop();self.animation.setDuration(160);self.animation.setStartValue(self.opacity);self.animation.setEndValue(1.);self.animation.start()
        self.update()
    def clear(self,fade=False):
        opacity=self.opacity;self.animation.stop()
        if fade:self.animation.setDuration(650);self.animation.setStartValue(opacity);self.animation.setEndValue(0.);self.animation.start()
        else:self.slide.stop();self.row_rect=None;self.opacity=0.;self.hide()
    def paintEvent(self,event):
        rect=self.row_rect or self.target_rect()
        item=self.tree.window.tree_items.get(self.destination) if self.destination else self.tree.window.folder_items.get(self.folder)
        painter=QPainter(self);painter.setRenderHint(QPainter.RenderHint.Antialiasing);painter.setOpacity(self.opacity)
        color=QColor('#80dba8' if self.success else '#aa8af4' if self.valid else '#e77777')
        fill=QColor(color);fill.setAlpha(40);painter.setBrush(fill);painter.setPen(QPen(color,1.5));painter.drawRoundedRect(rect,5,5)
        painter.setPen(color);painter.drawText(rect.adjusted(7,0,-9,0),Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter,'✓' if self.success else '↳' if self.valid else '×')
        if item is None:painter.drawText(rect.adjusted(10,0,-30,0),Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter,'Gốc vault')

def drag_pixmap(item,relative):
    font=QFont('Sans Serif',10);metrics=QFontMetrics(font);width=min(310,max(185,metrics.horizontalAdvance(item.text(0))+65))
    pixmap=QPixmap(width,58);pixmap.fill(Qt.GlobalColor.transparent);painter=QPainter(pixmap);painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(QPen(QColor('#a88bfa'),1));painter.setBrush(QColor(43,38,52,242));painter.drawRoundedRect(QRectF(1,1,width-2,56),8,8)
    icon('note' if relative.endswith('.md') else 'board' if relative.endswith('.vlaw') else 'folder').paint(painter,12,11,21,21)
    painter.setFont(font);painter.setPen(QColor('#eee8fa'));painter.drawText(43,24,metrics.elidedText(item.text(0),Qt.TextElideMode.ElideRight,width-55))
    font.setPointSize(8);painter.setFont(font);painter.setPen(QColor('#b6a8cc'));painter.drawText(43,43,QFontMetrics(font).elidedText('Thả vào bảng để thêm · vào thư mục để chuyển' if relative.endswith('.md') else 'Thả vào thư mục để di chuyển',Qt.TextElideMode.ElideRight,width-55));painter.end();return pixmap
