"""Readable, screen-sized endpoint previews for every pipe shape."""
from html import escape
from pathlib import Path
from PyQt6.QtCore import QSize, Qt, QTimer
from PyQt6.QtGui import QCursor
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QToolButton, QVBoxLayout, QWidget
from icons import icon


def endpoint_title(board,endpoint,links,seen=None,note_title=None):
    kind=endpoint.get('kind')
    def title(name):
        card=board.cards.get(name)
        return card.title if card else Path(name).stem
    def display(name):
        return note_title(name,title(name)) if note_title else title(name)
    if kind=='note':return display(endpoint['note'])
    if kind=='edge':return 'Nút rẽ trên ống: '+ ' → '.join(display(n) for n in endpoint['edge'])
    identity=endpoint.get('id');seen=set(seen or ())
    if identity in seen or len(seen)>=4:return 'Nút rẽ trên nhánh liên kết'
    link=links.get(identity)
    if not link:return 'Nút rẽ trên nhánh liên kết'
    seen.add(identity)
    return 'Nút rẽ trên nhánh: '+endpoint_title(board,link['source'],links,seen,note_title)+' → '+endpoint_title(board,link['target'],links,seen,note_title)


def pipe_endpoints(board, item):
    links = getattr(board.junctions,'_branch_links',{}) if hasattr(item,'branch_id') else {}
    if hasattr(item,'branch_id'):
        link = links.get(item.branch_id)
        if not link:return None, None, links
        source, target = link['source'], link['target']
    else:
        pair=item.data(0)
        if not pair or len(pair)!=2:return None, None, links
        source, target = ({'kind':'note','note':name} for name in pair)
    return source, target, links


def pipe_preview(board,item):
    def safe(text):
        return escape(str(text)).replace('\n','<br>').replace('/', '/<wbr>')

    source, target, links = pipe_endpoints(board, item)
    if source is None:
        return safe(item.label)
    source = endpoint_title(board,source,links,note_title=lambda name,title: safe(title))
    target = endpoint_title(board,target,links,note_title=lambda name,title: safe(title))
    width=min(420,max(200,board.viewport().width()-40))
    return ('<qt><table width="'+str(width)+'" cellspacing="0" cellpadding="4">'
            '<tr><td colspan="2" style="color:#a88bfa;font-size:12px;">'+safe(item.label or 'Chưa phân loại')+'</td></tr>'
            '<tr><td width="38" style="color:#aaa4b2;">Từ</td><td><b>'+source+'</b></td></tr>'
            '<tr><td style="color:#a88bfa;">↓</td><td style="color:#aaa4b2;font-size:11px;">Chiều liên kết</td></tr>'
            '<tr><td style="color:#aaa4b2;">Đến</td><td><b>'+target+'</b></td></tr>'
            '</table></qt>')


class PipePreviewPanel(QFrame):
    def __init__(self, board):
        super().__init__(board.viewport())
        self.board = board
        self.setObjectName('pipePreviewPanel')
        self.setStyleSheet("""
            QFrame#pipePreviewPanel { background:#26232c; border:1px solid #51465f; border-radius:9px; }
            QFrame#pipePreviewPanel QWidget { background:transparent; }
            QFrame#pipePreviewPanel QLabel { color:#f1edf7; background:transparent; }
            QFrame#pipePreviewPanel QToolButton { background:transparent; border:1px solid #51465f; border-radius:4px; }
            QFrame#pipePreviewPanel QToolButton:hover { background:#544768; }
        """)
        self.content = QVBoxLayout(self)
        self.content.setContentsMargins(12, 9, 12, 9)
        self.content.setSpacing(5)
        self.dismiss = QTimer(self)
        self.dismiss.setSingleShot(True)
        self.dismiss.setInterval(800)
        self.dismiss.timeout.connect(self.dismiss_if_outside)
        self.hide()

    def add_label(self, text, color=None, bold=False):
        label = QLabel(text)
        label.setTextFormat(Qt.TextFormat.PlainText)
        label.setWordWrap(True)
        if color:
            label.setStyleSheet(f'color:{color}; background:transparent; font-size:11px;')
        if bold:
            font = label.font()
            font.setBold(True)
            label.setFont(font)
        self.content.addWidget(label)
        label.show()

    def add_note(self, name, title):
        self.add_label(title, bold=True)
        actions = QWidget()
        row = QHBoxLayout(actions)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(5)
        for action, glyph, description in (
            ('open', 'board' if Path(name).suffix.lower()=='.vlaw' else 'note',
             'Mở bảng' if Path(name).suffix.lower()=='.vlaw' else 'Mở ghi chú'),
            ('go', 'fit', 'Đi đến thẻ trên bảng'),
        ):
            button = QToolButton()
            button.setObjectName(action + 'PipeNote')
            button.setIcon(icon(glyph))
            button.setIconSize(QSize(15, 15))
            button.setFixedSize(25, 23)
            button.setToolTip(description)
            button.setAccessibleName(f'{description}: {title}')
            if action == 'go':
                button.setEnabled(name in self.board.cards)
            button.clicked.connect(lambda checked=False, n=name, a=action: self.note_action(n, a))
            row.addWidget(button)
            button.show()
        row.addStretch()
        self.content.addWidget(actions)
        actions.show()

    def show_pipe(self, item, position):
        if self.contains_pointer() or (self.isVisible() and self.pipe is item):
            self.dismiss.stop()
            return
        self.pipe = item
        while self.content.count():
            widget = self.content.takeAt(0).widget()
            widget.hide()
            widget.setParent(None)
            widget.deleteLater()

        area = self.parentWidget().rect()
        self.setFixedWidth(min(380, max(1, area.width() - 4)))
        self.add_label(item.label or 'Chưa phân loại', '#bc9ef8', bold=True)
        source, target, links = pipe_endpoints(self.board, item)
        for caption, endpoint in (('Từ', source), ('Đến', target)):
            if endpoint is None:
                continue
            notes = {}
            def collect(name, title):
                notes[name] = title
                return title
            endpoint_title(self.board, endpoint, links, note_title=collect)
            kind = endpoint.get('kind')
            self.add_label(caption if kind == 'note' else caption + ' · Nút rẽ', '#aaa4b2')
            for name, title in notes.items():
                self.add_note(name, title)

        self.content.invalidate()
        self.content.activate()
        height=max(self.sizeHint().height(),self.content.heightForWidth(self.width()))
        self.resize(self.width(),height)
        x = max(0, min(position.x() + 2, area.width() - self.width()))
        y = position.y() + 2
        if y + self.height() > area.height():
            y = max(0, position.y() - self.height() - 2)
        self.move(x, y)
        self.dismiss.stop()
        self.show()
        self.raise_()

    def contains_pointer(self, global_position=None):
        position = QCursor.pos() if global_position is None else global_position
        return self.isVisible() and self.rect().contains(self.mapFromGlobal(position))

    def dismiss_if_outside(self):
        if not self.contains_pointer():
            self.hide()

    def leave_later(self):
        if self.isVisible() and not self.contains_pointer() and not self.dismiss.isActive():
            self.dismiss.start()

    def enterEvent(self, event):
        self.dismiss.stop()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.leave_later()
        super().leaveEvent(event)

    def note_action(self, name, action):
        from board_find import reveal_card

        self.dismiss.stop()
        self.hide()
        if action == 'open' and (name in self.board.window.names or self.board.window.boards.identity_for_path(name)):
            self.board.window.edit(name)
        elif action == 'go':
            reveal_card(self.board.window, name, zoom=0.8)
