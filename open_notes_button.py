"""A fixed canvas button for returning to existing note windows."""
from PyQt6.QtCore import Qt,QEvent,QPoint
from PyQt6.QtWidgets import QPushButton,QMenu

class OpenNotesButton(QPushButton):
    def __init__(self,board):
        super().__init__(board.viewport());self.board=board
        self.setObjectName('openNotesButton');self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setToolTip('Mở lại cửa sổ ghi chú đang mở · Tab + Space')
        self.setStyleSheet('QPushButton {background:#29252f;color:#ddd6e8;border:1px solid #625275;border-radius:7px;padding:8px 12px;} QPushButton:hover {background:#3b3149;border-color:#a88bfa;} QPushButton:disabled {color:#827b8b;}')
        self.clicked.connect(self.show_menu);board.viewport().installEventFilter(self)
        self.refresh()
    def refresh(self):
        desk=getattr(self.board.window,'desk',None)
        count=sum(len(group.documents()) for group in desk.groups) if desk else 0
        self.setText('▤ Ghi chú đang mở · '+str(count));self.setEnabled(count>0)
        self.adjustSize();self.place()
    def place(self):
        self.move(max(0,self.parentWidget().width()-self.width()-16),max(0,self.parentWidget().height()-self.height()-16));self.raise_()
    def eventFilter(self,obj,event):
        if event.type()==QEvent.Type.Resize:self.place()
        elif event.type()==QEvent.Type.Show:self.refresh()
        return False
    def build_menu(self):
        menu=QMenu(self)
        desk=self.board.window.desk
        groups=[group for group in desk.mru if group in desk.groups]
        groups.extend(group for group in desk.groups if group not in groups)
        for index,group in enumerate(groups,1):
            menu.addSection('Cửa sổ '+str(index))
            for document in group.documents():
                action=menu.addAction(document.card_title)
                action.setToolTip(document.name)
                action.triggered.connect(lambda checked=False,doc=document:desk.open(doc))
        return menu
    def show_menu(self):
        self.refresh()
        if not self.isEnabled():return
        menu=self.build_menu();menu.ensurePolished();size=menu.sizeHint()
        try:menu.exec(self.mapToGlobal(self.rect().topRight())-QPoint(size.width(),size.height()))
        finally:menu.deleteLater()
