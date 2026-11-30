"""Vault-owned inline images, Markdown dimensions and proportional resizing."""
import base64,html,os,re
from pathlib import Path
from urllib.parse import unquote,urlsplit,quote
from PyQt6.QtCore import Qt,QEvent,QObject,QUrl,QByteArray,QBuffer,QIODevice,QRectF,QTimer,QPointF
from PyQt6.QtGui import QImage,QImageReader,QTextCursor,QTextImageFormat,QTextDocument,QTextFormat,QPainter,QPen,QColor
from PyQt6.QtWidgets import (QWidget,QFrame,QFileDialog,QMessageBox,QDialog,QFormLayout,QSpinBox,QCheckBox,QDialogButtonBox)
from PyQt6 import sip


def set_context(view,root,note):
    view.image_root=Path(root).resolve() if root else None;view.image_note=note
    if root and note:view.document().setBaseUrl(QUrl.fromLocalFile(str((Path(root)/note).parent)+os.sep))

def image_source(fmt):
    size='|'+str(round(fmt.width())) if fmt.width()>0 else ''
    if size and fmt.height()>0:size+='x'+str(round(fmt.height()))
    return '![Ảnh'+size+'](<'+fmt.name()+'>)'

def decorate_images(document):
    block=document.firstBlock();updates=[]
    while block.isValid():
        it=block.begin()
        while not it.atEnd():
            fragment=it.fragment();it+=1
            if not fragment.isValid() or not fragment.charFormat().isImageFormat():continue
            fmt=fragment.charFormat().toImageFormat();alt=str(fmt.property(QTextFormat.Property.ImageAltText) or '')
            match=re.search(r'\|(\d+)(?:x(\d+))?$',alt)
            image=document.resource(QTextDocument.ResourceType.ImageResource,QUrl(fmt.name()))
            if not isinstance(image,QImage) and hasattr(image,'toImage'):image=image.toImage()
            if match:
                width=max(1,min(10000,int(match[1])));height=int(match[2]) if match[2] else round(image.height()*width/image.width()) if isinstance(image,QImage) and not image.isNull() else width
                fmt.setWidth(width);fmt.setHeight(max(1,min(10000,height)));fmt.setProperty(QTextFormat.Property.ImageAltText,alt[:match.start()]);updates.append((fragment.position(),fragment.length(),fmt))
            elif (fmt.width()<=0 or fmt.height()<=0) and isinstance(image,QImage) and not image.isNull():
                width=min(640,image.width());fmt.setWidth(width);fmt.setHeight(round(image.height()*width/image.width()));updates.append((fragment.position(),fragment.length(),fmt))
        block=block.next()
    for position,length,fmt in updates:
        cursor=QTextCursor(document);cursor.setPosition(position);cursor.setPosition(position+length,QTextCursor.MoveMode.KeepAnchor);cursor.setCharFormat(fmt)

def rewrite_image_sources(vault,text,source,mapped):
    def updated(raw):
        parsed=urlsplit(html.unescape(raw))
        if parsed.scheme or parsed.netloc:return raw
        path=os.path.normpath(os.path.join(str(Path(source).parent),unquote(parsed.path)))
        if not (vault.root/path).resolve().is_relative_to(vault.root.resolve()):return raw
        if mapped(source)==source and mapped(path)==path:return raw
        value=os.path.relpath(mapped(path),str(Path(mapped(source)).parent)).replace(os.sep,'/')
        return quote(value,safe='/@-._~')
    def markdown(match):
        raw=match[2];wrapped=raw.startswith('<');value=updated(raw[1:-1] if wrapped else raw)
        return '!['+match[1]+']('+('<'+value+'>' if wrapped else value)+')'
    text=re.sub(r'!\[([^\]\n]*)\]\((<[^>]+>|[^)\s]+)\)',markdown,text)
    return re.sub(r'(<img\b[^>]*?\bsrc=["\'])([^"\']+)(["\'])',lambda m:m[1]+html.escape(updated(m[2]),quote=True)+m[3],text,flags=re.I)

