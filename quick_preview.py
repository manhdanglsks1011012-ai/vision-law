"""Non-modal, scrollable note preview anchored to a selected board card."""
import re
from PyQt6.QtCore import Qt,QPoint,QRect,QEvent
from PyQt6.QtWidgets import QFrame,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QTextBrowser,QApplication,QToolTip
from card_visuals import META,details
from portable_refs import strip_references
from reading_view import render_markdown
class PreviewBrowser(QTextBrowser):
    def mousePressEvent(self,event):
        self.setFocus(Qt.FocusReason.MouseFocusReason);super().mousePressEvent(event);event.accept()
    def mouseMoveEvent(self,event):
        super().mouseMoveEvent(event);event.accept()
    def mouseReleaseEvent(self,event):
        super().mouseReleaseEvent(event);event.accept()
    def wheelEvent(self,event):
        super().wheelEvent(event)
        # QTextBrowser ignores the wheel at its ends; contain it within the preview.
        event.accept()
    def viewportEvent(self,event):
        if event.type()==QEvent.Type.NativeGesture:
            event.accept();return True
        return super().viewportEvent(event)

class QuickPreview(QFrame):
    def __init__(self,board):
        super().__init__(board.viewport());self.board=board;self.name=None
        self.setObjectName('quickNotePreview');self.setStyleSheet('QFrame#quickNotePreview {background:#242229; border:1px solid #655572; border-radius:8px;}')
        self.resize(560,370);self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        layout=QVBoxLayout(self);row=QHBoxLayout();self.title=QLabel();self.title.setWordWrap(True);row.addWidget(self.title,1)
        copy=QPushButton('⧉');copy.setFixedWidth(27);copy.setFocusPolicy(Qt.FocusPolicy.NoFocus);copy.setToolTip('Sao chép phần đã chọn; nếu chưa chọn thì sao chép toàn bộ nội dung');copy.clicked.connect(self.copy_content);row.addWidget(copy);self.copy_button=copy
        self.title.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        close=QPushButton('×');close.setFixedWidth(25);close.clicked.connect(self.hide);row.addWidget(close);layout.addLayout(row)
        self.summary=QLabel();self.summary.setWordWrap(True);self.summary.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse);layout.addWidget(self.summary)
        self.body=PreviewBrowser();self.body.setOpenLinks(False);self.body.anchorClicked.connect(lambda url:__import__('markdown_links').follow_link(self.board.window,self.name,url,self.body));self.body.setFocusPolicy(Qt.FocusPolicy.StrongFocus);self.body.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction);layout.addWidget(self.body,1);self.hide()
        board.viewport().installEventFilter(self)
    def has_reader_focus(self):
        widget=QApplication.focusWidget()
        return widget is self or (widget is not None and self.isAncestorOf(widget))
    def copy_content(self):
        if self.body.textCursor().hasSelection():self.body.copy()
        else:QApplication.clipboard().setText(self.body.toPlainText())
        self.body.setFocus(Qt.FocusReason.OtherFocusReason)
    def wheelEvent(self,event):
        event.accept()
    def mousePressEvent(self,event):event.accept()
    def mouseMoveEvent(self,event):event.accept()
    def mouseReleaseEvent(self,event):event.accept()
    def eventFilter(self,obj,event):
        if event.type()==QEvent.Type.Resize and self.isVisible() and obj is self.board.viewport():self.reposition()
        return super().eventFilter(obj,event)
    def show_note(self,name):
        self.name=name;w=self.board.window
        try:
            text=w.vault.read(name)[0];title,summary=details(text,name)
            doc=w.documents.get(name)
            if doc:
                title=doc.title_field.text();summary=doc.summary_field.text();body=doc.input.toPlainText()
            else:body=META.sub('',strip_references(text));body=re.sub(r'^# +[^\n]+\n\n?','',body,count=1)
            self.title.setText(title);self.title.setStyleSheet('font-size:18px;font-weight:600;');self.summary.setText(summary);self.summary.setVisible(bool(summary))
            from live_editor import hide_wikilinks
            from note_images import set_context
            set_context(self.body,w.vault.root,name)
            render_markdown(self.body,hide_wikilinks(body)[0]);self.reposition()
            panel=self.board.pipe_preview_panel
            panel.dismiss.stop()
            panel.hide()
            QToolTip.hideText()
            self.show();self.raise_()
        except OSError:self.hide()
    def reposition(self):
        card=self.board.cards.get(self.name)
        if card is None:self.hide();return
        from preview_placement import placement
        viewport=self.board.viewport();area=viewport.rect().adjusted(6,6,-6,-6)
        card_rect=self.board.mapFromScene(card.mapRectToScene(card.rect())).boundingRect().adjusted(-8,-8,8,8)
        palette=None
        if self.board.palette is not None and self.board.palette.isVisible():
            palette=self.board.mapFromScene(self.board.palette.sceneBoundingRect()).boundingRect().adjusted(-10,-10,10,10)
        others=[self.board.mapFromScene(other.mapRectToScene(other.rect())).boundingRect() for other in self.board.cards.values() if other is not card]
        rect=placement(area,card_rect,palette,others)
        self.setFixedWidth(rect.width());self.resize(rect.width(),rect.height());self.move(rect.topLeft())
