"""Actions on multiple selected cards; file deletion always uses native trash."""
from PyQt6.QtWidgets import QMenu,QMessageBox

def selected(board):return [name for name,card in board.cards.items() if card.isVisible() and card.isSelected()]

def ready(board):
    if board.view_only or not board.window.active_board:return False
    if board.history.dragging():board.window.statusBar().showMessage('Thả chuột trước khi xóa các ghi chú đã chọn',3000);return False
    return True

def remove(board,names):
    if not ready(board):return
    names={name for name in names if name in board.cards and not board.window.vault.is_locked(name)}
    if not names:return
    w=board.window;board.history.commit();board.regions.clear();board.quick_preview.hide();board.show_palette(None)
    data=w.boards.get(w.active_board);data['edges']=[edge for edge in data['edges'] if not names.intersection(edge)]
    from branch_graph import prune
    for name in names:data['positions'].pop(name,None)
    prune(data)
    scene=board.scene();blocked=scene.blockSignals(True)
    try:
        for name in names:scene.removeItem(board.cards.pop(name))
    finally:scene.blockSignals(blocked)
    w.save_layout();w.refresh_links();board.history.commit()
    w.statusBar().showMessage(f'Đã bỏ {len(names)} ghi chú khỏi bảng, giữ nguyên tệp · Ctrl+Z để hoàn tác',4000)

def trash(board,names):
    if not ready(board):return
    w=board.window;names=sorted(set(names)&set(w.names))
    if not names:return
    if QMessageBox.question(w,'Xóa ghi chú khỏi vault',f'Chuyển {len(names)} ghi chú đã chọn vào thùng rác của máy? Các ghi chú này sẽ không còn trên mọi bảng. Có thể khôi phục từ thùng rác.',QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
    if not w.close_documents() or not w.save_layout():return
    moved=[]
    try:
        from trash import move
        for name in names:move(w.vault,name);moved.append(name)
    except Exception as error:QMessageBox.warning(w,'Chưa xóa hết ghi chú',f'Đã chuyển {len(moved)}/{len(names)} ghi chú vào thùng rác.\n'+str(error))
    finally:
        if moved:
            from explorer_state import ExplorerState
            state=ExplorerState(w)
            try:
                root=w.vault.root;w.layout_timer.stop();w.vault=None;w.load(root)
            finally:state.restore()
            w.statusBar().showMessage(f'Đã chuyển {len(moved)} ghi chú vào thùng rác',4000)

def context(board,event):
    if board.view_only:return False
    names=selected(board)
    if len(names)<2:return False
    item=board.itemAt(event.pos())
    while item is not None and not hasattr(item,'name'):item=item.parentItem()
    if item is None or item.name not in names:return False
    menu=QMenu(board)
    menu.addAction(f'Bỏ {len(names)} ghi chú đã chọn khỏi bảng (giữ tệp)',lambda:remove(board,names))
    menu.addAction(f'Xóa {len(names)} ghi chú đã chọn khỏi vault…',lambda:trash(board,names))
    menu.exec(event.globalPos());return True
