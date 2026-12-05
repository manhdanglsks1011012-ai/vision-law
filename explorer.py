from pathlib import Path
from PyQt6.QtCore import Qt, QPointF, QPoint
from PyQt6.QtGui import QPainter, QPen, QColor, QDrag
from PyQt6.QtWidgets import QTreeWidget, QTreeWidgetItem, QMenu, QInputDialog, QMessageBox
from icons import icon
from note_sort import natural_key

NOTE = Qt.ItemDataRole.UserRole
FOLDER = NOTE + 1
BOARD = NOTE + 2

class ExplorerItem(QTreeWidgetItem):
    def data(self,column,role):
        if column==0 and role==Qt.ItemDataRole.ToolTipRole:
            if super().data(0,NOTE) is not None or super().data(0,BOARD) is not None:
                from html import escape
                return '<qt>'+escape(self.text(0))+'</qt>'
            folder=super().data(0,FOLDER)
            if folder is not None:
                from html import escape
                name=Path(folder).name
                return '<qt><b>'+escape(name)+'</b>'+('<br>'+escape(folder) if folder!=name else '')+'</qt>'
        return super().data(column,role)
    def __lt__(self, other):
        a, b = self.data(0,FOLDER) is not None, other.data(0,FOLDER) is not None
        if a!=b:return a
        tree=self.treeWidget();mode=getattr(tree,'_sort_mode',None) or (tree.window.vault_pref('sort','name-asc') if tree and tree.window.vault else 'name-asc')
        def key(item):
            cache=getattr(tree,'_sort_cache',None)
            if cache is not None and id(item) in cache:return cache[id(item)]
            path=tree.window.vault.root/tree.relative(item) if tree and tree.window.vault else None
            value=natural_key(item.text(0))
            if mode.startswith('modified'):
                try:value=path.stat().st_mtime
                except OSError:value=None
            elif mode.startswith('created'):
                from file_dates import birth_time
                value=birth_time(path)
            if cache is not None:cache[id(item)]=value
            return value
        first,second=key(self),key(other)
        if first is None or second is None:
            if first is not None:return True
            if second is not None:return False
        if first==second:return natural_key(self.text(0))<natural_key(other.text(0))
        return first>second if mode.endswith('desc') else first<second

