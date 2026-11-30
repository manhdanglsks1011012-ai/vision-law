"""Locate existing cards without importing notes or opening their editor."""
from PyQt6.QtWidgets import QDialog
from note_open_picker import NoteOpenPicker


class BoardFindPicker(NoteOpenPicker):
    def __init__(self,window):
        super().__init__(window,list(window.board.cards))
        self.setWindowTitle('Tìm vị trí ghi chú trên bảng')
        self.search.setPlaceholderText('Tìm tiêu đề, tên ghi chú hoặc đường dẫn trên bảng…')
        self.only_open.hide();self.listing.setColumnHidden(2,True)
        self.open_button.setText('Đến ghi chú')
        self.listing.itemClicked.connect(lambda *_:self.accept())
    def apply_filters(self,*args):
        super().apply_filters(*args)
        self.info.setText(self.info.text().replace('Enter để mở','Chọn hoặc Enter để đến vị trí'))


def find_on_board(window):
    if not window.active_board:return
    identity=window.active_board;picker=BoardFindPicker(window)
    try:
        if picker.exec()!=QDialog.DialogCode.Accepted or identity!=window.active_board:return
        card=window.board.cards.get(picker.selected_name())
        if card is None:return
        board=window.board
        if not card.isVisible() and not board.tiers.set(0):return
        board.cancel_connection();board.placement.cancel();board.regions.clear();board.quick_preview.hide()
        blocked=board.scene().blockSignals(True)
        try:board.scene().clearSelection();card.setSelected(True)
        finally:board.scene().blockSignals(blocked)
        board.show_palette(None);board.centerOn(card.mapToScene(card.rect().center()));board.viewport().update();board.history.changed();board.setFocus()
        window.statusBar().showMessage('Đã đến ghi chú: '+card.title,4000)
    finally:picker.deleteLater()
