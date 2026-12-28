"""Selection actions and Markdown-backed comments for the note editor."""
import json
import math
import re

from PyQt6.QtCore import QEvent, QObject, QPoint, QRect, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QCursor, QTextCursor, QTextLayout, QTextOption
from PyQt6.QtWidgets import (QApplication, QFrame, QHBoxLayout, QMessageBox,
                             QPlainTextEdit, QPushButton, QTabBar, QTextEdit, QVBoxLayout, QWidget)

MARKER = re.compile(r'\n?<!-- vision-law-comments: (.*?) -->$', re.M)


def split_comments(source):
    match = MARKER.search(source)
    if not match:
        return source, []
    try:
        records = json.loads(match[1])
    except ValueError:
        return source, []
    if not isinstance(records, list):
        return source, []
    return source[:match.start()] + source[match.end():], records


def comment_suffix(records):
    if not records:
        return ''
    return '\n<!-- vision-law-comments: '+json.dumps(records,ensure_ascii=False).replace('-->','--\\u003e')+' -->'

class CommentField(QPlainTextEdit):
    PROMPT = 'Viết bình luận…'
    clicked = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setPlaceholderText(self.PROMPT)
        self.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
        self.setWordWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
        self.setObjectName('inlineCommentField')
        self.setStyleSheet('QPlainTextEdit#inlineCommentField { padding: 4px; }')

    def inputMethodEvent(self,event):
        composing=bool(event.preeditString())
        self.setPlaceholderText('' if composing else self.PROMPT)
        super().inputMethodEvent(event)

    def mousePressEvent(self,event):
        if event.button()==Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)

    def content_height(self,limit):
        viewport=self.maximumViewportSize()
        margin=self.document().documentMargin()
        width=max(1,viewport.width()-2*margin)
        height=max(0,self.height()-viewport.height())+2*margin
        font=self.document().defaultFont()
        option=self.document().defaultTextOption()
        block=self.document().firstBlock()
        while block.isValid() and height<limit:
            layout=QTextLayout(block.text() or ' ',font,self.viewport())
            layout.setTextOption(option)
            layout.beginLayout()
            while height<limit:
                line=layout.createLine()
                if not line.isValid():break
                line.setLineWidth(width)
                height+=line.height()
            layout.endLayout()
            block=block.next()
        return min(limit,max(48,math.ceil(height)+3))


