"""Non-modal, scrollable note preview anchored to a selected board card."""
import re
from PyQt6.QtCore import Qt,QPoint
from PyQt6.QtWidgets import QFrame,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QTextBrowser
from card_visuals import META,details
from portable_refs import strip_references
from reading_view import render_markdown
class QuickPreview(QFrame):
    def __init__(self,board):
        super().__init__(board.viewport());self.board=board;self.name=None
        self.setObjectName('quickNotePreview');self.setStyleSheet('QFrame#quickNotePreview {background:#242229; border:1px solid #655572; border-radius:8px;}')
        self.setFixedWidth(355);self.resize(355,370);self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        layout=QVBoxLayout(self);row=QHBoxLayout();self.title=QLabel();self.title.setWordWrap(True);row.addWidget(self.title,1)
        close=QPushButton('×');close.setFixedWidth(25);close.clicked.connect(self.hide);row.addWidget(close);layout.addLayout(row)
        self.summary=QLabel();self.summary.setWordWrap(True);layout.addWidget(self.summary)
        self.body=QTextBrowser();self.body.setOpenLinks(False);self.body.setFocusPolicy(Qt.FocusPolicy.NoFocus);layout.addWidget(self.body,1);self.hide()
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
            render_markdown(self.body,hide_wikilinks(body)[0]);self.reposition();self.show();self.raise_()
        except OSError:self.hide()
    def reposition(self):
        card=self.board.cards.get(self.name)
        if card is None:self.hide();return
        p=self.board.mapFromScene(card.pos()+__import__('PyQt6.QtCore',fromlist=['QPointF']).QPointF(285,0))
        self.resize(min(355,max(220,self.board.viewport().width()-20)),min(390,max(170,self.board.viewport().height()-20)))
        if self.board.palette is not None and self.board.palette_name==self.name:
            edge=self.board.mapFromScene(self.board.palette.sceneBoundingRect().topRight()).x()+16
            p.setX(max(p.x(),edge))
        self.move(max(5,min(p.x(),self.board.viewport().width()-self.width()-5)),max(5,min(p.y(),self.board.viewport().height()-self.height()-5)))
