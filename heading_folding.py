"""Display-only heading sizes and nested folding for editable/reading documents."""
import re
from PyQt6.QtCore import QObject,QEvent,Qt,QRectF,QTimer
from PyQt6 import sip
from PyQt6.QtGui import QTextCursor,QTextCharFormat,QTextFormat,QTextLength,QPainter,QColor,QFontMetricsF
from PyQt6.QtWidgets import QWidget
from markdown_links import RAW

def heading_level(block):
    if block.blockFormat().property(RAW):
        match=re.match(r'^ {0,3}(#{1,6})[ \t]+',block.text())
        return len(match[1]) if match else 0
    return block.blockFormat().headingLevel()

def base_size(view):
    font=view.document().defaultFont()
    return font.pointSizeF() if font.pointSizeF()>0 else (font.pixelSize()*72/view.logicalDpiY() if font.pixelSize()>0 else 10)

def style_headings(view):
    document=view.document();base=base_size(view)
    blocked=view.blockSignals(True);modified=document.isModified()
    try:
        block=document.firstBlock()
        while block.isValid():
            if heading_level(block):
                it=block.begin();ranges=[]
                while not it.atEnd():
                    fragment=it.fragment();it+=1
                    if fragment.isValid() and (abs(fragment.charFormat().fontPointSize()-base*1.2)>.01 or fragment.charFormat().hasProperty(QTextFormat.Property.FontSizeAdjustment)):ranges.append((fragment.position(),fragment.length(),QTextCharFormat(fragment.charFormat())))
                for start,length,fmt in ranges:
                    c=QTextCursor(document);c.setPosition(start);c.setPosition(start+length,QTextCursor.MoveMode.KeepAnchor)
                    fmt.clearProperty(QTextFormat.Property.FontSizeAdjustment);fmt.setFontPointSize(base*1.2);c.setCharFormat(fmt)
            block=block.next()
    finally:document.setModified(modified);view.blockSignals(blocked)

def install(view):
    if not hasattr(view,'heading_folding'):view.heading_folding=HeadingFolding(view)
    style_headings(view)
    view.heading_folding.refresh()

