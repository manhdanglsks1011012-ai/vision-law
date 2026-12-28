from pathlib import Path
from PyQt6.QtCore import Qt, QPointF, QPoint, QSize, QItemSelectionModel
from PyQt6.QtGui import QPainter, QPen, QColor, QDrag
from PyQt6.QtWidgets import QApplication, QTreeWidget, QTreeWidgetItem, QMenu, QInputDialog, QMessageBox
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
        self.setSelectionMode(self.SelectionMode.ExtendedSelection)
        self._selection_click = False
        self.setIndentation(23)
        self.setAnimated(True)
        self.setUniformRowHeights(True)
        self.setExpandsOnDoubleClick(False)
        self.setDragEnabled(True)
        self.setDragDropMode(self.DragDropMode.DragDrop)
        self.setAcceptDrops(True)
        self.setDropIndicatorShown(False)
        self.setIconSize(QSize(16,16))
        self.setDefaultDropAction(Qt.DropAction.CopyAction)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self.menu)
        self.itemClicked.connect(self.activate)
        self._collapse_step = 0
        self._reopen_paths = set()
        self._reopening = False
        self.itemExpanded.connect(self.folder_expanded)
        self.itemCollapsed.connect(self.remember)
        self.currentItemChanged.connect(lambda *_: self.viewport().update())
        self._branch_ancestors = set()
        self._rail_pens = (QPen(QColor('#424242'), 1), QPen(QColor('#626069'), 1))
        self.rebuilding=False
        from explorer_drag import DropHint
        self.drop_hint=DropHint(self)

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

    def folder_expanded(self):
        if not self.rebuilding:
            self._collapse_step = 0
            self._reopen_paths.clear()
            self._reopening = False
        self.remember()

    def collapse_folder_level(self):
        folders = self.window.folder_items
        expanded = {path for path, item in folders.items() if item.isExpanded()}
        visible = {path for path in expanded if not folders[path].isHidden()
                   and all(str(parent) in expanded and not folders[str(parent)].isHidden()
                           for parent in Path(path).parents if parent != Path('.'))}
        blocked = self.blockSignals(True)
        try:
            if self._reopening or not visible:
                if not self._reopening:
                    self._collapse_step = 0
                    self._reopening = True
                remaining = (self._reopen_paths & folders.keys()) - expanded
                if remaining:
                    self._collapse_step += 1
                    shallowest = min(len(Path(path).parts) for path in remaining)
                    for path in remaining:
                        if self._collapse_step == 3 or len(Path(path).parts) == shallowest:
                            folders[path].setExpanded(True)
                    if all(folders[path].isExpanded() for path in remaining):
                        self._reopening = False
                        self._collapse_step = 0
                else:
                    self._reopening = False
            else:
                if self._collapse_step == 0:
                    self._reopen_paths = visible.copy()
                self._collapse_step += 1
                if self._collapse_step == 3:
                    self.collapseAll()
                else:
                    deepest = max(len(Path(path).parts) for path in visible)
                    for path in visible:
                        if len(Path(path).parts) == deepest:
                            folders[path].setExpanded(False)
                if self._collapse_step == 3 or not any(folders[path].isExpanded() for path in visible):
                    self._collapse_step = 0
                    self._reopening = True
        finally:
            self.blockSignals(blocked)
        self.remember()

    def remember(self, *_):
        if self.rebuilding or not self.window.vault: return
        self.window.set_vault_pref('expanded', [p for p,i in self.window.folder_items.items() if i.isExpanded()])

    def mouseReleaseEvent(self, event):
        self._selection_click = bool(event.modifiers() & (
            Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier
        ))
        try:
            super().mouseReleaseEvent(event)
        finally:
            self._selection_click = False

    def selectionCommand(self, index, event=None):
        if getattr(event, 'button', lambda: None)() == Qt.MouseButton.RightButton:
            if index.isValid() and self.selectionModel().isSelected(index):
                return QItemSelectionModel.SelectionFlag.NoUpdate
        return super().selectionCommand(index, event)

    def selected_notes(self):
        return [item.data(0, NOTE) for item in self.selectedItems()
                if not item.isHidden() and item.data(0, NOTE) is not None]

    def activate(self,item,column):
        if self._selection_click:return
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
            names = self.selected_notes()
            if len(names) > 1:self.trash_notes(names)
            elif self.currentItem() and self.currentItem().isSelected():self.trash_item(self.currentItem())
            return
        if event.key()==Qt.Key.Key_F2:
            self.rename(self.currentItem()); return
        if event.key() in (Qt.Key.Key_Return,Qt.Key.Key_Enter):
            item=self.currentItem()
            if item: self.activate(item,0)
            return
        super().keyPressEvent(event)

    def paintEvent(self, event):
        ancestors = set()
        current = self.currentIndex().parent()
        while current.isValid():
            ancestors.add(current)
            current = current.parent()
        self._branch_ancestors = ancestors
        super().paintEvent(event)

    def drawBranches(self, painter, rect, index):
        # Paint only vertical ancestry rails and a chevron: no native dotted
        # connectors or branch boxes, matching a compact file explorer.
        painter.save()
        parent = index.parent()
        x = rect.right() - self.indentation() / 2
        while parent.isValid():
            x -= self.indentation()
            painter.setPen(self._rail_pens[parent in self._branch_ancestors])
            painter.drawLine(QPointF(x, rect.top()), QPointF(x, rect.bottom() + 1))
            parent = parent.parent()
        item = self.itemFromIndex(index)
        if item.data(0, FOLDER) is not None:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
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

    def toggle_selected_folder_lock(self):
        item = self.currentItem()
        self.window.toggle_folder_lock(item.data(0, FOLDER) if item else None)

    def menu(self,pos):
        item=self.itemAt(pos)
        names = self.selected_notes()
        if item and item.isSelected() and item.data(0, NOTE) in names and len(names) > 1:
            self.group_menu(names, pos)
            return
        self.setCurrentItem(item)
        menu=QMenu(self)
        menu.addAction(icon('note'),'Tạo ghi chú tại đây',lambda: self.window.create_in_folder(self.window.selected_folder()))
        menu.addAction(icon('folder-plus'),'Tạo thư mục',self.window.create_folder)
        menu.addAction(icon('board'),'Tạo bảng tại đây',self.window.new_board)
        menu.addAction('Thùng rác của vault…',self.window.open_vault_trash)
        folder = item.data(0, FOLDER) if item else None
        if folder is not None:
            menu.addAction(icon('folder'), 'Nén dự án thành ZIP…',
                           lambda: self.window.export_project(folder))
            locked_here = folder in self.window.vault.locked_folders
            action = menu.addAction(icon('lock'), 'Mở khóa thư mục' if locked_here else 'Khóa thư mục',
                                    lambda: self.window.toggle_folder_lock(folder))
            action.setEnabled(locked_here or not self.window.vault.is_locked(folder))
        if item and item.data(0,BOARD):
            menu.addAction('Nhân bản bảng…',lambda:self.duplicate_board(item.data(0,BOARD)))
        if item:
            menu.addSeparator()
            editable = not self.window.vault.is_locked(self.relative(item), include_children=True)
            menu.addAction('Đổi tên…    F2',lambda: self.rename(item)).setEnabled(editable)
            menu.addAction('Di chuyển đến…',lambda: self.move_dialog(item)).setEnabled(editable)
            menu.addAction('Sao chép đường dẫn đầy đủ',lambda: self.window.copy_path(self.relative(item),absolute=True))
            menu.addAction('Sao chép đường dẫn tương đối',lambda: self.window.copy_path(self.relative(item)))
            menu.addSeparator();menu.addAction('Chuyển vào thùng rác…',lambda:self.trash_item(item)).setEnabled(editable)
        else:
            menu.addSeparator();menu.addAction('Sao chép đường dẫn vault',lambda:self.window.copy_path('',absolute=True))
        menu.exec(self.viewport().mapToGlobal(pos))

    def group_menu(self, names, pos):
        menu = QMenu(self)
        menu.addSection(f'{len(names)} ghi chú đã chọn')
        editable = not any(self.window.vault.is_locked(name) for name in names)
        menu.addAction('Di chuyển đến…', lambda: self.move_notes(names)).setEnabled(editable)
        for absolute, label in ((True, 'Sao chép đường dẫn đầy đủ'), (False, 'Sao chép đường dẫn tương đối')):
            menu.addAction(label, lambda checked=False, full=absolute: QApplication.clipboard().setText(
                '\n'.join(str(self.window.vault.path(name)) if full else name for name in names)
            ))
        menu.addAction('Chuyển vào thùng rác…', lambda: self.trash_notes(names)).setEnabled(editable)
        menu.exec(self.viewport().mapToGlobal(pos))

    def move_notes(self, names):
        from move_picker import MovePicker
        from PyQt6.QtWidgets import QDialog

        picker = MovePicker(self.window, names)
        try:
            if picker.exec() != QDialog.DialogCode.Accepted:
                return
            from note_rename import relocate_many

            folder = Path(picker.folder())
            moves = [(name, str(folder / Path(name).name)) for name in names]
            moves = [(source, dest) for source, dest in moves if source != dest]
            if moves and relocate_many(self.window, moves):
                self.window.statusBar().showMessage(f'Đã di chuyển {len(moves)} ghi chú', 5000)
        except Exception as error:
            QMessageBox.warning(self, 'Không di chuyển được', str(error))
        finally:
            picker.deleteLater()

    def trash_notes(self, names):
        if any(self.window.vault.is_locked(name) for name in names):return
        choice = QMessageBox.question(
            self, 'Chuyển vào thùng rác',
            f'Chuyển {len(names)} ghi chú đã chọn vào thùng rác?',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if choice != QMessageBox.StandardButton.Yes:
            return
        if not self.window.close_documents() or not self.window.save_layout():
            return
        from trash import move

        moved = 0
        try:
            for name in names:
                move(self.window.vault, name)
                moved += 1
        except Exception as error:
            QMessageBox.warning(self, 'Không chuyển hết ghi chú', f'Đã chuyển {moved}/{len(names)} ghi chú. {error}')
        if moved:
            self.window.layout_timer.stop()
            self.window.vault = None
            self.window.load(self.window.current_root)

    def trash_item(self,item,from_board=False):
        if not item or not self.window.vault:return
        relative=self.relative(item)
        if self.window.vault.is_locked(relative, include_children=True):return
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

    def sync_file_labels(self,paths=None):
        window=self.window
        boards={window.boards.relative_path(identity):item for identity,item in window.board_tree_items.items()}
        if paths is None:
            pairs=[(str(Path(path).with_suffix('.md')),path) for path in boards]
        else:
            pairs=[(str(Path(path).with_suffix('.md')),str(Path(path).with_suffix('.vlaw'))) for path in paths]
        for note_path,board_path in pairs:
            note=window.tree_items.get(note_path)
            board=boards.get(board_path)
            for item,path in ((note,note_path),(board,board_path)):
                if item is not None:
                    item.setText(0,Path(path).name if note is not None and board is not None else Path(path).stem)

    def rename(self,item):
        if not item: return
        relative=self.relative(item)
        if self.window.vault.is_locked(relative, include_children=True):return
        note=bool(item.data(0,NOTE));is_board=bool(item.data(0,BOARD))
        name,ok=QInputDialog.getText(self,'Đổi tên','Tên mới:',text=Path(relative).stem if note or is_board else Path(relative).name)
        if ok:
            try:
                self.window.vault.validate_name(name, allow_final_dot=note)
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
        if not item or (item.data(0,NOTE) is None and not item.data(0,BOARD)):return
        source=self.relative(item)
        if self.window.vault.is_locked(source):return
        from explorer_drag import MIME,drag_pixmap
        mime=self.mimeData([item]);mime.setData(MIME,source.encode('utf-8'))
        drag=QDrag(self);drag.setMimeData(mime);drag.setPixmap(drag_pixmap(item,source));drag.setHotSpot(QPoint(20,18))
        drag.exec(Qt.DropAction.CopyAction|Qt.DropAction.MoveAction,Qt.DropAction.CopyAction)

    def dragged_file(self,event):
        from explorer_drag import MIME
        if event.source() is not self or not self.window.vault or not event.mimeData().hasFormat(MIME):return None
        try:source=bytes(event.mimeData().data(MIME)).decode('utf-8')
        except UnicodeDecodeError:return None
        if source not in self.window.tree_items and not self.window.boards.identity_for_path(source):return None
        return source if not self.window.vault.is_locked(source) else None

    def drop_location(self,source,point):
        item=self.itemAt(point)
        folder=item.data(0,FOLDER) if item else ''
        if folder is None:return None,None
        destination=str(Path(folder)/Path(source).name)
        blocked=(destination==source or self.window.vault.is_locked(folder)
                 or (self.window.vault.root/destination).exists()
                 or (self.window.vault.root/destination).is_symlink())
        return folder,None if blocked else destination

    def dragEnterEvent(self,event):
        if self.dragged_file(event):
            event.setDropAction(Qt.DropAction.MoveAction)
            event.accept()
        else:event.ignore()

    def dragMoveEvent(self,event):
        source=self.dragged_file(event)
        folder,destination=self.drop_location(source,event.position().toPoint()) if source else (None,None)
        if folder is None:self.drop_hint.clear()
        else:self.drop_hint.show_target(folder,valid=bool(destination))
        if destination:
            event.setDropAction(Qt.DropAction.MoveAction)
            event.accept()
        else:event.ignore()

    def dragLeaveEvent(self,event):
        self.drop_hint.clear()
        event.accept()

    def dropEvent(self,event):
        self.drop_hint.clear()
        source=self.dragged_file(event)
        folder,destination=self.drop_location(source,event.position().toPoint()) if source else (None,None)
        if not destination or not self.relocate(source,destination):
            event.ignore()
            return
        event.setDropAction(Qt.DropAction.MoveAction)
        event.accept()
        self.window.statusBar().showMessage('Đã chuyển “'+Path(source).name+'” vào '+(folder or 'gốc vault'),5000)
