"""Choose a distant destination without dragging across the board."""
from copy import deepcopy
from PyQt6.QtWidgets import QDialog,QLabel,QComboBox,QHBoxLayout,QSizePolicy
from note_open_picker import NoteOpenPicker
from branch_graph import note_endpoint,describe


class NoteConnectPicker(NoteOpenPicker):
    def __init__(self,board,endpoint):
        excluded=endpoint.get('note') if endpoint['kind']=='note' else None
        super().__init__(board.window,[name for name in board.cards if name!=excluded],remember_scope=False)
        self.setWindowTitle('Liên kết đến ghi chú nào?')
        self.only_open.hide();self.open_button.setText('Liên kết')
        caption=QLabel('Từ: '+describe(board.junctions.data(),endpoint)+' · Chọn ghi chú trên bảng hiện tại')
        caption.setWordWrap(True);caption.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred)
        self.layout().insertWidget(0,caption)
        row=QHBoxLayout();row.addWidget(QLabel('Cổng đích'))
        self.target_port=QComboBox()
        for label,value in [('Tự động — cổng gần nhất',None),('Trái','left'),('Phải','right'),('Trên','top'),('Dưới','bottom')]:
            self.target_port.addItem(label,value)
        row.addWidget(self.target_port,1);self.layout().insertLayout(self.layout().count()-1,row)

    def apply_filters(self,*args):
        super().apply_filters(*args)
        self.info.setText(self.info.text().replace('Enter để mở','Enter để liên kết'))


def choose_connection(board,endpoint):
    if not board.connections_enabled():return
    endpoint=deepcopy(endpoint);identity=board.window.active_board
    board.cancel_connection()
    picker=NoteConnectPicker(board,endpoint)
    try:
        if picker.exec()!=QDialog.DialogCode.Accepted:return
        name=picker.selected_name();source=board.junctions.point(endpoint)
        if identity!=board.window.active_board or not board.connections_enabled() or source is None or name not in board.cards:return
        card=board.cards[name];port=picker.target_port.currentData()
        if port is None:
            port=min(card.PORTS,key=lambda side:(card.mapToScene(card.PORTS[side])-source).manhattanLength())
        target=note_endpoint(name,port)
        if endpoint['kind']=='note':
            pair=(endpoint['note'],name)
            if pair[0]==name:return
            if pair in board.window.connections:
                board.window.statusBar().showMessage('Liên kết đã tồn tại',3000);return
            board.history.commit()
            board.window.add_connection(*pair,endpoint['port'],port)
            board.history.commit()
        else:board.junctions.commit(endpoint,target)
    finally:picker.deleteLater()