class HeadingFolding(QObject):
    def __init__(self,view):
        super().__init__(view);self.view=view;self.viewport=view.viewport();self.collapsed=[];self.hits=[];self.pressed=False;self.table_formats=[]
        view.document().setDocumentMargin(24)
        self.gutter=QWidget(view.viewport())
        self.gutter.setStyleSheet('background:transparent;');self.gutter.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground);self.gutter.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents);self.gutter.installEventFilter(self)
        view.installEventFilter(self);view.viewport().installEventFilter(self);view.verticalScrollBar().valueChanged.connect(self.repaint)
        view.textChanged.connect(self.refresh)
        self.style_timer=QTimer(self);self.style_timer.setSingleShot(True);self.style_timer.timeout.connect(lambda:style_headings(self.view))
        self.timer=QTimer(self);self.timer.setSingleShot(True);self.timer.timeout.connect(self.repaint)
    def repaint(self,*_):
        if not hasattr(self,'view') or not hasattr(self,'gutter'):return
        if sip.isdeleted(self.view) or sip.isdeleted(self.gutter):return
        self.gutter.setGeometry(self.viewport.rect());self.gutter.raise_();self.gutter.update()
    def refresh(self,*_):
        self.collapsed=[b for b in self.collapsed if b.isValid() and heading_level(b)]
        self.apply();self.timer.start(0)
    def descendants(self,block):
        level=heading_level(block);b=block.next();result=[]
        while b.isValid() and (not heading_level(b) or heading_level(b)>level):result.append(b);b=b.next()
        return result
    def apply(self):
        hidden=set()
        for block in self.collapsed:hidden.update(b.blockNumber() for b in self.descendants(block))
        document=self.view.document();b=document.firstBlock();changed=False
        while b.isValid():
            visible=b.blockNumber() not in hidden
            if b.isVisible()!=visible:b.setVisible(visible);b.setLineCount(1 if visible else 0);changed=True
            b=b.next()
        from reading_view import document_tables
        self.table_formats=[(table,fmt) for table,fmt in self.table_formats if not sip.isdeleted(table)]
        blocked=self.view.blockSignals(True);modified=document.isModified()
        try:
            for table in document_tables(document):
                saved=next((fmt for candidate,fmt in self.table_formats if candidate==table),None)
                hide=table.firstCursorPosition().blockNumber() in hidden and table.lastCursorPosition().blockNumber() in hidden
                if hide:
                    if saved is None:self.table_formats.append((table,table.format()))
                    fmt=table.format();fmt.setBorder(0);fmt.setCellPadding(0);fmt.setCellSpacing(0);fmt.setTopMargin(0);fmt.setBottomMargin(0);fmt.setHeight(QTextLength(QTextLength.Type.FixedLength,0));table.setFormat(fmt)
                elif saved is not None:
                    table.setFormat(saved);self.table_formats=[(candidate,fmt) for candidate,fmt in self.table_formats if candidate!=table]
        finally:document.setModified(modified);self.view.blockSignals(blocked)
        if changed:document.markContentsDirty(0,document.characterCount());self.viewport.update()
        self.repaint()
    def toggle(self,block,all_children=False):
        if hasattr(self.view,'refresh_cursor_blocks'):
            self.view.clearFocus();self.view.refresh_cursor_blocks()
        if all_children:
            children=self.descendants(block);self.collapsed=[b for b in self.collapsed if b!=block and b not in children]
        elif block in self.collapsed:self.collapsed.remove(block)
        else:
            self.collapsed.append(block)
            c=self.view.textCursor()
            if c.block() in self.descendants(block):c=QTextCursor(block);c.movePosition(QTextCursor.MoveOperation.EndOfBlock);self.view.setTextCursor(c)
        self.apply()
    def paint(self):
        painter=QPainter(self.gutter);painter.setRenderHint(QPainter.RenderHint.Antialiasing);self.hits=[]
        document=self.view.document();b=document.firstBlock();scroll=self.view.verticalScrollBar().value()
        while b.isValid():
            if b.isVisible() and heading_level(b):
                rect=document.documentLayout().blockBoundingRect(b).translated(-self.view.horizontalScrollBar().value(),-scroll)
                if rect.bottom()>=0 and rect.top()<self.gutter.height():
                    hit=QRectF(max(0,rect.left()-20),rect.top(),18,22);folded=b in self.collapsed
                    painter.setPen(QColor('#a88bfa' if folded else '#99939f'));painter.drawText(hit,Qt.AlignmentFlag.AlignCenter,'▸' if folded else '▾');self.hits.append((hit,b,False))
                    if folded:
                        # Keep the expand-all control at the end of the heading's visible text.
                        metrics=QFontMetricsF(self.view.font())
                        x=min(self.gutter.width()-30,rect.left()+metrics.horizontalAdvance(b.text())*1.2+12)
                        more=QRectF(x,rect.top(),28,22);painter.drawText(more,Qt.AlignmentFlag.AlignCenter,'…');self.hits.append((more,b,True))
            b=b.next()
        painter.end()
    def eventFilter(self,obj,event):
        view=getattr(self,'view',None)
        if view is None or sip.isdeleted(view):return False
        if obj is self.view and event.type() in (QEvent.Type.FontChange,QEvent.Type.StyleChange):self.style_timer.start(0)
        if obj is self.gutter and event.type()==QEvent.Type.Paint:self.paint();return True
        if obj is self.viewport:
            if event.type()==QEvent.Type.MouseButtonPress and event.button()==Qt.MouseButton.LeftButton:
                for rect,block,all_children in self.hits:
                    if rect.contains(event.position()):self.pressed=True;self.toggle(block,all_children);return True
            if event.type()==QEvent.Type.MouseButtonRelease and self.pressed:self.pressed=False;return True
            if event.type() in (QEvent.Type.Resize,QEvent.Type.Paint):self.timer.start(0) if event.type()==QEvent.Type.Resize else None
        return False
