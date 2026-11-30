"""Choose a saved board when the last board tab has been closed."""
from PyQt6.QtCore import Qt,QEvent
from PyQt6.QtWidgets import QWidget,QVBoxLayout,QLabel,QPushButton

class EmptyBoardPage(QWidget):
    def __init__(self,board):
        super().__init__(board.viewport());self.setObjectName('emptyBoardPage');self.setStyleSheet('QWidget#emptyBoardPage {background:#1e1e1e;}')
        layout=QVBoxLayout(self);layout.addStretch()
        label=QLabel('Bạn muốn mở bảng nào?');label.setAlignment(Qt.AlignmentFlag.AlignCenter);label.setStyleSheet('font-size:20px;color:#ddd6e8;');layout.addWidget(label)
        self.open_button=QPushButton('+');self.open_button.setFixedSize(80,80);self.open_button.setStyleSheet('font-size:48px;color:#b596ff;border:1px solid #66527e;border-radius:14px;');self.open_button.setToolTip('Chọn bảng đã lưu để mở');self.open_button.clicked.connect(board.window.open_board);layout.addWidget(self.open_button,0,Qt.AlignmentFlag.AlignHCenter)
        caption=QLabel('Chọn một bảng đã lưu, hoặc dùng + trên thanh tab để tạo bảng mới.');caption.setAlignment(Qt.AlignmentFlag.AlignCenter);caption.setWordWrap(True);layout.addWidget(caption);layout.addStretch()
        board.viewport().installEventFilter(self);self.hide()
    def eventFilter(self,obj,event):
        if event.type()==QEvent.Type.Resize:self.setGeometry(obj.rect())
        return False