class ImageGrip(QWidget):
    def __init__(self,tools):
        super().__init__(tools.editor.viewport());self.tools=tools;self.setFixedSize(16,16);self.setCursor(Qt.CursorShape.SizeFDiagCursor);self.setFocusPolicy(Qt.FocusPolicy.StrongFocus);self.setToolTip('Kéo góc để đổi kích thước ảnh, giữ tỉ lệ');self.action=None;self.hide()
    def paintEvent(self,event):
        p=QPainter(self);p.setPen(QPen(QColor('#c5a7ff'),2));p.setBrush(QColor('#332c40'));p.drawRect(2,2,11,11)
    def mousePressEvent(self,event):
        if event.button()!=Qt.MouseButton.LeftButton:return
        self.original=self.tools.image_format();self.start=event.globalPosition();self.action=self.tools.editor.history_action('image-resize');self.action.__enter__();self.setFocus();event.accept()
    def mouseMoveEvent(self,event):
        if self.action:
            delta=event.globalPosition()-self.start;width=max(24,min(10000,self.original.width()+delta.x()));ratio=self.original.height()/max(1,self.original.width())
            self.tools.resize(width,round(width*ratio),record=False);event.accept()
    def finish(self,cancel=False):
        if self.action:
            if cancel:self.tools.apply_format(self.original)
            action=self.action;self.action=None;action.__exit__(None,None,None)
    def mouseReleaseEvent(self,event):
        if self.action:self.mouseMoveEvent(event);self.finish();event.accept()
    def keyPressEvent(self,event):
        if event.key()==Qt.Key.Key_Escape:self.finish(True);event.accept();return
        super().keyPressEvent(event)