class InlineComments(QObject):
    def __init__(self, editor):
        super().__init__(editor)
        self.editor = editor
        self.records = []
        self.active = None
        self.editing = False
        self.toolbar = QFrame(editor)
        self.popup = QFrame(editor)
        for frame in (self.toolbar, self.popup):
            frame.setObjectName('inlineNotePopup')
            frame.setStyleSheet('QFrame#inlineNotePopup {background:#292532; border:1px solid #675779; border-radius:6px;}')
            frame.hide()
        row = QHBoxLayout(self.toolbar)
        row.setContentsMargins(5, 4, 5, 4)
        row.setSpacing(3)
        for label, tip, marker in (
            ('B','In đậm','**'), ('I','In nghiêng','*'), ('U','Gạch chân','<u>'),
            ('Tô sáng','Tô sáng','=='), ('Bình luận','Bình luận',None),
        ):
            button = QPushButton(label)
            button.setToolTip(tip)
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            button.clicked.connect(lambda checked=False, m=marker: self.format(m))
            row.addWidget(button)
            if marker=='==':self.highlight_button=button

        layout = QVBoxLayout(self.popup)
        layout.setContentsMargins(8, 8, 8, 8)
        self.field = CommentField()
        self.field.setFixedHeight(75)
        self.field.textChanged.connect(self.resize_popup)
        self.field.clicked.connect(self.begin_edit)
        layout.addWidget(self.field)
        buttons = QHBoxLayout()
        self.delete = QPushButton('Xóa')
        self.delete.clicked.connect(lambda: self.save(remove=True))
        buttons.addWidget(self.delete)
        buttons.addStretch()
        self.close_button = QPushButton('Đóng')
        self.close_button.clicked.connect(self.request_close)
        buttons.addWidget(self.close_button)
        self.save_button = QPushButton('Lưu')
        self.save_button.clicked.connect(self.save)
        buttons.addWidget(self.save_button)
        layout.addLayout(buttons)
        self.leave_timer = QTimer(editor)
        self.leave_timer.setInterval(220)
        self.leave_timer.timeout.connect(self.dismiss_if_outside)
        editor.installEventFilter(self)
        editor.selectionChanged.connect(self.selection_changed)

    def restore(self, records, *, reset_ui=True):
        active_index=None
        if reset_ui:
            self.toolbar.hide()
            self.hide_popup()
        elif self.active is not None:
            active_index=next((i for i,(cursor,_) in enumerate(self.records)
                               if cursor is self.active[0]),None)
        self.records = []
        document = self.editor.document()
        plain = self.editor.visibleText()
        limit = document.characterCount()-1
        for record in records:
            if not isinstance(record,dict):
                continue
            start, end = record.get('start'), record.get('end')
            quote, body = record.get('quote'), record.get('body')
            if not isinstance(quote,str) or not quote or not isinstance(body,str):
                continue
            cursor = QTextCursor(document)
            if type(start) is int and type(end) is int and 0 <= start < end <= limit:
                cursor.setPosition(start)
                cursor.setPosition(end,QTextCursor.MoveMode.KeepAnchor)
            if cursor.selectedText().replace('\u2029','\n') != quote:
                positions=[len(plain[:match.start()].encode('utf-16-le'))//2
                           for match in re.finditer(re.escape(quote),plain)]
                if len(positions)>1 and type(start) is int:
                    positions.sort(key=lambda position:abs(position-start))
                    first,second=positions[:2]
                    if abs(first-start)<=24 and abs(second-start)>abs(first-start)+16:
                        positions=[first]
                if len(positions)!=1:
                    self.records.append((None,record))
                    continue
                start = positions[0]
                end = start+len(quote.encode('utf-16-le'))//2
                if end>limit:
                    self.records.append((None,record))
                    continue
                cursor.setPosition(start)
                cursor.setPosition(end,QTextCursor.MoveMode.KeepAnchor)
            self.records.append((cursor,body))
        if active_index is not None and active_index<len(self.records):
            cursor,body=self.records[active_index]
            if cursor is not None:self.active=(cursor,body)

    def suffix(self):
        records = []
        for cursor,body in self.records:
            if cursor is None:
                records.append(body)
            elif cursor.hasSelection():
                records.append({'start':cursor.selectionStart(),'end':cursor.selectionEnd(),
                                'quote':cursor.selectedText().replace('\u2029','\n'),'body':body})
        return comment_suffix(records)

    def accents(self):
        document=self.editor.document()
        tint=QColor(151,117,210,55)
        for cursor,_ in self.records:
            if cursor is None or not cursor.hasSelection():continue
            start,end=cursor.selectionStart(),cursor.selectionEnd()
            block=document.findBlock(start)
            while block.isValid() and block.position()<end:
                fragments=block.begin()
                while not fragments.atEnd():
                    fragment=fragments.fragment()
                    fragments+=1
                    left=max(start,fragment.position())
                    right=min(end,fragment.position()+fragment.length())
                    if not fragment.isValid() or left>=right:continue
                    brush=fragment.charFormat().background()
                    color=tint
                    if brush.style()!=Qt.BrushStyle.NoBrush and brush.color().alpha()>0:
                        # Qt replaces a fragment's background for extra selections.
                        base=brush.color()
                        color=QColor(*[round(original*.78+overlay*.22) for original,overlay in
                                       zip(base.getRgb()[:3],tint.getRgb()[:3])])
                    selection=QTextEdit.ExtraSelection()
                    selection.cursor=QTextCursor(document)
                    selection.cursor.setPosition(left)
                    selection.cursor.setPosition(right,QTextCursor.MoveMode.KeepAnchor)
                    selection.format.setBackground(color)
                    yield selection
                block=block.next()

    def selection_changed(self):
        if not self.editor.textCursor().hasSelection():
            self.toolbar.hide()

    def position(self, frame, point):
        frame.adjustSize()
        frame.move(max(0,min(point.x(),self.editor.width()-frame.width())),
                   max(0,min(point.y(),self.editor.height()-frame.height())))
        frame.show()
        frame.raise_()

    def show_toolbar(self):
        cursor = self.editor.textCursor()
        if self.editor.isReadOnly() or not cursor.hasSelection():
            self.toolbar.hide()
            return
        label='Bỏ tô sáng' if self.editor.selection_has_highlight() else 'Tô sáng'
        self.highlight_button.setText(label)
        self.highlight_button.setToolTip(label)
        rect = self.editor.cursorRect(cursor)
        point = self.editor.viewport().mapTo(self.editor,rect.topLeft())
        self.toolbar.adjustSize()
        y = point.y()-self.toolbar.height()-5
        if y < 0:
            y = point.y()+rect.height()+5
        self.position(self.toolbar,QPoint(point.x(),y))

    def format(self, marker):
        self.toolbar.hide()
        if self.editor.isReadOnly() or not self.editor.textCursor().hasSelection():
            return
        if marker:
            self.editor.wrap(marker)
            self.show_toolbar()
        else:
            cursor = self.editor.textCursor()
            position = self.editor.viewport().mapTo(self.editor,self.editor.cursorRect(cursor).bottomLeft())
            self.show_popup(cursor,None,position)

    def hover(self, point):
        if self.toolbar.isVisible():
            return
        if self.popup.isVisible():
            return
        for cursor,body in self.records:
            if self.hits_comment(cursor,point):
                self.show_popup(cursor,body,self.editor.viewport().mapTo(self.editor,point)+QPoint(3,8))
                return

    def hits_comment(self,cursor,point):
        if cursor is None or not self.editor.viewport().rect().contains(point):
            return False
        hit=self.editor.cursorForPosition(point)
        rect=self.editor.cursorRect(hit)
        return (cursor.selectionStart()<=hit.position()<=cursor.selectionEnd()
                and rect.top()<=point.y()<=rect.bottom() and abs(rect.x()-point.x())<=14)

    def begin_edit(self):
        if self.active is None or self.editor.isReadOnly() or self.editing:
            return
        self.editing=True
        QApplication.instance().installEventFilter(self)
        self.update_popup_mode()

    def update_popup_mode(self):
        self.field.setReadOnly(not self.editing or self.editor.isReadOnly())
        self.save_button.setVisible(self.editing)
        self.close_button.setVisible(self.editing)
        self.delete.setVisible(self.editing and self.active is not None and self.active[1] is not None)
        self.resize_popup()

    def eventFilter(self,obj,event):
        if obj is self.editor and self.editing:
            if event.type()==QEvent.Type.Hide:
                QApplication.instance().removeEventFilter(self)
            elif event.type()==QEvent.Type.Show:
                QApplication.instance().installEventFilter(self)
        if (event.type()==QEvent.Type.MouseButtonPress and self.editing and self.popup.isVisible()
                and isinstance(obj,QWidget) and obj.window() is self.editor.window()
                and obj is not self.popup and not self.popup.isAncestorOf(obj)):
            parent=obj
            while parent is not None:
                if isinstance(parent,QTabBar):return False
                parent=parent.parentWidget()
            if not self.request_close():return True
        return super().eventFilter(obj,event)

    def request_close(self):
        if self.active is not None and self.editing:
            original=self.active[1] or ''
            body=self.field.toPlainText().strip()
            if body!=original:
                buttons=QMessageBox.StandardButton
                result=QMessageBox.question(self.popup,'Lưu bình luận?',
                    'Bạn có muốn lưu thay đổi trong bình luận này không?',
                    buttons.Save|buttons.Discard|buttons.Cancel,buttons.Save)
                if result==buttons.Save:
                    self.save()
                    return not self.editing
                if result!=buttons.Discard:
                    self.field.setFocus()
                    return False
        self.hide_popup()
        return True

    def show_popup(self, cursor, body, point):
        self.active = (cursor,body)
        self.popup_anchor = point
        self.field.setPlaceholderText(self.field.PROMPT)
        self.field.setPlainText(body or '')
        self.field.document().setModified(False)
        if body is None:self.begin_edit()
        else:self.update_popup_mode()
        self.popup.show()
        self.popup.raise_()
        self.resize_popup()
        if body is None:
            self.field.setFocus()
        self.leave_timer.start(220)

    def resize_popup(self):
        if self.active is None:
            return
        viewport=self.editor.viewport()
        area=QRect(viewport.mapTo(self.editor,viewport.rect().topLeft()),viewport.size()).adjusted(4,4,-4,-4)
        self.popup.setFixedWidth(min(350,area.width()))
        self.popup.layout().activate()
        chrome=self.popup.sizeHint().height()-self.field.height()
        max_field_height=max(1,min(340,int(area.height()*.6),area.height()-chrome))
        self.field.setFixedHeight(self.field.content_height(max_field_height))
        self.popup.adjustSize()
        anchor=self.popup_anchor
        x=max(area.left(),min(anchor.x(),area.right()-self.popup.width()+1))
        y=anchor.y()
        if y+self.popup.height()>area.bottom()+1:
            y=anchor.y()-self.popup.height()-self.editor.fontMetrics().height()-10
        y=max(area.top(),min(y,area.bottom()-self.popup.height()+1))
        self.popup.move(x,y)

    def dismiss_if_outside(self):
        if self.active is None or self.editing:
            return
        position=QCursor.pos()
        if self.popup.geometry().adjusted(-8,-14,8,8).contains(self.editor.mapFromGlobal(position)):
            return
        if self.hits_comment(self.active[0],self.editor.viewport().mapFromGlobal(position)):
            return
        self.hide_popup()

    def hide_popup(self):
        self.active = None
        self.end_edit()
        self.popup.hide()
        self.leave_timer.stop()

    def end_edit(self):
        if self.editing:
            QApplication.instance().removeEventFilter(self)
            self.editing=False

    def save(self, checked=False, *, remove=False):
        if self.commit_draft(remove=remove):
            if remove:self.hide_popup()
            else:
                self.end_edit()
                self.update_popup_mode()
                self.leave_timer.start(600)
            self.editor.setFocus()

    def commit_draft(self, *, remove=False):
        if self.editor.isReadOnly() or self.active is None:
            return
        cursor, old = self.active
        body = self.field.toPlainText().strip()
        if not cursor.hasSelection() or (not remove and not body):
            return
        if not remove and body==old:
            return True
        with self.editor.history_action('command'):
            if old is not None:
                self.records.remove((cursor,old))
            if not remove:
                self.active=(QTextCursor(cursor),body)
                self.records.append(self.active)
            else:self.active=None
            self.editor._dirty = True
            self.editor._source_cache = None
            from markdown_links import apply_accents
            apply_accents(self.editor)
        self.field.document().setModified(False)
        self.editor._loading = True
        try:
            self.editor.textChanged.emit()
        finally:
            self.editor._loading = False
        return True