class Explorer(QTreeWidget):
    def __init__(self, window):
        super().__init__()
        self.window=window
        self.setHeaderHidden(True)
        self.setIndentation(23)
        self.setAnimated(True)
        self.setUniformRowHeights(True)
        self.setExpandsOnDoubleClick(False)
        self.setDragEnabled(True)
        self.setAcceptDrops(False)
        self.setDropIndicatorShown(False)
        self.setDragDropMode(self.DragDropMode.DragOnly)
        self.setDefaultDropAction(Qt.DropAction.CopyAction)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self.menu)
        self.itemClicked.connect(self.activate)
        self.itemExpanded.connect(self.remember)
        self.itemCollapsed.connect(self.remember)
        self.currentItemChanged.connect(lambda *_: self.viewport().update())
        self.rebuilding=False

    def sortItems(self,column,order):
        self._sort_mode=self.window.vault_pref('sort','name-asc') if self.window.vault else 'name-asc';self._sort_cache={}
        try:super().sortItems(column,order)
        finally:self._sort_cache=None;self._sort_mode=None

    def sort_menu(self):
        menu=QMenu(self)
        choices=[('Tên tệp (A → Z)','name-asc'),('Tên tệp (Z → A)','name-desc'),('Chỉnh sửa (mới → cũ)','modified-desc'),('Chỉnh sửa (cũ → mới)','modified-asc'),('Ngày tạo (mới → cũ)','created-desc'),('Ngày tạo (cũ → mới)','created-asc')]
        for label,key in choices:
            action=menu.addAction(label);action.setCheckable(True);action.setChecked(self.window.vault_pref('sort','name-asc')==key)
            action.triggered.connect(lambda checked=False,k=key:self.set_sort(k))
        menu.exec(self.cursor().pos())
    def set_sort(self,mode):
        self.window.set_vault_pref('sort',mode);self.sortItems(0,Qt.SortOrder.AscendingOrder)

    def remember(self, *_):
        if self.rebuilding or not self.window.vault: return
        self.window.set_vault_pref('expanded', [p for p,i in self.window.folder_items.items() if i.isExpanded()])

    def activate(self,item,column):
        board=item.data(0,BOARD)
        if board:
            self.window.open_board_id(board);return
        name=item.data(0,NOTE)
        if name:
            self.window.edit(name)
        else:
            # Qt already toggles the branch arrow; clicking its text toggles too.
            if self.viewport().mapFromGlobal(self.cursor().pos()).x() >= self.visualItemRect(item).left():
                item.setExpanded(not item.isExpanded())

    def keyPressEvent(self,event):
        if event.key()==Qt.Key.Key_Delete:
            self.trash_item(self.currentItem());return
        if event.key()==Qt.Key.Key_F2:
            self.rename(self.currentItem()); return
        if event.key() in (Qt.Key.Key_Return,Qt.Key.Key_Enter):
            item=self.currentItem()
            if item: self.activate(item,0)
            return
        super().keyPressEvent(event)

    def drawBranches(self, painter, rect, index):
        # Paint only vertical ancestry rails and a chevron: no native dotted
        # connectors or branch boxes, matching a compact file explorer.
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        selected_ancestors = set()
        current = self.currentItem()
        while current is not None:
            selected_ancestors.add(id(current))
            current = current.parent()
        parent = index.parent()
        x = rect.right() - self.indentation() / 2
        while parent.isValid():
            x -= self.indentation()
            active = id(self.itemFromIndex(parent)) in selected_ancestors
            painter.setPen(QPen(QColor('#626069' if active else '#424242'), 1))
            painter.drawLine(QPointF(x, rect.top()), QPointF(x, rect.bottom() + 1))
            parent = parent.parent()
        item = self.itemFromIndex(index)
        if item.data(0, FOLDER) is not None:
            x = rect.right() - self.indentation() / 2
            y = rect.center().y()
            painter.setPen(QPen(QColor('#a09da6' if item.isExpanded() else '#77747c'), 1.7,
                                Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            if item.isExpanded():
                points = [(x-4,y-2),(x,y+2),(x+4,y-2)]
            else:
                points = [(x-2,y-4),(x+2,y),(x-2,y+4)]
            painter.drawLine(QPointF(*points[0]), QPointF(*points[1]))
            painter.drawLine(QPointF(*points[1]), QPointF(*points[2]))
        painter.restore()

    def menu(self,pos):
        item=self.itemAt(pos)
        self.setCurrentItem(item)
        menu=QMenu(self)
        menu.addAction(icon('note'),'Tạo ghi chú tại đây',lambda: self.window.create_in_folder(self.window.selected_folder()))
        menu.addAction(icon('folder-plus'),'Tạo thư mục',self.window.create_folder)
        menu.addAction(icon('board'),'Tạo bảng tại đây',self.window.new_board)
        menu.addAction('Thùng rác của vault…',self.window.open_vault_trash)
        if item and item.data(0,BOARD):
            menu.addAction('Nhân bản bảng…',lambda:self.duplicate_board(item.data(0,BOARD)))
        if item:
            menu.addSeparator()
            menu.addAction('Đổi tên…    F2',lambda: self.rename(item))
            menu.addAction('Di chuyển đến…',lambda: self.move_dialog(item))
            menu.addAction('Sao chép đường dẫn đầy đủ',lambda: self.window.copy_path(self.relative(item),absolute=True))
            menu.addAction('Sao chép đường dẫn tương đối',lambda: self.window.copy_path(self.relative(item)))
            menu.addSeparator();menu.addAction('Chuyển vào thùng rác…',lambda:self.trash_item(item))
        else:
            menu.addSeparator();menu.addAction('Sao chép đường dẫn vault',lambda:self.window.copy_path('',absolute=True))
        menu.exec(self.viewport().mapToGlobal(pos))

    def trash_item(self,item,from_board=False):
        if not item or not self.window.vault:return
        relative=self.relative(item)
        message=('Xóa ghi chú “'+relative+'” khỏi vault? Ghi chú sẽ không còn hiển thị trên các bảng. Tệp được chuyển vào thùng rác của máy.' if from_board else 'Chuyển “'+relative+'” vào thùng rác? Có thể khôi phục sau.')
        choice=QMessageBox.question(self,'Xóa ghi chú khỏi vault' if from_board else 'Chuyển vào thùng rác',message,QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)
        if choice!=QMessageBox.StandardButton.Yes:return
        try:
            if not self.window.close_documents() or not self.window.save_layout():return
            from trash import move
            move(self.window.vault,relative)
            self.window.layout_timer.stop();self.window.vault=None
            self.window.load(self.window.current_root)
        except Exception as error:QMessageBox.warning(self,'Không chuyển vào thùng rác được',str(error))

    def restore_item(self):
        if not self.window.vault:return
        from trash import entries,restore
        items=entries(self.window.vault)
        if not items:QMessageBox.information(self,'Thùng rác','Thùng rác đang trống.');return
        labels=[i['original']+' · '+i['time'] for i in items]
        label,ok=QInputDialog.getItem(self,'Khôi phục','Mục cần khôi phục:',labels,0,False)
        if ok:
            try:
                if not self.window.close_documents() or not self.window.save_layout():return
                restore(self.window.vault,items[labels.index(label)]['id'])
                self.window.layout_timer.stop();self.window.vault=None;self.window.load(self.window.current_root)
            except Exception as error:QMessageBox.warning(self,'Không khôi phục được',str(error))

    def duplicate_board(self,identity):
        name,ok=QInputDialog.getText(self,'Nhân bản bảng','Tên bảng mới:',text=self.window.boards.get(identity)['name']+' — Bản sao')
        if ok:
            try:
                if not self.window.save_layout() or not self.window.close_documents():return
                new_id=self.window.boards.duplicate(identity,name.strip(),str(Path(self.window.boards.relative_path(identity)).parent))
                self.window.reload();self.window.open_board_id(new_id)
            except Exception as error:QMessageBox.warning(self,'Không nhân bản được',str(error))

    def relative(self,item):
        return item.data(0,NOTE) or (self.window.boards.relative_path(item.data(0,BOARD)) if item.data(0,BOARD) else item.data(0,FOLDER))

    def rename(self,item):
        if not item: return
        relative=self.relative(item)
        note=bool(item.data(0,NOTE));is_board=bool(item.data(0,BOARD))
        name,ok=QInputDialog.getText(self,'Đổi tên','Tên mới:',text=Path(relative).stem if note or is_board else Path(relative).name)
        if ok:
            try:
                self.window.vault.validate_name(name)
                destination=str(Path(relative).parent/(name.strip()+('.md' if note else '.vlaw' if is_board else '')))
                self.relocate(relative,destination)
            except Exception as error: QMessageBox.warning(self,'Không đổi tên được',str(error))

    def move_dialog(self,item):
        if not item: return
        relative=self.relative(item)
        from move_picker import MovePicker
        from PyQt6.QtWidgets import QDialog
        picker=MovePicker(self.window,relative)
        try:
            if picker.exec()==QDialog.DialogCode.Accepted:
                destination=str(Path(picker.folder())/Path(relative).name)
                if self.relocate(relative,destination):
                    self.window.statusBar().showMessage('Đã chuyển “'+Path(relative).name+'” vào '+(picker.folder() or 'gốc vault'),5000)
        finally:picker.deleteLater()

    def relocate(self,source,destination):
        try:
            if Path(source).suffix.lower()!='.vlaw':
                from note_rename import relocate
                return relocate(self.window,source,destination)
            else:
                if not self.window.close_documents() or not self.window.save_layout():return
                self.window.vault.relocate(source,destination)
                self.window.layout_timer.stop();self.window.vault=None
                self.window.load(self.window.current_root)
                return True
        except Exception as error:
            QMessageBox.warning(self,'Không di chuyển được',str(error))
            return False

    def startDrag(self,supportedActions):
        item=self.currentItem()
        # Dragging out to the board remains available for notes only.
        if not item or item.data(0,NOTE) is None:return
        from explorer_drag import MIME,drag_pixmap
        source=self.relative(item);mime=self.mimeData([item]);mime.setData(MIME,source.encode('utf-8'))
        drag=QDrag(self);drag.setMimeData(mime);drag.setPixmap(drag_pixmap(item,source));drag.setHotSpot(QPoint(20,18))
        drag.exec(Qt.DropAction.CopyAction,Qt.DropAction.CopyAction)

    def dragEnterEvent(self,event):event.ignore()
    def dragMoveEvent(self,event):event.ignore()
    def dragLeaveEvent(self,event):event.ignore()
    def dropEvent(self,event):event.ignore()