class ImageTools(QObject):
    def __init__(self,editor):
        super().__init__(editor);self.editor=editor;self.cursor=None;self.outline=QFrame(editor.viewport());self.outline.setStyleSheet('QFrame {background:transparent;border:1px solid #b69af3;}');self.outline.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents);self.outline.hide();self.grip=ImageGrip(self)
        editor.verticalScrollBar().valueChanged.connect(self.reposition);editor.horizontalScrollBar().valueChanged.connect(self.reposition)
        editor.textChanged.connect(self.queue_reposition)
        editor.installEventFilter(self)
    def eventFilter(self,obj,event):
        if event.type()==QEvent.Type.Hide and self.grip.action:self.grip.finish()
        return False
    def queue_reposition(self):QTimer.singleShot(0,self.reposition)
    def store(self,image):
        root=getattr(self.editor,'image_root',None)
        if root is None:raise ValueError('Hãy mở ghi chú trong vault trước khi chèn ảnh.')
        if image.isNull():raise ValueError('Không đọc được tệp ảnh.')
        data=QByteArray();buffer=QBuffer(data);buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        if not image.save(buffer,'PNG'):raise ValueError('Không lưu được ảnh.')
        return 'data:image/png;base64,'+base64.b64encode(bytes(data)).decode('ascii')
    def insert(self,image):
        editor=self.editor
        try:name=self.store(image)
        except (ValueError,OSError) as error:QMessageBox.warning(editor,'Chưa chèn được ảnh',str(error));return False
        with editor.history_action('image-insert'):
            cursor=editor.textCursor();cursor.removeSelectedText()
            if cursor.positionInBlock()>0:cursor.insertBlock()
            fmt=QTextImageFormat();fmt.setName(name);width=min(image.width(),640,max(120,editor.viewport().width()-40));fmt.setWidth(width);fmt.setHeight(round(image.height()*width/image.width()))
            editor.document().addResource(QTextDocument.ResourceType.ImageResource,QUrl(name),image)
            cursor.insertImage(fmt);cursor.insertBlock();editor.setTextCursor(cursor)
        self.hide();return True
    def mime(self,source):
        if source.hasImage():
            value=source.imageData();image=value.toImage() if hasattr(value,'toImage') else QImage(value)
            self.insert(image);return True
        if source.hasUrls() and source.urls() and all(url.isLocalFile() and QImageReader(url.toLocalFile()).canRead() for url in source.urls()):
            with self.editor.history_action('images-insert'):
                for url in source.urls():self.insert(QImage(url.toLocalFile()))
            return True
        return False
    def choose_file(self):
        paths,_=QFileDialog.getOpenFileNames(self.editor,'Chèn ảnh vào ghi chú','','Ảnh (*.png *.jpg *.jpeg *.webp *.bmp *.gif);;Tất cả tệp (*)')
        if paths:
            with self.editor.history_action('images-insert'):
                for path in paths:self.insert(QImage(path))
    def image_format(self):
        if self.cursor is None or self.cursor.selectedText()!='\ufffc':return None
        fmt=self.cursor.charFormat()
        return fmt.toImageFormat() if fmt.isImageFormat() else None
    def rect(self,cursor,fmt):
        c=QTextCursor(cursor);c.setPosition(cursor.selectionStart());r=self.editor.cursorRect(c)
        return QRectF(r.left(),r.bottom()-fmt.height()+1,fmt.width(),fmt.height())
    def at(self,point):
        pos=self.editor.cursorForPosition(point).position()
        for index in (pos,pos-1):
            if index<0 or index>=self.editor.document().characterCount()-1:continue
            c=QTextCursor(self.editor.document());c.setPosition(index);c.setPosition(index+1,QTextCursor.MoveMode.KeepAnchor)
            fmt=c.charFormat()
            if fmt.isImageFormat() and self.rect(c,fmt.toImageFormat()).contains(QPointF(point)):return c
        return None
    def show(self,cursor):
        self.cursor=QTextCursor(cursor);self.editor.setTextCursor(self.cursor);self.reposition()
    def hide(self):
        self.cursor=None;self.outline.hide();self.grip.hide()
    def reposition(self,*_):
        if sip.isdeleted(self.editor):return
        fmt=self.image_format()
        if fmt is None or self.editor.isReadOnly() or not self.editor.isVisible():self.outline.hide();self.grip.hide();return
        rect=self.rect(self.cursor,fmt).toAlignedRect();self.outline.setGeometry(rect);self.outline.show();self.grip.move(rect.right()-8,rect.bottom()-8);self.grip.show();self.grip.raise_()
    def apply_format(self,fmt):
        if self.cursor is None:return
        self.cursor.setCharFormat(fmt);self.editor.setTextCursor(self.cursor);self.reposition()
    def resize(self,width,height,record=True):
        fmt=self.image_format()
        if fmt is None:return
        if record:
            with self.editor.history_action('image-resize'):self.resize(width,height,False)
            return
        fmt.setWidth(round(width));fmt.setHeight(round(height));self.apply_format(fmt)
    def resize_dialog(self):
        fmt=self.image_format()
        if fmt is None:return
        dialog=QDialog(self.editor);dialog.setWindowTitle('Kích thước ảnh');layout=QFormLayout(dialog);width=QSpinBox();height=QSpinBox()
        for field,value in ((width,fmt.width()),(height,fmt.height())):field.setRange(1,10000);field.setValue(round(value))
        width.setObjectName('imageWidth');height.setObjectName('imageHeight');lock=QCheckBox('Giữ tỉ lệ');lock.setChecked(True);ratio=fmt.height()/max(1,fmt.width())
        def changed(other,value):
            if lock.isChecked():blocked=other.blockSignals(True);other.setValue(max(1,round(value)));other.blockSignals(blocked)
        width.valueChanged.connect(lambda value:changed(height,value*ratio));height.valueChanged.connect(lambda value:changed(width,value/ratio))
        layout.addRow('Rộng (px)',width);layout.addRow('Cao (px)',height);layout.addRow(lock)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Save|QDialogButtonBox.StandardButton.Cancel);buttons.accepted.connect(dialog.accept);buttons.rejected.connect(dialog.reject);layout.addRow(buttons)
        if dialog.exec()==QDialog.DialogCode.Accepted:self.resize(width.value(),height.value())
    def remove(self):
        if self.image_format() is not None:
            with self.editor.history_action('image-delete'):self.cursor.removeSelectedText()
            self.hide()
