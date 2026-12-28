import sys
from pathlib import Path
from PyQt6.QtCore import Qt, QTimer, QPointF, QPoint, QSize, QRectF, QRect, QByteArray
from PyQt6.QtGui import QColor, QPainter, QPen, QBrush, QPainterPath, QFont, QFontMetricsF, QIcon, QAction, QKeySequence, QShortcut
from PyQt6.QtWidgets import (QApplication, QMainWindow, QGraphicsScene, QGraphicsView,
    QGraphicsRectItem, QGraphicsTextItem, QDialog, QVBoxLayout, QHBoxLayout,
    QPlainTextEdit, QTextBrowser, QPushButton, QLabel, QFileDialog, QMessageBox,
    QInputDialog, QLineEdit, QSplitter, QTreeWidget, QTreeWidgetItem, QWidget, QMenu, QTabBar, QCheckBox, QListWidget, QAbstractItemView, QComboBox, QGraphicsProxyWidget, QDoubleSpinBox, QSizePolicy)
from live_editor import LiveEditor
from portable_refs import split_references,strip_references
from storage import Vault
from boards import Boards
from relation_types import ensure_categories,relation_label
from card_visuals import COLORS, META, details, with_details, style_for, Pipe, orthogonal_path, TIER_NAMES, TIER_MODULES, card_width, card_height
from theme import apply_theme
from explorer_state import stable_explorer
from icons import icon
from explorer import Explorer, ExplorerItem, BOARD, NOTE
from preferences import Preferences, SettingsDialog, DEFAULT_KEYS

class Card(QGraphicsRectItem):
    def __init__(self, board, name, position):
        self.is_board = Path(name).suffix.lower()=='.vlaw'
        super().__init__(0, 0, card_width(name), card_height(name))
        if self.is_board:
            side=self.rect().width()
            self.PORTS = {'left':QPointF(0,side/2),'right':QPointF(side,side/2),
                          'top':QPointF(side/2,0),'bottom':QPointF(side/2,side)}
        self.board, self.name = board, name
        self.setFlags(self.GraphicsItemFlag.ItemIsMovable | self.GraphicsItemFlag.ItemIsSelectable | self.GraphicsItemFlag.ItemSendsGeometryChanges)
        self.setFlag(self.GraphicsItemFlag.ItemIsMovable,not board.view_only and not board.window.vault.is_locked(name))
        self.hover_port=None;self._hovered=False;self._dragging=False;self._preview_press=QPoint();self._preview_dragged=False;self._preview_started=0
        self.setAcceptHoverEvents(True)
        self.setCacheMode(self.CacheMode.DeviceCoordinateCache)
        self.reload_text(initial=True)

        self.setPos(*position)
        if hasattr(board,'tiers'):self.setVisible(board.tiers.accepts(name))

    PORTS = {'left':QPointF(0,52),'right':QPointF(260,52),'top':QPointF(130,0),'bottom':QPointF(130,104)}

    def reload_text(self,initial=False):
        window=self.board.window
        if self.is_board:
            self.title,self.summary=Path(self.name).stem,'Nhấp đúp để mở bảng'
            self.setToolTip(self.title+' · '+self.summary)
            self.update()
            return
        cache=getattr(window,'_note_details',{});stamps=getattr(window,'_note_detail_stamps',{})
        stat=(window.vault.root/self.name).stat();stamp=(stat.st_mtime_ns,stat.st_ctime_ns,stat.st_size)
        if initial and self.name in cache and stamps.get(self.name)==stamp:self.title,self.summary=cache[self.name]
        else:
            text,_=window.vault.read(self.name);self.title,self.summary=details(text,self.name);cache[self.name]=(self.title,self.summary);stamps[self.name]=stamp
        from html import escape
        self.setToolTip('<b>'+escape(self.title)+'</b><br>'+escape(self.summary))
        self.update()

    def boundingRect(self):
        if not hasattr(self,'_card_bounds'):self._card_bounds=self.rect().adjusted(-20,-20,20,20)
        return self._card_bounds

    def shape(self):
        rect = self.rect()
        if getattr(self, '_shape_rect', None) != rect:
            path = QPainterPath()
            path.setFillRule(Qt.FillRule.WindingFill)
            path.addRect(rect)
            for point in self.PORTS.values():
                path.addEllipse(point, 18, 18)
            self._shape_rect, self._hit_shape = rect, path
        return self._hit_shape

    def hoverEnterEvent(self,event):
        self._hovered=True;self.board.hovered_card=self.name;self.update();self.board.viewport().update()
        super().hoverEnterEvent(event)

    def hoverMoveEvent(self,event):
        previous=self.hover_port
        self.hover_port=next((key for key,point in self.PORTS.items() if (point-event.pos()).manhattanLength()<24),None) if self.board.connections_enabled() else None
        self.setCursor(Qt.CursorShape.CrossCursor if self.hover_port else Qt.CursorShape.ArrowCursor if self.board.view_only else Qt.CursorShape.OpenHandCursor)
        if previous!=self.hover_port:self.update()
        super().hoverMoveEvent(event)

    def hoverLeaveEvent(self,event):
        self.hover_port=None;self._hovered=False
        if getattr(self.board,'hovered_card',None)==self.name:self.board.hovered_card=None
        self.update();self.board.viewport().update()
        super().hoverLeaveEvent(event)

    def elided_card_text(self, text, font):
        from PyQt6.QtGui import QFontMetricsF

        key = (text, font.toString())
        cache = getattr(self, '_elided_text', None)
        if cache is None:
            cache = self._elided_text = {}
        if key not in cache:
            if len(cache) >= 4:
                cache.clear()
            cache[key] = QFontMetricsF(font).elidedText(text, Qt.TextElideMode.ElideRight, 228)
        return cache[key]

    def paint(self, painter, option, widget=None):
        style=style_for(self.board.window,self.name)
        color=QColor(style['color'])
        selected=self.isSelected();highlighted=self.name in (getattr(self.board,'hovered_connection',None) or ())
        scale = abs(self.board.transform().m11())
        if scale < .30:
            # At low zoom, a one-pixel rectangular frame stays legible and
            # costs less to paint than all the details of the full card.
            painter.save()
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
            outline = color.lighter(150) if selected or highlighted or self._hovered else color
            pen = QPen(outline, 1)
            pen.setCosmetic(True)
            painter.setPen(pen)
            painter.setBrush(QColor('#34313e') if self._hovered else QColor('#292832'))
            painter.drawRect(self.rect())
            from card_text import draw_compact_text
            draw_compact_text(painter,self.title,self.summary,scale,
                              width=self.rect().width(),height=self.rect().height())
            painter.restore()
            return
        path = getattr(self, '_outline', None)
        if path is None:
            path = QPainterPath()
            width,height=self.rect().width(),self.rect().height()
            path.moveTo(10,0);path.lineTo(width-12,0);path.lineTo(width,12);path.lineTo(width,height-10)
            path.lineTo(width-10,height);path.lineTo(0,height);path.lineTo(0,10);path.closeSubpath()
            self._outline = path
        if selected:
            painter.setPen(QPen(color.darker(210),8));painter.drawPath(path)
        if highlighted:
            glow=QColor(color.lighter(150));glow.setAlpha(130);painter.setBrush(Qt.BrushStyle.NoBrush);painter.setPen(QPen(glow,7));painter.drawPath(path)
        elif self._hovered:
            glow=QColor(color.lighter(125));glow.setAlpha(55);painter.setBrush(Qt.BrushStyle.NoBrush);painter.setPen(QPen(glow,6));painter.drawPath(path)
        painter.setPen(QPen(color.lighter(125) if highlighted or self._hovered else color,2 if selected or highlighted or self._hovered else 1))
        painter.setBrush(QColor('#292832').lighter(118) if self._hovered else QColor('#292832'));painter.drawPath(path)
        from card_text import text_mode,draw_compact_text
        # The view zoom, rather than the cache painter's transform, is authoritative.
        scale=max(.01,abs(self.board.transform().m11()))
        if self.is_board and text_mode(scale)=='full':
            width=self.rect().width()
            painter.setPen(QPen(color.darker(160),1))
            painter.drawLine(QPointF(16,33),QPointF(width-16,33))
            painter.setFont(QFont('Sans Serif',8,QFont.Weight.Bold))
            painter.setPen(color)
            painter.drawText(16,23,'T'+str(style['tier']))
            caption=TIER_MODULES[style['tier']-1]
            font=painter.font()
            available=width-44-16
            advance=QFontMetricsF(font,painter.device()).horizontalAdvance(caption)
            if advance>available:
                font.setPointSizeF(font.pointSizeF()*available/advance)
                painter.setFont(font)
            metrics=QFontMetricsF(painter.font(),painter.device())
            painter.drawText(44,23,metrics.elidedText(caption,Qt.TextElideMode.ElideRight,available))
            painter.setPen(QColor('#f0edf5'))
            painter.setFont(QFont('Sans Serif',10,QFont.Weight.DemiBold))
            painter.drawText(self.rect().adjusted(17,41,-17,-22),
                             int(Qt.AlignmentFlag.AlignCenter)|int(Qt.TextFlag.TextWrapAnywhere),self.title)
        elif text_mode(scale)=='full':
            painter.setPen(QPen(color.darker(160),1))
            painter.drawLine(QPointF(16,33),QPointF(244,33))
            painter.setPen(color)
            painter.setFont(QFont('Sans Serif',8,QFont.Weight.Bold))
            painter.drawText(16,23,'T'+str(style['tier']))
            painter.drawText(54,23,TIER_MODULES[style['tier']-1])
            painter.setFont(QFont('Sans Serif',10,QFont.Weight.DemiBold))
            painter.setPen(QColor('#f0edf5'))
            title=self.elided_card_text(self.title, painter.font())
            painter.drawText(16,55,title)
            painter.setFont(QFont('Sans Serif',9))
            painter.setPen(QColor('#b8b2c0'))
            summary=self.elided_card_text(self.summary or 'Nhấp đúp để viết mô tả ngắn…', painter.font())
            painter.drawText(16,80,summary)
        else:draw_compact_text(painter,self.title,self.summary,scale,
                               width=self.rect().width(),height=self.rect().height())
        painter.setPen(QPen(color.darker(180),1))
        contact_y=self.rect().height()-5
        for x in range(30,int(self.rect().width())-25,13):
            painter.drawLine(QPointF(x,contact_y),QPointF(x+6,contact_y))
        for key,point in self.PORTS.items():
            radius=12 if self.hover_port==key else 9
            painter.setBrush(QColor('#1e1e24'));painter.setPen(QPen(color,1.5))
            painter.drawEllipse(point,radius,radius)
            painter.drawLine(point+QPointF(-3,0),point+QPointF(3,0))
            painter.drawLine(point+QPointF(0,-3),point+QPointF(0,3))

    def mousePressEvent(self, event):
        if event.button()==Qt.MouseButton.LeftButton and not self.board.view_only:
            self.board.history.commit();self.board.history.tim.stop()
        self._snap_ctrl=bool(event.modifiers()&Qt.KeyboardModifier.ControlModifier)
        self._ctrl_selection=event.button()==Qt.MouseButton.LeftButton and self._snap_ctrl and not self.board.view_only
        self._ctrl_was_selected=self.isSelected()
        self._dragging=event.button()==Qt.MouseButton.LeftButton and not self.board.view_only
        self._drag_start = self.pos() if self._dragging else None
        self.board._snap_card=self;self.board._snap_cache=None
        self._preview_press=event.screenPos()
        self._preview_started=__import__("time").monotonic()
        self._preview_dragged=False
        self.board.quick_preview.hide()
        port=next((key for key,point in self.PORTS.items() if (point-event.pos()).manhattanLength()<16),None)
        if event.button() == Qt.MouseButton.LeftButton and port and not self.board.window.vault.is_locked(self.name) and self.board.connections_enabled() and not self._ctrl_selection:
            self.board.connecting = self.name
            self.board.source_port = port
            self.board.window.statusBar().showMessage('Kéo đến ghi chú khác để tạo đường nối riêng cho bảng')
            event.accept()
            return
        if self._snap_ctrl:
            self.setSelected(True);event.accept()
        else:super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.board.view_only:event.accept();return
        if not getattr(self,'_dragging',False):
            super().mouseMoveEvent(event);return
        self._snap_ctrl=bool(event.modifiers()&Qt.KeyboardModifier.ControlModifier)
        if not self._snap_ctrl:self.board.guides=[];self.board.viewport().update()
        if (event.screenPos()-self._preview_press).manhattanLength()>3:
            self._preview_dragged=True
        self.board.quick_preview.hide()
        if self.board.connecting:
            self.board.draw_connection_preview(self.mapToScene(self.PORTS[self.board.source_port]),event.scenePos())
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        drag_start = self._drag_start
        self._drag_start = None
        if self.board.connecting:
            source = self.board.connecting
            target = None
            for item in self.board.scene().items(event.scenePos()):
                while item is not None and not isinstance(item, Card):
                    item = item.parentItem()
                if isinstance(item, Card) and item.name != source:
                    target = item.name
                    break
            if target and self.board.window.vault.is_locked(target):target=None
            source_port=self.board.source_port
            destination=self.board.cards[target] if target else None
            target_port=min(destination.PORTS,key=lambda key:(destination.mapToScene(destination.PORTS[key])-event.scenePos()).manhattanLength()) if destination else None
            self.board.cancel_connection()
            if target:
                self.board.window.add_connection(source,target,source_port,target_port)
            event.accept()
            return
        self._dragging=False
        self.board.edge_redraw_timer.stop()
        self.board.redraw_edges(geometry_only=True)
        self.board.guides=[];self.board.viewport().update()
        moved=(event.screenPos()-getattr(self,'_preview_press',event.screenPos())).manhattanLength()
        if getattr(self,'_ctrl_selection',False) and moved<=3:
            self.setSelected(not self._ctrl_was_selected);event.accept();return
        super().mouseReleaseEvent(event)
        if event.button() == Qt.MouseButton.LeftButton and drag_start is not None and self.pos() != drag_start:
            for item in self.scene().selectedItems():
                if isinstance(item, Card):
                    item.setSelected(False)
        if event.button()==Qt.MouseButton.LeftButton and moved>3:
            self.board.history.tim.stop();self.board.window.save_layout();self.board.history.commit();self.board.window.statusBar().showMessage('Đã di chuyển ghi chú · Ctrl+Z để hoàn tác',2500)
        if (not self.is_board and event.button()==Qt.MouseButton.LeftButton
                and not getattr(self,'_ctrl_selection',False)
                and not getattr(self,'_preview_dragged',False)
                and moved<=3
                and __import__("time").monotonic()-getattr(self,"_preview_started",0)<0.35
                and len(self.board.scene().selectedItems())==1):
            self.board.quick_preview.show_note(self.name)

    def mouseDoubleClickEvent(self, event):
        self._preview_dragged=True
        self.board.quick_preview.hide()
        if self.is_board:
            if event.button()==Qt.MouseButton.LeftButton:
                window,name=self.board.window,self.name
                QTimer.singleShot(0,lambda:window.edit(name))
        else:self.board.window.edit(self.name)
        event.accept()

    def itemChange(self, change, value):
        if change == self.GraphicsItemChange.ItemPositionChange and self.scene() and self.board.window.vault and self.board.window.vault.is_locked(self.name):
            return self.pos()
        if change==self.GraphicsItemChange.ItemPositionChange and self.scene() and getattr(self,'_dragging',False):
            value=self.board.snap_position(self,value,getattr(self,'_snap_ctrl',False))
        if change == self.GraphicsItemChange.ItemPositionHasChanged and self.scene():
            if getattr(self.board,'_snap_card',None) is not self:self.board._snap_cache=None
            if getattr(self.board,'_route_index',None) is not None:self.board._route_index.changed(self.name)
            self.board._dirty_cards.add(self.name)
            if hasattr(self.board,'overview'):self.board.overview.invalidate()
            if getattr(self.board,"batch_moving",False):return super().itemChange(change,value)
            grabber=self.scene().mouseGrabberItem()
            if getattr(self,'_dragging',False) or getattr(grabber,'_dragging',False):
                self._preview_dragged=True
                if not self.board.edge_redraw_timer.isActive():
                    self.board.edge_redraw_timer.start()
            else:
                self.board.redraw_edges(geometry_only=True)
            self.board.update_palette_position()
            self.board.window.layout_timer.start()
            if hasattr(self.board,'history'):self.board.history.changed()
        return super().itemChange(change, value)

class Board(QGraphicsView):
    def palette_at(self, position):
        palette = self.palette
        return palette is not None and palette.isVisible() and palette.contains(
            palette.mapFromScene(self.mapToScene(position))
        )

    def __init__(self, window):
        super().__init__()
        self.window = window
        self.setScene(QGraphicsScene(self))
        self.cards, self.edges = {}, []
        self._route_index=None
        self._dirty_cards=set();self._edge_map={};self._adjacency={};self._edge_topology=None;self._loop_pairs=set()
        self.edge_redraw_timer=QTimer(self)
        self.edge_redraw_timer.setSingleShot(True)
        self.edge_redraw_timer.setInterval(16)
        self.edge_redraw_timer.timeout.connect(lambda:self.redraw_edges(geometry_only=True))
        self.guides=[]
        from quick_preview import QuickPreview
        self.quick_preview=QuickPreview(self)
        self.connecting = None
        self.hovered_connection=None
        self.drop_preview=None;self.setAcceptDrops(True)
        from board_insert import BoardPlacement
        self.placement=BoardPlacement(self)
        self.rewiring=None
        self.pipe_press=None
        self.port_press=None
        self.port_hold_timer=QTimer(self);self.port_hold_timer.setSingleShot(True);self.port_hold_timer.setTimerType(Qt.TimerType.PreciseTimer);self.port_hold_timer.setInterval(1000)
        self.port_hold_timer.timeout.connect(self.long_press_port)
        from port_hold import PortHoldRing
        self.port_hold_ring=PortHoldRing(self)
        self.connection_preview = None
        self.source_port = 'right'
        self.setMouseTracking(True)
        self.edge_editor=None
        self.edge_click_pair=None;self.edge_click_count=0;self.edge_click_position=None
        self.edge_click_timer=QTimer(self)
        self.edge_click_timer.setSingleShot(True)
        self.edge_click_timer.timeout.connect(self.finish_edge_click)
        self.flow_phase = 0
        self.palette = None
        self.palette_name = None
        self.flow_timer = QTimer(self)
        self.flow_timer.setInterval(40)
        self.flow_timer.timeout.connect(self.animate_pipes)
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        # Repaint the canvas together while dragging nodes and rerouting edges.
        self.setViewportUpdateMode(self.ViewportUpdateMode.FullViewportUpdate)
        self.setDragMode(self.DragMode.ScrollHandDrag)
        self.setTransformationAnchor(self.ViewportAnchor.AnchorUnderMouse)
        self.setBackgroundBrush(QColor('#1e1e1e'))
        self.scene().selectionChanged.connect(self.selection_changed)
        self.setSceneRect(-20000, -20000, 40000, 40000)
        from board_history import BoardHistory
        self.history=BoardHistory(self)
        self._pan_restore_timer=QTimer(self);self._pan_restore_timer.setSingleShot(True);self._pan_restore_timer.setInterval(160)
        self._pan_restore_timer.timeout.connect(self.finish_camera_pan)
        self._zoom_input_timer = QTimer(self)
        self._zoom_input_timer.setSingleShot(True)
        self._zoom_input_timer.setInterval(16)
        self._zoom_input_timer.timeout.connect(self.apply_pending_zoom)
        self._pending_zoom = None
        self.horizontalScrollBar().valueChanged.connect(self.camera_changed)
        self.verticalScrollBar().valueChanged.connect(self.camera_changed)
        self.grabGesture(Qt.GestureType.PinchGesture)
        from pipe_junctions import PipeJunctions
        self.junctions=PipeJunctions(self)
        from pipe_preview import PipePreviewPanel
        self.pipe_preview_panel = PipePreviewPanel(self)
        from open_notes_button import OpenNotesButton
        self.open_notes_button=OpenNotesButton(self)
        self.batch_moving=False
        from board_regions import BoardRegions
        self.regions=BoardRegions(self)
        from edge_autopan import EdgeAutoPan
        self.edge_autopan=EdgeAutoPan(self)
        from board_overview import BoardOverview
        self.overview=BoardOverview(self)
        self._hover_modified=set()
        from board_tiers import BoardTiers
        self.tiers=BoardTiers(self)
        from power_flow import PowerFlow
        self.power_flow=PowerFlow(self)

    def itemAt(self,position):
        item=super().itemAt(position)
        # Cards, widgets and junction ports retain priority over nearby pipes.
        if item is not None and not isinstance(item,Pipe):return item
        if not hasattr(self,'junctions'):return item
        from pipe_interactions import nearest_pipe
        return nearest_pipe(self,position) or item

    def link_hover_enabled(self):
        return bool(self.window.active_board)

    def hover_pipe_at(self,position):
        if not self.link_hover_enabled():
            if self.hovered_connection or getattr(self,'_branch_hover',False):self.set_hover_connection(None)
            return
        from pipe_junctions import BranchPipe
        item=self.itemAt(position);item=getattr(item,'owner',item)
        if isinstance(item,BranchPipe):self.junctions.highlight(item.branch_id)
        elif isinstance(item,Pipe):self.set_hover_connection(item.data(0))
        elif self.hovered_connection is not None or getattr(self,'_branch_hover',False):self.set_hover_connection(None)
        self._branch_hover=isinstance(item,BranchPipe)

    def set_hover_connection(self,pair,force=False):
        pair=tuple(pair) if pair else None
        if not self.link_hover_enabled() or pair not in self.window.connections or self.connecting or self.rewiring:pair=None
        if not force and pair==self.hovered_connection and not getattr(self,'_branch_hover',False):return
        self._branch_hover=False
        self.hovered_connection=pair
        from PyQt6 import sip
        for item in self._hover_modified:
            if not sip.isdeleted(item):item.setOpacity(1.);item.setZValue(getattr(item,'_base_z',item.zValue()));item.update()
        self._hover_modified=set()
        if pair and not getattr(getattr(self,'overview',None),'active',False):
            visible=self.mapToScene(self.viewport().rect()).boundingRect()
            for item in self.scene().items(visible):
                owner=getattr(item,'owner',item)
                if isinstance(item,Card):opacity=1. if item.name in pair else .32
                elif isinstance(owner,Pipe):opacity=1. if owner.data(0)==pair else .25
                else:continue
                if opacity!=1.:item.setOpacity(opacity);self._hover_modified.add(item)
        if pair:
            edge=self._edge_map.get(pair)
            if edge and not sip.isdeleted(edge):edge.setZValue(-.25);edge.update();self._hover_modified.add(edge)
        self.viewport().update()
        if hasattr(self,'power_flow'):self.power_flow.sync()

    @property
    def view_only(self):
        return bool(self.window.boards and self.window.active_board and (self.window.board_file_locked() or self.window.boards.get(self.window.active_board).get('view_only',False)))

    def dragged_card(self,event):
        if self.view_only or not self.window.active_board:return None
        from explorer_drag import MIME
        if event.source() is not self.window.list or not event.mimeData().hasFormat(MIME):return None
        try:name=bytes(event.mimeData().data(MIME)).decode('utf-8')
        except UnicodeDecodeError:return None
        if Path(name).suffix.lower()=='.vlaw':
            target=self.window.boards.identity_for_path(name)
            if not target or target==self.window.active_board:return None
        elif name not in self.window.names:return None
        return name if not self.window.vault.is_locked(name) else None

    def clear_drop_preview(self):
        from PyQt6 import sip
        if self.drop_preview is not None and not sip.isdeleted(self.drop_preview) and self.drop_preview.scene():self.scene().removeItem(self.drop_preview)
        self.drop_preview=None

    def dragEnterEvent(self,event):
        if self.dragged_card(event):event.setDropAction(Qt.DropAction.CopyAction);event.accept()
        else:event.ignore()

    def dragMoveEvent(self,event):
        name=self.dragged_card(event)
        if not name:event.ignore();self.clear_drop_preview();return
        if self.drop_preview is None:
            self.drop_preview=QGraphicsRectItem(0,0,card_width(name),card_height(name))
            pen=QPen(QColor('#b596ff'),2,Qt.PenStyle.DashLine);pen.setCosmetic(True)
            self.drop_preview.setPen(pen);self.drop_preview.setBrush(QColor(168,139,250,35));self.drop_preview.setZValue(10);self.scene().addItem(self.drop_preview)
        self.drop_preview.setPos(self.mapToScene(event.position().toPoint()))
        event.setDropAction(Qt.DropAction.CopyAction);event.accept()

    def dragLeaveEvent(self,event):
        self.clear_drop_preview();event.accept()

    def dropEvent(self,event):
        name=self.dragged_card(event);self.clear_drop_preview()
        if not name:event.ignore();return
        if name in self.cards:
            from board_find import reveal_card
            reveal_card(self.window,name)
            self.window.statusBar().showMessage('“'+self.cards[name].title+'” đã có trên bảng · Đã chuyển đến vị trí thẻ',6000)
            event.setDropAction(Qt.DropAction.CopyAction);event.accept();return
        position=self.mapToScene(event.position().toPoint());self.history.commit()
        self.window.add_to_board([name]);self.cards[name].setPos(position)
        self.scene().clearSelection();self.cards[name].setSelected(True)
        self.window.save_layout();self.history.commit()
        self.window.statusBar().showMessage('Đã thêm “'+Path(name).stem+'” vào bảng · Tệp vẫn ở thư mục cũ')
        event.setDropAction(Qt.DropAction.CopyAction);event.accept()

    def snap_position(self,card,pos,ctrl=None):
        # Strong attraction only while Ctrl is held; consistent screen-pixel range.
        self.guides=[]
        if ctrl is None:ctrl=bool(QApplication.keyboardModifiers()&Qt.KeyboardModifier.ControlModifier)
        if not ctrl:return pos
        threshold=18/max(.01,self.transform().m11())
        if len([c for c in self.scene().selectedItems() if isinstance(c,Card)])>1:return pos
        from bisect import bisect_left
        if getattr(self,'_snap_card',None) is not card or getattr(self,'_snap_cache',None) is None:
            self._snap_card=card
            others=[other for other in self.cards.values() if other is not card and other.isVisible() and not other.isSelected()]
            self._snap_cache=(sorted({other.x() for other in others}),sorted({other.y() for other in others}))
        axes=[None,None]
        for axis,values in enumerate(self._snap_cache):
            current=pos.x() if axis==0 else pos.y();index=bisect_left(values,current)
            for base in values[max(0,index-1):index+1]:
                delta=base-current
                if abs(delta)<threshold and (axes[axis] is None or abs(delta)<abs(axes[axis][0])):axes[axis]=(delta,base)
        result=QPointF(pos)
        for axis,candidate in enumerate(axes):
            if candidate:
                delta,line=candidate
                if axis==0:result.setX(result.x()+delta)
                else:result.setY(result.y()+delta)
                self.guides.append((axis,line))
        return result

    def drawForeground(self,painter,rect):
        super().drawForeground(painter,rect)
        if hasattr(self,"regions"):self.regions.foreground(painter)
        pen=QPen(QColor(180,165,215,110),1,Qt.PenStyle.DashLine);pen.setCosmetic(True);painter.setPen(pen)
        for axis,line in self.guides:
            if axis==0:painter.drawLine(QPointF(line,rect.top()),QPointF(line,rect.bottom()))
            else:painter.drawLine(QPointF(rect.left(),line),QPointF(rect.right(),line))

    def attached_ports(self,hit):
        result=[];data=self.window.boards.get(self.window.active_board)
        for pair in self.window.connections:
            forward=self.cards[pair[1]].x()>=self.cards[pair[0]].x()
            ports=data.get('ports',{}).get('\n'.join(pair),{})
            for endpoint,node,default in [('source',pair[0],'right' if forward else 'left'),('target',pair[1],'left' if forward else 'right')]:
                if node==hit[0] and ports.get(endpoint,default)==hit[1]:result.append((pair,endpoint))
        return result

    def connections_enabled(self):
        return bool(self.window.active_board) and not self.view_only and self.transform().m11()>=0.55-1e-9

    def start_connection(self,hit):
        if not self.connections_enabled():return
        self.quick_preview.hide()
        self.connecting,self.source_port=hit

    def long_press_port(self):
        if not self.port_press:return
        hit, _, position = self.port_press
        self.port_press = None
        self.choose_rewire_at({'kind':'note', 'note':hit[0], 'port':hit[1]}, position)

    def choose_rewire_at(self, endpoint, position):
        from branch_graph import describe

        self.port_hold_ring.stop()
        if not self.connections_enabled():
            return
        menu = QMenu(self)
        menu.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        menu.addSection('Chọn đường liên kết cần chuyển')
        if endpoint['kind'] == 'note':
            for pair, side in self.attached_ports((endpoint['note'], endpoint['port'])):
                label = ' → '.join(self.cards[name].title for name in pair)
                menu.addAction(label, lambda checked=False, p=pair, s=side: self.begin_rewire(p, s))
        junctions = self.junctions
        links = junctions.data()
        for identity, side in junctions.attached(endpoint):
            link = junctions._branch_links[identity]
            label = describe(links, link['source']) + ' → ' + describe(links, link['target'])
            menu.addAction(label, lambda checked=False, i=identity, s=side: junctions.begin_rewire(endpoint, i, s))
        menu.popup(self.viewport().mapToGlobal(position))

    def port_at(self,position):
        if not self.connections_enabled():return None
        scene_pos=self.mapToScene(position)
        # Use screen-pixel distance for easy clicking even when zoomed out.
        best=None;distance=20
        query=self.mapToScene(QRect(position.x()-20,position.y()-20,41,41)).boundingRect()
        for card in self.scene().items(query):
            if not isinstance(card,Card):continue
            name=card.name
            if self.window.vault.is_locked(name):continue
            for port,point in card.PORTS.items():
                pixel=self.mapFromScene(card.mapToScene(point))
                delta=pixel-position
                value=(delta.x()**2+delta.y()**2)**0.5
                if value<distance: best=(name,port);distance=value
        return best

    def begin_rewire(self,pair,endpoint):
        if any(self.window.vault.is_locked(name) for name in pair):return
        if not self.connections_enabled():return
        self.port_hold_timer.stop();self.port_hold_ring.stop();self.port_press=None
        self.quick_preview.hide()
        self.cancel_edge_click()
        self.rewiring=(tuple(pair),endpoint)
        self.connecting=None
        self.pipe_press=None
        self.redraw_edges()
        self.window.statusBar().showMessage('Chuyển đầu ống: chọn cổng + khác trên cùng ghi chú • Bấm nền hoặc Esc để hủy')

    def finish_rewire(self,hit):
        if self.view_only:return False
        if not self.rewiring:return False
        pair,endpoint=self.rewiring
        expected=pair[0] if endpoint=='source' else pair[1]
        if not hit or hit[0]!=expected:return False
        data=self.window.boards.get(self.window.active_board)
        key='\n'.join(pair)
        forward=self.cards[pair[1]].x()>=self.cards[pair[0]].x()
        old=data.setdefault('ports',{}).get(key)
        ports=dict(old or {'source':'right' if forward else 'left','target':'left' if forward else 'right'})
        ports[endpoint]=hit[1]
        data['ports'][key]=ports
        try:self.window.boards.save()
        except Exception as error:
            if old is None:data['ports'].pop(key,None)
            else:data['ports'][key]=old
            QMessageBox.warning(self,'Không lưu được cổng nối',str(error));return False
        self.cancel_connection()
        self.window.statusBar().showMessage('Đã chuyển cổng nối • Giữ nguyên quan hệ, tên và màu')
        return True

    def rewire_preview(self,position):
        self.edge_autopan.update(position)
        pair,endpoint=self.rewiring
        data=self.window.boards.get(self.window.active_board)
        forward=self.cards[pair[1]].x()>=self.cards[pair[0]].x()
        ports=data.get('ports',{}).get('\n'.join(pair),{})
        start=self.cards[pair[0]].mapToScene(self.cards[pair[0]].PORTS[ports.get('source','right' if forward else 'left')])
        end=self.cards[pair[1]].mapToScene(self.cards[pair[1]].PORTS[ports.get('target','left' if forward else 'right')])
        cursor=self.mapToScene(position)
        source_side=ports.get('source','right' if forward else 'left');target_side=ports.get('target','left' if forward else 'right')
        hit=self.port_at(position)
        if hit and hit[0]==pair[0 if endpoint=='source' else 1]:
            cursor=self.cards[hit[0]].mapToScene(self.cards[hit[0]].PORTS[hit[1]])
            if endpoint=='source':source_side=hit[1]
            else:target_side=hit[1]
        from branch_routing import note_path
        path=note_path(self,cursor if endpoint=='source' else start,end if endpoint=='source' else cursor,pair[0],pair[1],source_side,target_side,data.get('edge_styles',{}).get('\n'.join(pair),{}).get('route_gap',64),align_frames=bool(hit and hit[0]==pair[0 if endpoint=='source' else 1]))
        if self.connection_preview is None:
            self.connection_preview=Pipe(path,style_for(self.window,pair[1])['color'],self)
            self.scene().addItem(self.connection_preview)
            self.connection_preview.setZValue(-0.5)
        else:
            self.connection_preview.setPath(path)

    def mousePressEvent(self,event):
        if self.pipe_preview_panel.contains_pointer(event.globalPosition().toPoint()):
            event.accept()
            return
        self.pipe_preview_panel.hide()
        self.setViewportUpdateMode(self.ViewportUpdateMode.FullViewportUpdate)
        if self.palette_at(event.position().toPoint()):
            super().mousePressEvent(event)
            return
        if event.button()==Qt.MouseButton.LeftButton and event.modifiers()&Qt.KeyboardModifier.ControlModifier and not self.view_only and isinstance(self.itemAt(event.position().toPoint()),Card):
            super().mousePressEvent(event);return
        if self.regions.press(event):return
        if self.junctions.press(event):return
        if self.view_only:
            if isinstance(self.itemAt(event.position().toPoint()),Pipe):event.accept();return
            if self.itemAt(event.position().toPoint()) is None:self.quick_preview.hide()
            super().mousePressEvent(event);return
        if not self.connections_enabled() and (self.connecting or self.rewiring or self.port_press):self.cancel_connection()
        self.port_hold_timer.stop();self.port_hold_ring.stop()
        self.pipe_press=None
        self.port_press=None
        if event.button()==Qt.MouseButton.LeftButton:
            position=event.position().toPoint()
            blank=self.itemAt(position) is None and self.port_at(position) is None
            if blank and not self.connecting and not self.rewiring:
                if self.register_blank_click(position):
                    event.accept();return
            else:
                self._blank_click_count=0
        else:
            self._blank_click_count=0
        if self.rewiring and event.button()==Qt.MouseButton.LeftButton:
            hit=self.port_at(event.position().toPoint())
            if not self.finish_rewire(hit) and hit is None:
                self._blank_cancel=__import__('time').monotonic();self.cancel_connection()
            event.accept();return
        if event.button()==Qt.MouseButton.LeftButton and not self.connecting:
            hit=self.port_at(event.position().toPoint())
            attached=self.attached_ports(hit) if hit else []
            if attached:
                self.quick_preview.hide()
                self.cancel_edge_click()
                self.port_press=(hit,attached[0],event.position().toPoint())
                self.port_hold_timer.start()
                self.port_hold_ring.start(hit,self.port_hold_timer.interval())
                self.window.statusBar().showMessage('Giữ dấu + 1 giây để chọn đường cần chuyển • Kéo nhanh để chuyển đầu ống')
                event.accept();return
            item=self.itemAt(event.position().toPoint())
            if isinstance(item,Pipe):
                position=event.position().toPoint()
                start=self.mapFromScene(item.path().pointAtPercent(0));end=self.mapFromScene(item.path().pointAtPercent(1))
                endpoint='source' if (position-start).manhattanLength()<(position-end).manhattanLength() else 'target'
                near=min((position-start).manhattanLength(),(position-end).manhattanLength())<90
                if near:self.pipe_press=(tuple(item.data(0)),endpoint,position)
            if isinstance(item,Pipe) and (self.window.prefs.get('triple_click_unlink',True) or self.pipe_press):
                self.register_edge_click(item.data(0),event.position().toPoint())
                event.accept();return
            self.cancel_edge_click()
        if event.button()==Qt.MouseButton.LeftButton:
            hit=self.port_at(event.position().toPoint())
            if self.connecting:
                if hit and hit[0]!=self.connecting:
                    source,port=self.connecting,self.source_port
                    self.cancel_connection()
                    self.window.add_connection(source,hit[0],port,hit[1])
                elif not hit:
                    self._blank_cancel=__import__('time').monotonic()
                    self.cancel_connection()
                    self.window.statusBar().showMessage('Đã hủy tạo đường nối')
                event.accept();return
            if hit:
                self.quick_preview.hide()
                self.connecting,self.source_port=hit
                self.window.statusBar().showMessage('Chọn cổng + ở đích để nối • Esc hủy • Vẫn có thể giữ chuột và kéo')
                event.accept();return
        if event.button()==Qt.MouseButton.LeftButton and self.itemAt(event.position().toPoint()) is None:self.quick_preview.hide()
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self,event):
        if self.palette_at(event.position().toPoint()):
            super().mouseDoubleClickEvent(event)
            return
        junction=self.junctions.hit(event.position().toPoint())
        if junction and junction['kind']!='note':event.accept();return
        if self.view_only and not isinstance(self.itemAt(event.position().toPoint()),Card):event.accept();return
        item=self.itemAt(event.position().toPoint())
        from pipe_junctions import BranchPipe
        if event.button()==Qt.MouseButton.LeftButton and isinstance(item,BranchPipe):
            self.junctions.register_click(item.branch_id,event.position().toPoint());event.accept();return
        if event.button()==Qt.MouseButton.LeftButton and item is None:
            recently_cancelled=__import__('time').monotonic()-getattr(self,'_blank_cancel',0)<QApplication.doubleClickInterval()/1000
            if self.connecting or self.rewiring or recently_cancelled:self.cancel_connection()
            else:self.register_blank_click(event.position().toPoint())
            event.accept();return
        if event.button()==Qt.MouseButton.LeftButton and isinstance(item,Pipe) and self.window.prefs.get('triple_click_unlink',True):
            self.register_edge_click(item.data(0),event.position().toPoint());event.accept();return
        super().mouseDoubleClickEvent(event)

    def register_blank_click(self,position):
        if self.view_only:return False
        now=__import__('time').monotonic()
        previous=getattr(self,'_blank_click_position',None)
        near=previous is not None and (position-previous).manhattanLength()<=QApplication.startDragDistance()
        timely=now-getattr(self,'_blank_click_time',0)<=QApplication.doubleClickInterval()/1000
        recently_cancelled=now-getattr(self,'_blank_cancel',0)<=QApplication.doubleClickInterval()/1000
        if recently_cancelled:
            self._blank_click_count=0
            return False
        self._blank_click_count=getattr(self,'_blank_click_count',0)+1 if near and timely else 1
        self._blank_click_position=position
        self._blank_click_time=now
        if self._blank_click_count==3:
            self._blank_click_count=0
            self.window.create_at(self.mapToScene(position))
            return True
        return False

    def cancel_edge_click(self):
        self.edge_click_timer.stop();self.edge_click_pair=None;self.edge_click_count=0

    def register_edge_click(self,pair,position):
        if self.view_only:return
        pair=tuple(pair)
        near=self.edge_click_position is not None and (position-self.edge_click_position).manhattanLength()<=QApplication.startDragDistance()*2
        if self.edge_click_timer.isActive() and self.edge_click_pair==pair and near:
            self.edge_click_count+=1
        else:self.edge_click_count=1
        self.edge_click_pair=pair;self.edge_click_position=position
        if self.edge_click_count>=3 and self.window.prefs.get('triple_click_unlink',True):
            self.cancel_edge_click()
            if self.edge_editor:self.edge_editor.close()
            self.window.remove_connection(pair)
            self.window.statusBar().showMessage('Đã bỏ liên kết và dẫn chiếu do bảng quản lý')
        else:self.edge_click_timer.start(QApplication.doubleClickInterval())

    def finish_edge_click(self):
        pair=self.edge_click_pair;self.cancel_edge_click()
        if pair in self.window.connections:self.edit_connection(pair)

    def mouseMoveEvent(self,event):
        panel = self.pipe_preview_panel
        if panel.isVisible():
            item = self.itemAt(event.position().toPoint())
            if getattr(item, 'owner', item) is panel.pipe:
                panel.dismiss.stop()
            else:
                panel.leave_later()
        if self.regions.move(event):return
        if self.junctions.move(event):return
        blank_start=getattr(self,'_blank_click_position',None)
        if blank_start is not None and (event.position().toPoint()-blank_start).manhattanLength()>QApplication.startDragDistance():
            self._blank_click_count=0
        if self.port_press and event.buttons() & Qt.MouseButton.LeftButton:
            hit,(pair,endpoint),start=self.port_press
            if (event.position().toPoint()-start).manhattanLength()>QApplication.startDragDistance() and self.port_at(event.position().toPoint())!=hit:
                self.port_press=None
                self.begin_rewire(pair,endpoint)
            else:
                event.accept();return
        if self.pipe_press and event.buttons() & Qt.MouseButton.LeftButton:
            pair,endpoint,start=self.pipe_press
            if (event.position().toPoint()-start).manhattanLength()>QApplication.startDragDistance():
                self.begin_rewire(pair,endpoint)
        if self.rewiring:
            self.rewire_preview(event.position().toPoint());event.accept();return
        if self.connecting:
            card=self.cards.get(self.connecting)
            if card:
                self.draw_connection_preview(card.mapToScene(card.PORTS[self.source_port]),self.mapToScene(event.position().toPoint()))
            event.accept();return
        super().mouseMoveEvent(event)
        # Do not dim/repaint the whole graph for pipes passing under a held
        # hand-drag cursor. Normal hover returns when the pointer moves freely.
        if not event.buttons():self.hover_pipe_at(event.position().toPoint())

    def mouseReleaseEvent(self,event):
        if self.palette is not None and self.scene().mouseGrabberItem() is self.palette:
            super().mouseReleaseEvent(event)
            return
        if self.regions.release(event):return
        if self.junctions.release(event):return
        if event.button()==Qt.MouseButton.LeftButton:
            self.port_hold_timer.stop()
            if not self.port_hold_ring.ready:self.port_hold_ring.stop()
        if self.port_press and event.button()==Qt.MouseButton.LeftButton:
            hit,_,_=self.port_press
            self.port_press=None
            self.start_connection(hit)
            event.accept();return
        self.pipe_press=None
        if self.rewiring and event.button()==Qt.MouseButton.LeftButton:
            self.finish_rewire(self.port_at(event.position().toPoint()))
            event.accept();return
        if self.connecting and event.button()==Qt.MouseButton.LeftButton:
            hit=self.port_at(event.position().toPoint())
            if hit and hit[0]!=self.connecting:
                source,port=self.connecting,self.source_port
                self.cancel_connection()
                self.window.add_connection(source,hit[0],port,hit[1])
            event.accept();return
        super().mouseReleaseEvent(event)

    def edit_connection(self,pair):
        if any(self.window.vault.is_locked(name) for name in pair):return
        if self.view_only:return
        if self.edge_editor:
            self.edge_editor.close()
        self.show_palette(None)
        data=self.window.boards.get(self.window.active_board)
        key='\n'.join(pair)
        original=data.get('edge_styles',{}).get(key,{})
        ensure_categories(data)
        dialog=QDialog(self.window)
        dialog.setWindowTitle('Tùy chỉnh liên kết');dialog.setMaximumWidth(min(620,dialog.screen().availableGeometry().width()-40));dialog.resize(min(520,dialog.maximumWidth()),220)
        layout=QVBoxLayout(dialog)
        title=QLabel(Path(pair[0]).stem+' → '+Path(pair[1]).stem);title.setObjectName('connectionEndpoints');title.setTextFormat(Qt.TextFormat.PlainText);title.setWordWrap(True);title.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred);layout.addWidget(title)
        label=QLineEdit(original.get('label',''));label.setMaxLength(200)
        label.setPlaceholderText('Ghi chú riêng dưới đường ống, ví dụ: hello…')
        show_note=QCheckBox('Hiện ô ghi chú riêng bên dưới đường ống')
        show_note.setChecked(original.get('show_note',bool(original.get('label'))))
        layout.addWidget(show_note);layout.addWidget(label)
        layout.addWidget(QLabel('Phân loại quan hệ — hiển thị phía trên đường ống'))
        category_fields={}
        for category in data['relation_categories']:
            field=QCheckBox(category['name'])
            field.setChecked(category['id'] in data.get('edge_categories',{}).get(key,[]))
            category_fields[category['id']]=field;layout.addWidget(field)
        route_gap=QDoubleSpinBox();route_gap.setObjectName('routeGap');route_gap.setAccessibleName('Khoảng vòng ra ngoài');route_gap.setRange(16,10000);route_gap.setDecimals(0);route_gap.setSuffix(' đơn vị');route_gap.setSingleStep(16);route_gap.setValue(original.get('route_gap',64));route_gap.setToolTip('Tăng để kéo đoạn ngoài ra xa; giảm để thu gần lại. Tính theo bảng, không phụ thuộc thu phóng.');layout.addWidget(route_gap)
        chosen={'color':''}
        save=QPushButton('Lưu liên kết');save.setObjectName('primary');layout.addWidget(save)
        def commit():
            try:
                self.history.commit()
                data.setdefault('edge_categories',{})[key]=[identity for identity,field in category_fields.items() if field.isChecked()]
                data.setdefault('edge_styles',{})[key]={'label':label.text().strip(),'show_note':show_note.isChecked(),'color':chosen['color'],'routing':'circuit','route_gap':route_gap.value()}
                self.window.boards.save();self.redraw_edges();self.history.commit()
                for document in self.window.documents.values():document.refresh_relations()
                dialog.accept()
            except Exception as error: QMessageBox.warning(dialog,'Chưa lưu được',str(error))
        save.clicked.connect(commit)
        dialog.category_fields=category_fields
        dialog.show_note_field=show_note
        dialog.label_field=label;dialog.route_gap_field=route_gap;dialog.chosen=chosen;dialog.commit=commit
        self.edge_editor=dialog
        dialog.show()

    def animate_pipes(self):
        if not self.power_flow.allowed():self.flow_timer.stop();return
        if __import__('time').monotonic()<getattr(self,'_camera_busy_until',0) or self.scene().mouseGrabberItem() is not None or self.connecting or self.rewiring:return
        self.flow_phase=(self.flow_phase+self.flow_timer.interval()*.045)%100000
        self.setViewportUpdateMode(self.ViewportUpdateMode.MinimalViewportUpdate)
        for item,strips in self.power_flow.visible_pipes():
            for strip in strips:item.arrows.update(strip)

    def update_palette_position(self):
        if self.palette and self.palette_name in self.cards:
            card=self.cards[self.palette_name]
            self.palette.setPos(card.pos()+QPointF(-30,126))
            if self.quick_preview.isVisible():self.quick_preview.reposition()

    def set_style(self,name,tier=None,color=None):
        if self.window.board_file_locked() or self.window.vault.is_locked(name):return
        data=self.window.boards.get(self.window.active_board)
        style=data.setdefault('styles',{}).setdefault(name,style_for(self.window,name))
        if tier is not None:
            style['tier']=tier
            style['color']=COLORS[tier-1]
            style['custom_color']=False
        if color is not None:
            style['tier']=COLORS.index(color)+1;style['color']=color;style['custom_color']=False
        if hasattr(self,'tier_choice') and self.palette_name==name:
            self.tier_choice.blockSignals(True);self.tier_choice.setCurrentIndex(style['tier']-1);self.tier_choice.blockSignals(False)
        self.window.boards.save()
        self.cards[name].update()
        self.redraw_edges()

    def show_palette(self,name):
        if self.palette:
            self.scene().removeItem(self.palette)
            self.palette=None
        self.palette_name=name
        if not name: return
        widget=QWidget(); widget.setObjectName('cardPalette')
        layout=QVBoxLayout(widget);layout.setContentsMargins(10,8,10,8)
        row=QHBoxLayout()
        row.addWidget(QLabel('Bậc'))
        tier=QComboBox();tier.addItems(['T'+str(i)+' · '+TIER_MODULES[i-1].replace(' MODULE','').title()+' · '+TIER_NAMES[i-1] for i in range(1,11)])
        self.tier_choice=tier
        tier.setCurrentIndex(style_for(self.window,name)['tier']-1)
        tier.currentIndexChanged.connect(lambda index:self.set_style(name,tier=index+1))
        row.addWidget(tier);row.addWidget(QLabel('T1 cao nhất → T10'))
        layout.addLayout(row)
        colors=QHBoxLayout()
        for color in COLORS:
            button=QPushButton();button.setFixedSize(22,22)
            button.setStyleSheet('background:'+color+';border:1px solid #bbb;border-radius:5px; padding:0;')
            button.setToolTip(color)
            button.clicked.connect(lambda checked=False,c=color:self.set_style(name,color=c))
            colors.addWidget(button)
        layout.addLayout(colors)
        self.palette=self.scene().addWidget(widget)
        self.palette.setZValue(50)
        self.update_palette_position()

    def pipe_path(self,a,b,source_side='right',target_side=None,gap=64):
        rails={}
        if source_side==target_side and source_side in ('top','bottom','left','right'):
            vertical=source_side in ('top','bottom')
            low,high=sorted((a.x(),b.x()) if vertical else (a.y(),b.y()))
            values=[a.y(),b.y()] if vertical else [a.x(),b.x()]
            # Only cards intersecting the rail are obstacles. A range-wide
            # extremum lets an unrelated distant card stretch every U/C pipe.
            from PyQt6.QtCore import QRectF
            outward=-1 if source_side in ('top','left') else 1
            rail=(min(values)-gap) if outward<0 else (max(values)+gap)
            while True:
                strip=QRectF(low,rail-8,high-low,16) if vertical else QRectF(rail-8,low,16,high-low)
                blockers=[]
                for item in self.scene().items(strip):
                    if not isinstance(item,Card):continue
                    body=item.mapRectToScene(item.rect())
                    if not body.intersects(strip):continue
                    blockers.append((body.top() if outward<0 else body.bottom()) if vertical else (body.left() if outward<0 else body.right()))
                if not blockers:break
                rail=(min(blockers)-gap) if outward<0 else (max(blockers)+gap)
            rails[source_side+'_rail']=rail
        return orthogonal_path(a,b,source_side,target_side,**rails)

    def draw_connection_preview(self,a,b,path=None):
        self.edge_autopan.update()
        if self.connection_preview:
            self.scene().removeItem(self.connection_preview)
        hit=self.port_at(self.mapFromScene(b))
        if path is None:
            junction=self.junctions.hit(self.mapFromScene(b))
            if junction and junction['kind']!='note' and self.connecting:
                from branch_routing import branch_path
                from branch_graph import note_endpoint
                end=self.junctions.point(junction)
                path=branch_path(self,a,end,note_endpoint(self.connecting,self.source_port),junction) if end is not None else self.pipe_path(a,b,self.source_port)
            else:
                from branch_routing import note_path
                end=self.cards[hit[0]].mapToScene(self.cards[hit[0]].PORTS[hit[1]]) if hit else b
                path=note_path(self,a,end,self.connecting,hit[0],self.source_port,hit[1]) if hit and self.connecting else self.pipe_path(a,b,self.source_port,hit[1] if hit else None)
        self.connection_preview = self.scene().addPath(path,QPen(QColor('#c5a7ff'),2,Qt.PenStyle.DashLine))
        self.connection_preview.setZValue(-0.5)

    def cancel_connection(self):
        if hasattr(self,'edge_autopan'):self.edge_autopan.stop()
        if hasattr(self,'junctions'):self.junctions.cancel()
        self.set_hover_connection(None)
        self.port_hold_timer.stop();self.port_hold_ring.stop();self.port_press=None
        was_rewiring=self.rewiring is not None
        self.rewiring=None;self.pipe_press=None
        if self.connection_preview:
            self.scene().removeItem(self.connection_preview)
        self.connection_preview = None
        self.connecting = None
        if was_rewiring:self.redraw_edges()

    def keyReleaseEvent(self,event):
        if event.key()==Qt.Key.Key_Control:
            self.guides=[];self.viewport().update()
            card=getattr(self,'_snap_card',None)
            if card is not None:card._snap_ctrl=False
        super().keyReleaseEvent(event)

    def keyPressEvent(self,event):
        if event.key() in (Qt.Key.Key_Delete,Qt.Key.Key_Backspace):
            from board_selection import selected,remove
            if selected(self):remove(self,selected(self));event.accept();return
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            if event.key()==Qt.Key.Key_F:self.window.find_on_board();event.accept();return
            if event.key()==Qt.Key.Key_Z:self.history.step(1 if event.modifiers()&Qt.KeyboardModifier.ShiftModifier else -1);event.accept();return
            if event.key()==Qt.Key.Key_Y:self.history.step(1);event.accept();return
        if event.key() == Qt.Key.Key_Escape:
            self.regions.cancel_drag()
            self.quick_preview.hide()
            self.cancel_connection()
            return
        super().keyPressEvent(event)

    def contextMenuEvent(self,event):
        if self.palette_at(event.pos()):
            super().contextMenuEvent(event)
            return
        from board_selection import context as selection_context
        if selection_context(self,event):return
        if self.regions.context(event):return
        endpoint=self.junctions.hit(event.pos())
        if endpoint is not None:
            from note_connect_picker import choose_connection
            choose_connection(self,endpoint);event.accept();return
        from pipe_junctions import BranchPipe
        branch=self.itemAt(event.pos());branch=getattr(branch,'owner',branch)
        if isinstance(branch,BranchPipe):self.junctions.menu(branch,event.globalPos());return
        if self.view_only:
            item=self.itemAt(event.pos())
            while item and not isinstance(item,Card):item=item.parentItem()
            menu=QMenu(self)
            if isinstance(item,Card):
                menu.addAction('Mở bảng' if item.is_board else 'Mở ghi chú',lambda:self.window.edit(item.name))
                if not item.is_board:menu.addAction('Xem nhanh',lambda:self.quick_preview.show_note(item.name))
                menu.addAction('Đổi cấp ghi chú',lambda:(self.scene().clearSelection(),item.setSelected(True),self.show_palette(item.name)))
            menu.addSeparator();menu.addAction('Tắt chế độ xem',lambda:self.window.set_board_view_only(False));menu.exec(event.globalPos());return
        item = self.itemAt(event.pos());item=getattr(item,'owner',item)
        menu = QMenu(self)
        hit=self.port_at(event.pos())
        if hit:
            board=self.window.boards.get(self.window.active_board)
            for pair in self.window.connections:
                forward=self.cards[pair[1]].x()>=self.cards[pair[0]].x()
                ports=board.get('ports',{}).get('\n'.join(pair),{})
                for endpoint,node,default in [('source',pair[0],'right' if forward else 'left'),('target',pair[1],'left' if forward else 'right')]:
                    if node==hit[0] and ports.get(endpoint,default)==hit[1]:
                        menu.addAction('Chuyển đầu ống: '+Path(pair[0]).stem+' → '+Path(pair[1]).stem,lambda checked=False,p=pair,e=endpoint:self.begin_rewire(p,e))
            if not menu.isEmpty():menu.addSeparator()
        if item in self.edges:
            pair = item.data(0)
            menu.addAction('Chuyển cổng nguồn…',lambda:self.begin_rewire(pair,'source'))
            menu.addAction('Chuyển cổng đích…',lambda:self.begin_rewire(pair,'target'))
            menu.addAction('Xóa đường nối khỏi bảng',lambda: self.window.remove_connection(pair))
        else:
            while item and not isinstance(item,Card): item=item.parentItem()
            if isinstance(item,Card) and item.is_board:
                menu.addAction('Mở bảng',lambda:self.window.edit(item.name))
                menu.addAction('Đổi cấp thẻ bảng',lambda:self.show_palette(item.name))
                menu.addAction('Bỏ thẻ bảng',lambda:self.window.remove_from_board(item.name))
            elif isinstance(item,Card):
                menu.addAction('Chọn liên kết đưa lên bảng…',lambda:self.window.import_note_relations(item.name))
                menu.addAction('Bỏ ghi chú khỏi bảng (giữ tệp)',lambda: self.window.remove_from_board(item.name))
                menu.addSeparator()
                menu.addAction('Xóa ghi chú khỏi vault…',lambda:self.window.delete_note_from_vault(item.name))
            else:
                menu.addAction('Thêm ghi chú / thư mục…',self.window.add_notes_dialog)
        menu.exec(event.globalPos())

    def selection_changed(self):
        reading=self.quick_preview.isVisible() and self.quick_preview.has_reader_focus()
        chosen=[c for c in self.scene().selectedItems() if isinstance(c,Card)]
        self.show_palette(chosen[0].name if len(chosen)==1 else None)
        if reading:self.quick_preview.body.setFocus(Qt.FocusReason.OtherFocusReason)
        else:self.quick_preview.hide()

    def paintEvent(self,event):
        if not getattr(getattr(self,'overview',None),'active',False):return super().paintEvent(event)
        # Keep indexed scene items for interaction, but avoid traversing every
        # individual item to paint a zoomed-out overview.
        painter=QPainter(self.viewport());painter.fillRect(event.rect(),self.backgroundBrush())
        painter.setWorldTransform(self.viewportTransform());rect=self.mapToScene(event.rect()).boundingRect()
        self.drawBackground(painter,rect)
        from PyQt6 import sip
        if self.drop_preview is not None and not sip.isdeleted(self.drop_preview):
            item=self.drop_preview;painter.save();painter.translate(item.pos());painter.setPen(item.pen());painter.setBrush(item.brush());painter.drawRect(item.rect());painter.restore()
        if self.palette is not None and not sip.isdeleted(self.palette) and self.palette.isVisible():
            painter.save();painter.translate(self.palette.pos());self.palette.widget().render(painter);painter.restore()
        self.drawForeground(painter,rect);painter.end()

    def drawBackground(self, painter, rect):
        super().drawBackground(painter, rect)
        if hasattr(self,"regions"):self.regions.paint(painter)
        if hasattr(self,"overview"):self.overview.paint(painter, rect)
        painter.setPen(QPen(QColor('#343136'), 1))
        if not self.window.prefs.get("grid", True):
            return
        step = 32
        while step*self.transform().m11()<16:step*=2
        from PyQt6.QtGui import QPolygonF
        key=(step,int(rect.left())//step,int(rect.top())//step,int(rect.right())//step,int(rect.bottom())//step)
        cached=getattr(self,'_grid_points',None)
        if cached is None or cached[0]!=key:
            points=QPolygonF([QPointF(x,y) for x in range(key[1]*step,(key[3]+1)*step,step) for y in range(key[2]*step,(key[4]+1)*step,step)])
            self._grid_points=(key,points)
        else:points=cached[1]
        if points:painter.drawPoints(points)

    def scrollContentsBy(self,dx,dy):
        timer=getattr(self,'_pan_restore_timer',None)
        # Qt can scroll existing pixels and paint only newly exposed strips.
        # FullViewportUpdate disables that fast path. Keep full redraws for
        # moving/rerouting scene objects, and restore after camera motion ends.
        if timer is not None:
            can_scroll_pixels = (
                not self.history.dragging()
                and not getattr(self, '_zooming', False)
                and not self.pipe_preview_panel.isVisible()
            )
            if can_scroll_pixels:
                self.setViewportUpdateMode(self.ViewportUpdateMode.MinimalViewportUpdate);timer.start()
            else:self.setViewportUpdateMode(self.ViewportUpdateMode.FullViewportUpdate)
        super().scrollContentsBy(dx,dy)
        # The pixel-scroll path also moves viewport child widgets.
        # Restore the screen-space anchor after Qt has finished scrolling.
        button=getattr(self,'open_notes_button',None)
        if button is not None:button.place()

    def finish_camera_pan(self):
        self.setViewportUpdateMode(self.ViewportUpdateMode.FullViewportUpdate)
        self.viewport().update()

    def camera_changed(self,*_):
        if getattr(self, '_zooming', False):
            return
        self._camera_busy_until=__import__('time').monotonic()+.14
        if getattr(self,'hovered_connection',None) or getattr(self,'_branch_hover',False):self.set_hover_connection(None)
        if hasattr(self,"regions"):
            self.regions.position_bar();self.regions.update_flags()
        if self.quick_preview.isVisible():self.quick_preview.reposition()
        self.history.changed()
        if self.window.boards and not self.history.restoring:self.window.layout_timer.start()

    def queue_zoom(self, factor, anchor):
        scale = self._pending_zoom[0] if self._pending_zoom else self.transform().m11()
        self._pending_zoom = (max(.01, min(3.0, scale * factor)), anchor)
        if not self._zoom_input_timer.isActive():
            self._zoom_input_timer.start()

    def apply_pending_zoom(self):
        if self._pending_zoom is not None:
            self.set_zoom(*self._pending_zoom)

    def set_zoom(self,scale,anchor=None):
        self._zoom_input_timer.stop()
        self._pending_zoom = None
        scale=max(0.01,min(3.0,scale))
        if anchor is None:anchor=self.viewport().rect().center()
        before=self.mapToScene(anchor)
        self.setTransformationAnchor(self.ViewportAnchor.NoAnchor)
        self._zooming = True
        self._pan_restore_timer.stop()
        self.setViewportUpdateMode(self.ViewportUpdateMode.FullViewportUpdate)
        try:
            factor = scale / self.transform().m11()
            self.scale(factor, factor)
            after = self.mapToScene(anchor)
            self.translate(after.x() - before.x(), after.y() - before.y())
        finally:
            self._zooming = False
        if not self.connections_enabled() and (
            self.connecting or self.rewiring or self.port_press or self.pipe_press
            or self.junctions.pending or self.connection_preview is not None
        ):
            self.cancel_connection()
        self.camera_changed()
        self.window.update_zoom_display()
        self.power_flow.sync()

    def wheelEvent(self,event):
        if self.pipe_preview_panel.contains_pointer(event.globalPosition().toPoint()):
            event.accept()
            return
        self.pipe_preview_panel.hide()
        pixel=event.pixelDelta();angle=event.angleDelta()
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            delta=pixel.y() if not pixel.isNull() else angle.y()
            self.queue_zoom(pow(1.0012,delta*0.45),event.position().toPoint())
        else:
            dx=pixel.x() if not pixel.isNull() else angle.x()/2
            dy=pixel.y() if not pixel.isNull() else angle.y()/2
            # Keep subpixel movement from high resolution touchpads.
            if not hasattr(self,'pan_residual'):self.pan_residual=[0.0,0.0]
            for index,(bar,delta) in enumerate([(self.horizontalScrollBar(),dx),(self.verticalScrollBar(),dy)]):
                value=self.pan_residual[index]+delta*0.60;whole=int(value)
                self.pan_residual[index]=value-whole;bar.setValue(bar.value()-whole)
            self.history.changed()
        event.accept()

    def viewportEvent(self,event):
        from PyQt6.QtCore import QEvent
        if event.type()==QEvent.Type.ToolTip and hasattr(self,'pipe_preview_panel'):
            if self.pipe_preview_panel.contains_pointer(event.globalPos()):
                return True
            from PyQt6.QtWidgets import QToolTip
            item=self.itemAt(event.pos());item=getattr(item,'owner',item)
            if isinstance(item,Pipe):
                if self.quick_preview.isVisible():return True
                from html import escape
                if not (item.note and item.note_rect().contains(self.mapToScene(event.pos()))):
                    QToolTip.hideText()
                    self.pipe_preview_panel.show_pipe(item, event.pos())
                    return True
                self.pipe_preview_panel.hide()
                text=('<qt>'+escape(item.note).replace('\n','<br>')+'</qt>')
                QToolTip.showText(event.globalPos(),text,self.viewport());return True
        if event.type()==QEvent.Type.Leave and hasattr(self,'pipe_preview_panel'):
            self.pipe_preview_panel.leave_later()
            self.set_hover_connection(None);self._branch_hover=False
        from PyQt6.QtCore import QEvent
        if event.type()==QEvent.Type.NativeGesture:
            if event.gestureType()==Qt.NativeGestureType.ZoomNativeGesture:
                self.set_zoom(self.transform().m11()*pow(2.718281828,event.value()*0.45),event.position().toPoint())
                event.accept();return True
        return super().viewportEvent(event)

    def event(self,event):
        from PyQt6.QtCore import QEvent
        if event.type()==QEvent.Type.Gesture:
            gesture=event.gesture(Qt.GestureType.PinchGesture)
            if gesture:
                if gesture.changeFlags() & gesture.ChangeFlag.ScaleFactorChanged:
                    factor=gesture.scaleFactor()/max(gesture.lastScaleFactor(),0.001)
                    self.queue_zoom(pow(factor,0.45),self.viewport().rect().center())
                event.accept();return True
        return super().event(event)

    def redraw_edges(self,geometry_only=False):
        self._flow_revision=getattr(self,'_flow_revision',0)+1
        if geometry_only and not self._dirty_cards:return
        topology=tuple(self.window.connections);dirty=self._dirty_cards;self._dirty_cards=set()
        partial=bool(geometry_only and dirty and self._edge_topology==topology and len(self._edge_map)==len(self.edges))
        pairs=(set(self._loop_pairs)|set().union(*(self._adjacency.get(name,set()) for name in dirty))) if partial else topology
        previous={pair:self._edge_map[pair] for pair in pairs if pair in self._edge_map} if partial else {tuple(edge.data(0)):edge for edge in self.edges}
        label_slots={}
        data=self.window.boards.get(self.window.active_board) if self.window.active_board else {}
        ensure_categories(data) if data else None
        category_names={c['id']:c['name'] for c in data.get('relation_categories',[])}
        if not partial:self.tiers.apply_cards();self.edges=[];self._loop_pairs=set();self._adjacency={};self._route_index=None
        for source, target in pairs:
            if not partial:
                self._adjacency.setdefault(source,set()).add((source,target));self._adjacency.setdefault(target,set()).add((source,target))
            if source not in self.cards or target not in self.cards:
                continue
            left, right = self.cards[source], self.cards[target]
            forward = right.x() >= left.x()
            edge_key=source+'\n'+target
            ports=self.window.boards.get(self.window.active_board).get('ports',{}).get(edge_key,{})
            a = left.mapToScene(left.PORTS[ports.get('source','right' if forward else 'left')])
            b = right.mapToScene(right.PORTS[ports.get('target','left' if forward else 'right')])
            source_side=ports.get('source','right' if forward else 'left')
            target_side=ports.get('target','left' if forward else 'right')
            if source_side==target_side:self._loop_pairs.add((source,target))
            edge_style=self.window.boards.get(self.window.active_board).get('edge_styles',{}).get(edge_key,{})
            from branch_routing import note_path
            path=note_path(self,a,b,source,target,source_side,target_side,edge_style.get('route_gap',64))
            # Prefer the other L orientation if the first would enter a card body.
            from PyQt6.QtGui import QPainterPathStroker
            stroker=QPainterPathStroker();stroker.setWidth(1)
            bodies=QPainterPath()
            bodies.addRect(left.mapRectToScene(left.rect().adjusted(2,2,-2,-2)))
            bodies.addRect(right.mapRectToScene(right.rect().adjusted(2,2,-2,-2)))
            if stroker.createStroke(path).intersects(bodies):
                alternative=orthogonal_path(a,b,'right' if source_side in ('top','bottom') else 'bottom')
                if not stroker.createStroke(alternative).intersects(bodies):path=alternative
            edge_style=self.window.boards.get(self.window.active_board).get('edge_styles',{}).get(edge_key,{})
            color=style_for(self.window,target)['color']
            label=' · '.join(category_names[c] for c in data.get('edge_categories',{}).get(edge_key,[]) if c in category_names) or 'Chưa phân loại'
            note=edge_style.get('label','') if edge_style.get('show_note',bool(edge_style.get('label'))) else ''
            item=previous.pop((source,target),None)
            if item is None:
                item=Pipe(path,color,self,label,note,target_side)
                self.scene().addItem(item)
            else:
                item.prepareGeometryChange()
                item.color=QColor(color);item.target_side=target_side
                item.label,item.note=label,note
                item.setPath(path)
                item.update()
            slot_key=(target,target_side)
            item.prepareGeometryChange();item.label_slot=item.label_slot if partial else label_slots.get(slot_key,0);label_slots[slot_key]=item.label_slot+1
            item.setVisible(left.isVisible() and right.isVisible() and not (self.rewiring and self.rewiring[0]==(source,target)))
            item.setZValue(-1)
            item.setToolTip(item.label)
            item.prepareGeometryChange();item.setData(0,(source,target))
            if self.rewiring and self.rewiring[0]==(source,target):item.setVisible(False)
            self._edge_map[(source,target)]=item
            if not partial:self.edges.append(item)
        if not partial:self.set_hover_connection(self.hovered_connection,force=True)
        for item in previous.values():
            self.scene().removeItem(item)
        if not partial:
            self._edge_map={tuple(edge.data(0)):edge for edge in self.edges};self._edge_topology=topology
        self.junctions.refresh(set(pairs) if partial else None,dirty if partial else None)
        extent=self.sceneRect()
        if not partial:extent=extent.united(self.scene().itemsBoundingRect().adjusted(-2000,-2000,2000,2000))
        else:
            for name in dirty:
                if name in self.cards:extent=extent.united(self.cards[name].sceneBoundingRect().adjusted(-1000,-1000,1000,1000))
        if extent!=self.sceneRect():
            center=self.mapToScene(self.viewport().rect().center());self.setSceneRect(extent);self.centerOn(center)
        self.overview.invalidate()
        if not partial:self.overview.sync()
        self.power_flow.sync()

class Editor(QDialog):
    def __init__(self, window, name):
        super().__init__(window)
        self.window, self.name = window, name
        text, self.revision = window.vault.read(name)
        self.original_core=strip_references(text)
        self.saved_source=META.sub('',self.original_core)
        self.metadata=''.join(m[0] for m in META.finditer(self.original_core))
        self.setWindowTitle(name + ' — Vision law')
        self.resize(920, 640)
        layout = QVBoxLayout(self)
        heading = QLabel(Path(name).stem)
        self.heading_label=heading
        heading.setObjectName('heading')
        layout.addWidget(heading)
        self.card_title,self.card_summary=details(text,name)
        self.title_field=__import__('title_edit').TitleEdit(self.card_title)
        self.title_field.setPlaceholderText('Tiêu đề thẻ')
        self.summary_field=__import__('summary_edit').SummaryEdit(self.card_summary)
        self.summary_field.setPlaceholderText('Viết một câu mô tả ngắn cho thẻ…')
        layout.addWidget(self.title_field)
        layout.addWidget(self.summary_field)
        crumb = QLabel('GHI CHÚ  /  ' + name)
        self.path_label=crumb
        crumb.setObjectName('muted')
        layout.addWidget(crumb)
        panes = QSplitter()
        self.panes=panes
        self.input = LiveEditor(self.saved_source,vault_root=window.vault.root,note_path=name)
        self.input.linkActivated.connect(lambda url:self.follow(url,self.input))
        self.preview = QTextBrowser()
        from note_images import set_context
        set_context(self.preview,window.vault.root,name)
        self.preview.setOpenLinks(False)
        self.preview.anchorClicked.connect(lambda url:self.follow(url,self.preview))
        self.preview.setVisible(False)
        panes.addWidget(self.input)
        panes.addWidget(self.preview)
        editing_tools=QHBoxLayout()
        for title,callback in [('Đậm',lambda:self.input.wrap('**')),('Nghiêng',lambda:self.input.wrap('*'))]:
            button=QPushButton(title);button.clicked.connect(callback);editing_tools.addWidget(button)
        extra_format=QComboBox();extra_format.addItems(['Định dạng…','Gạch chân','Gạch bỏ','Tô sáng','Mã'])
        extra_format.activated.connect(lambda index:self.input.wrap(['','<u>','~~','==','`'][index]) if index else None)
        editing_tools.addWidget(extra_format)
        heading_choice=QComboBox();heading_choice.addItems(['Tiêu đề…','H1','H2','H3','H4','H5','H6'])
        heading_choice.activated.connect(lambda index:self.input.heading(index) if index else None)
        editing_tools.addWidget(heading_choice);editing_tools.addStretch()
        layout.addLayout(editing_tools)
        layout.addWidget(panes, 1)
        self.source_toggle = QCheckBox('Chế độ đọc')
        self.source_toggle.toggled.connect(lambda reading: (self.input.setVisible(not reading),self.preview.setVisible(reading)))
        self.read_shortcut=QShortcut(QKeySequence('Ctrl+E'),self)
        self.read_shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self.read_shortcut.activated.connect(lambda:self.source_toggle.setChecked(not self.source_toggle.isChecked()))
        self.input.installEventFilter(self);self.preview.installEventFilter(self)
        layout.addWidget(self.source_toggle)
        self.message = QLabel('Ctrl+B đậm · Ctrl+I nghiêng · Ctrl+1–6 tiêu đề · Ctrl+S lưu')
        layout.addWidget(self.message)
        save = QPushButton('Lưu ghi chú (Ctrl+S)')
        save.setObjectName('primary')
        save.setShortcut('Ctrl+S')
        save.clicked.connect(self.save)
        layout.addWidget(save)
        size = window.prefs.get('editor_size', 15)
        for pane in (self.input, self.preview):
            pane.setStyleSheet(f'font-size: {size}px;')
        self.autosave_timer = QTimer(self)
        self.autosave_timer.setSingleShot(True)
        self.autosave_timer.setInterval(2000)
        self.autosave_timer.timeout.connect(lambda:self.save(automatic=True))
        self.title_field.textChanged.connect(self.changed)
        self.title_field.editingFinished.connect(self.finish_title)
        self.summary_field.textChanged.connect(self.changed)
        self.input.textChanged.connect(self.changed)
        self.preview_dirty=True
        self.input.textChanged.connect(self.queue_render)
        self.source_toggle.toggled.connect(lambda reading:self.render() if reading else None)
        self.render()
        self.input.document().setModified(False)
        if self.input.toPlainText()!=self.saved_source:QTimer.singleShot(0,self.changed)

    def eventFilter(self,obj,event):
        from PyQt6.QtCore import QEvent
        if obj in (getattr(self,'input',None),getattr(self,'preview',None)) and event.type() in (QEvent.Type.ShortcutOverride,QEvent.Type.KeyPress):
            if event.modifiers() & Qt.KeyboardModifier.ControlModifier and event.key() in (Qt.Key.Key_Plus,Qt.Key.Key_Equal,Qt.Key.Key_Minus):
                if event.type()==QEvent.Type.KeyPress:self.zoom_content(-1 if event.key()==Qt.Key.Key_Minus else 1)
                event.accept();return True
            if event.key()==Qt.Key.Key_E and event.modifiers() & Qt.KeyboardModifier.ControlModifier:
                if event.type()==QEvent.Type.KeyPress:
                    reading=not self.source_toggle.isChecked();self.source_toggle.setChecked(reading)
                    (self.preview if reading else self.input).setFocus()
                event.accept();return True
        return super().eventFilter(obj,event)

    def changed(self):
        dirty=self.input.toPlainText()!=self.saved_source or self.title_field.text()!=self.card_title or self.summary_field.text()!=self.card_summary
        if dirty and self.window.prefs.get('autosave', True):
            self.autosave_timer.start()

    def zoom_content(self,step):
        zoom=max(-5,min(15,getattr(self,'content_zoom',0)+step));delta=zoom-getattr(self,'content_zoom',0)
        self.content_zoom=zoom
        for pane in (self.input,self.preview):
            modified=pane.document().isModified();blocked=pane.blockSignals(True)
            import re
            size=max(10,self.window.prefs.get('editor_size',15)+zoom*2)
            pane.setStyleSheet(re.sub(r'font-size:\s*[\d.]+px',f'font-size: {size}px',pane.styleSheet()))
            from heading_folding import style_headings
            style_headings(pane)
            pane.document().setModified(modified);pane.blockSignals(blocked)

    def queue_render(self):
        self.preview_dirty=True
        # The reading pane is hidden while typing. Render only when requested.
        if self.source_toggle.isChecked():self.render()

    def render(self):
        self.preview_dirty=False
        import re
        # Hide legacy wikilinks in reading view; keep the original source intact.
        from live_editor import hide_wikilinks
        text = hide_wikilinks(META.sub('',strip_references(self.input.toPlainText())))[0]
        if getattr(self,'_rendered_preview_source',None)==text:return
        self._rendered_preview_source=text
        from reading_view import render_markdown
        render_markdown(self.preview,text)

    def follow(self, url, view=None):
        if url.scheme().startswith('vl-footnote'):
            from footnotes import navigate
            pane=view or (self.preview if self.source_toggle.isChecked() else self.input)
            if not navigate(pane,url):self.message.setText('Chưa có nội dung cho chú thích này')
            return
        from markdown_links import follow_link
        if not follow_link(self.window,self.name,url):
            QMessageBox.information(self,'Liên kết','Không mở được liên kết. Hãy kiểm tra địa chỉ và trình duyệt mặc định của máy.')

    def finish_title(self):
        if getattr(self.window,'_relocating',False):return
        if self.title_field.text().strip()==self.card_title==Path(self.name).stem:return
        self._finishing_title=True
        try:self.save(automatic=True)
        finally:self._finishing_title=False

    def save(self,automatic=False):
        if getattr(self,'_save_in_progress',False) or getattr(self.window,'_relocating',False):return False
        self._save_in_progress=True;self.autosave_timer.stop()
        try:
            if not automatic:self.input.inline_comments.commit_draft()
            title=self.title_field.text().strip()
            if title!=Path(self.name).stem:
                if automatic and self.title_field.hasFocus() and not getattr(self,'_finishing_title',False):
                    saved=self._save_body_with_current_name()
                    self.message.setText('Đã lưu nội dung · tên sẽ cập nhật khi bạn kết thúc nhập' if saved else 'Chưa lưu được nội dung · bản nháp vẫn được giữ trong cửa sổ')
                    return False
                self.window.vault.validate_name(title, allow_final_dot=True)
                if len((title+'.md').encode('utf-8'))>255:raise ValueError('Tên ghi chú quá dài')
                from note_rename import relocate
                return relocate(self.window,self.name,str(Path(self.name).with_name(title+'.md')),self)
            return self._save_content(title_override=Path(self.name).stem)
        except Exception as error:
            self.message.setText('Đổi tên chưa hoàn tất — nội dung đang soạn được giữ lại')
            if automatic:
                saved=self._save_body_with_current_name()
                self.message.setText('Chưa đổi tên: '+str(error)+(' Nội dung vẫn được lưu với tên cũ.' if saved else ' Bản nháp vẫn được giữ trong cửa sổ.'))
                self.title_field.setToolTip(str(error))
            else:QMessageBox.warning(self,'Chưa đổi tên được',str(error))
            return False
        finally:self._save_in_progress=False

    def _save_body_with_current_name(self):
        # A draft filename must never prevent saving the body or leak into metadata.
        return self._save_content(show_errors=False)

    def _save_content(self,show_errors=True,title_override=None):
        self.autosave_timer.stop()
        if self.window.vault.is_locked(self.name):
            return self.input.toPlainText() == self.saved_source and self.title_field.text() == self.card_title and self.summary_field.text() == self.card_summary
        try:
            current,current_revision=self.window.vault.read(self.name)
            current_core,current_references=split_references(current)
            if current_revision!=self.revision and current_core==self.original_core:self.revision=current_revision
            title=self.card_title if title_override is None else title_override
            prefix=getattr(self,'body_heading_prefix','')
            if prefix and title!=self.card_title:
                prefix='# '+title+'\n\n'
                self.body_heading_prefix=prefix
            text=self.metadata+prefix+self.input.toPlainText()
            if title!=self.card_title or self.summary_field.text()!=self.card_summary:
                text=with_details(text,title,self.summary_field.text())
            text+=current_references
            self.revision = self.window.vault.save(self.name, text, self.revision)
            self.original_core=strip_references(text)
            self.saved_source=META.sub('',self.original_core)
            if prefix and self.saved_source.startswith(prefix):self.saved_source=self.saved_source[len(prefix):]
            self.metadata=''.join(m[0] for m in META.finditer(text))
            previous_details=(self.card_title,self.card_summary)
            self.card_title,self.card_summary=details(text,self.name)
            self.queue_render()
            if previous_details!=(self.card_title,self.card_summary) and self.name in self.window.board.cards:self.window.board.cards[self.name].reload_text()
            self.input.document().setModified(False)
            self.message.setText('Đã lưu vào tệp Markdown. Bản trước nằm trong .vision-law/backups.')
            if self.window.vault_pref('sort','name-asc').startswith('modified'):self.window.list.sortItems(0,Qt.SortOrder.AscendingOrder)
            if self.window.board.quick_preview.isVisible() and not self.window.desk.area.isVisible():self.window.board.quick_preview.show_note(self.window.board.quick_preview.name)
            return True
        except Exception as error:
            self.message.setText('Lưu / đổi tên chưa hoàn tất — nội dung đang soạn được giữ lại')
            if show_errors:QMessageBox.warning(self, 'Chưa lưu được', str(error))
            return False

    def closeEvent(self, event):
        self.input.inline_comments.commit_draft()
        self.autosave_timer.stop()
        dirty=self.input.toPlainText()!=self.saved_source or self.title_field.text()!=self.card_title or self.summary_field.text()!=self.card_summary
        if dirty and self.window.prefs.get('autosave',True):
            if not self.save():
                self.close_with_recovery(event)
                return
        if self.input.toPlainText()!=self.saved_source or self.title_field.text()!=self.card_title or self.summary_field.text()!=self.card_summary:
            choice = QMessageBox.question(self, 'Nội dung chưa lưu', 'Lưu thay đổi trước khi đóng?', QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel)
            if choice == QMessageBox.StandardButton.Save and not self.save():
                self.close_with_recovery(event)
                return
            if choice == QMessageBox.StandardButton.Cancel:
                event.ignore()
                return
        event.accept()

    def close_with_recovery(self, event):
        from runtime import retain_closed_draft

        event.ignore()
        dialog = QMessageBox(QMessageBox.Icon.Warning, 'Chưa lưu được ghi chú',
            'Bạn có thể thử lưu lại hoặc đóng và giữ bản nháp để khôi phục khi mở lại Vision Law.',
            parent=self)
        retry = dialog.addButton('Thử lưu lại', QMessageBox.ButtonRole.ActionRole)
        keep = dialog.addButton('Giữ bản nháp và đóng', QMessageBox.ButtonRole.AcceptRole)
        back = dialog.addButton('Quay lại chỉnh sửa', QMessageBox.ButtonRole.RejectRole)
        dialog.setDefaultButton(back)
        while True:
            dialog.exec()
            choice = dialog.clickedButton()
            if choice is retry:
                if not self.save():
                    continue
            elif choice is keep:
                try:
                    retain_closed_draft(self.window, self)
                except (OSError, ValueError, KeyError) as error:
                    QMessageBox.warning(self, 'Chưa lưu được bản nháp',
                        f'Cửa sổ vẫn mở. Hãy sao chép nội dung trước khi đóng.\n{error}')
                    return
            else:
                return
            event.accept()
            return

class Window(QMainWindow):
    def __init__(self, root=None):
        super().__init__()
        self.documents = {}
        self.document_order = []
        self.current_document = None
        self.prefs = Preferences()
        self.shortcuts = []
        self._vault_lease=None
        self.vault = None
        self.boards = None
        self.active_board = None
        self.changing_tabs = False
        self.names, self.connections = [], []
        self.setWindowTitle('Vision law — Không gian kiến thức')
        self.resize(1380, 850)
        self.layout_timer = QTimer(self)
        self.layout_timer.setSingleShot(True)
        self.layout_timer.setInterval(1000)
        self.layout_timer.timeout.connect(self.save_layout)
        central = QWidget()
        self.setCentralWidget(central)
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        ribbon = QWidget()
        ribbon.setObjectName('ribbon')
        ribbon.setFixedWidth(46)
        rail = QVBoxLayout(ribbon)
        rail.setContentsMargins(4, 10, 4, 8)
        logo=QPushButton();logo.setIcon(QIcon(str(Path(__file__).parent/'assets/vision-law.svg')))
        logo.setIconSize(QSize(28,28));logo.setFixedSize(36,36);logo.setToolTip('Vision law · Đổi vault')
        logo.clicked.connect(self.vault_menu);rail.addWidget(logo)
        for symbol, tip, action in [('folder', 'Đổi vault', self.vault_menu), ('search', 'Tìm ghi chú', self.focus_note_search), ('note', 'Tạo ghi chú', self.create), ('board', 'Xem toàn cảnh', self.fit)]:
            rail.addWidget(self.icon_button(symbol, tip, action))
        rail.addStretch()
        self.sidebar_rail_toggle=self.icon_button('sidebar','Ẩn/hiện cột thư mục',self.toggle_sidebar)
        rail.addWidget(self.sidebar_rail_toggle)
        rail.addWidget(self.icon_button('settings', 'Cài đặt', self.settings))
        layout.addWidget(ribbon)
        split = QSplitter()
        sidebar = QWidget()
        self.note_sidebar=sidebar
        self.sidebar_split=split
        self.sidebar_width=260
        sidebar.setObjectName('sidebar')
        sidebar.setMinimumWidth(210)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(10, 10, 10, 10)
        tools = QHBoxLayout()
        tools.setSpacing(3)
        for symbol, tip, action in [('note', 'Tạo ghi chú', self.create), ('folder-plus', 'Tạo thư mục', self.create_folder), ('refresh', 'Tải lại từ đĩa', self.reload), ('collapse', 'Thu gọn hoặc mở lại thư mục theo cấp', lambda: self.list.collapse_folder_level()), ('lock', 'Khóa hoặc mở khóa thư mục đang chọn', lambda: self.list.toggle_selected_folder_lock())]:
            tools.addWidget(self.icon_button(symbol, tip, action))
        sort=QPushButton('↕');sort.setToolTip('Sắp xếp theo tên / chỉnh sửa / ngày tạo');sort.clicked.connect(lambda:self.list.sort_menu());tools.addWidget(sort)
        self.search_toggle = self.icon_button('search', 'Thu gọn hoặc hiện mục tìm ghi chú', self.toggle_note_search)
        self.search_toggle.setCheckable(True)
        self.search_toggle.setChecked(self.prefs.get('sidebar_search_visible', True))
        tools.addWidget(self.search_toggle)
        tools.addStretch()
        side.addLayout(tools)
        self.search_controls = QWidget()
        search_layout = QVBoxLayout(self.search_controls)
        search_layout.setContentsMargins(0, 0, 0, 0)
        search_layout.setSpacing(4)
        self.search = QLineEdit()
        self.search.setPlaceholderText('Tìm ghi chú…')
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.filter)
        search_layout.addWidget(self.search)
        self.type_filter=QComboBox();self.type_filter.addItems(['Tất cả tệp','Chỉ ghi chú','Chỉ bảng'])
        self.type_filter.currentIndexChanged.connect(self.change_type_filter)
        search_layout.addWidget(self.type_filter)
        from folder_scope import FolderScope
        self.folder_filter = FolderScope()
        self.folder_filter.scopeChanged.connect(self.change_folder_filter)
        search_layout.addWidget(self.folder_filter)
        side.addWidget(self.search_controls)
        self.search_controls.setVisible(self.search_toggle.isChecked())
        self.list = Explorer(self)
        side.addWidget(self.list)
        footer = QHBoxLayout()
        self.vault_label = QPushButton('Chưa mở vault')
        self.vault_label.setIcon(icon('chevrons'))
        self.vault_label.setStyleSheet('text-align: left; padding-left: 0;')
        self.vault_label.clicked.connect(self.vault_menu)
        footer.addWidget(self.vault_label, 1)
        footer.addWidget(self.icon_button('sidebar', 'Ẩn cột thư mục', self.toggle_sidebar))
        side.addLayout(footer)
        split.addWidget(sidebar)
        workspace = QWidget()
        work = QVBoxLayout(workspace)
        work.setContentsMargins(0, 0, 0, 0)
        work.setSpacing(0)
        tabbar = QWidget()
        tabbar.setObjectName('tabbar')
        tabs = QHBoxLayout(tabbar)
        tabs.setContentsMargins(0, 0, 8, 0)
        self.tabs = QTabBar()
        self.tabs.setMinimumHeight(44)
        self.tabs.setMovable(True)
        self.tabs.setTabsClosable(True)
        self.tabs.setExpanding(False)
        self.tabs.currentChanged.connect(self.switch_tab)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tabs.tabBarDoubleClicked.connect(self.rename_board)
        self.tabs.tabMoved.connect(self.tabs_reordered)
        tabs.addWidget(self.tabs,1)
        new_tab = QPushButton('＋')
        new_tab.setToolTip('Tạo bảng trắng mới')
        new_tab.setStyleSheet('padding:0;');new_tab.setText('');new_tab.setIcon(icon('board-plus'));new_tab.setFixedSize(32,30);new_tab.setAccessibleName('Tạo bảng trắng mới')
        new_tab.clicked.connect(self.new_board)
        tabs.addWidget(new_tab)
        open_tab = QPushButton('Mở bảng')
        open_tab.setStyleSheet('padding:0;');open_tab.setText('');open_tab.setIcon(icon('folder'));open_tab.setFixedSize(32,30);open_tab.setToolTip('Mở bảng đã lưu');open_tab.setAccessibleName('Mở bảng đã lưu')
        open_tab.clicked.connect(self.open_board)
        tabs.addWidget(open_tab)
        work.addWidget(tabbar)
        from board_toolbar import create_toolbar
        board_tools=create_toolbar(self)
        work.addLayout(board_tools)
        self.board = Board(self)
        from empty_board import EmptyBoardPage
        self.empty_board_page=EmptyBoardPage(self.board)
        work.addWidget(self.board)
        split.addWidget(workspace)
        split.setSizes([260, 1074])
        layout.addWidget(split)
        self.statusBar().showMessage('Mở vault để bắt đầu • Nhấp đúp nút để sửa • Kéo nền để di chuyển • Cuộn để zoom')
        self.apply_shortcuts()
        from note_windows import DocumentDesk
        self.desk=DocumentDesk(self)
        from page_switcher import PageSwitcher
        self.page_switcher=PageSwitcher(self)
        from board_shortcuts import BoardShortcuts
        self.board_shortcuts=BoardShortcuts(self)
        if root:
            self.load(root)

    def toggle_sidebar(self):
        if self.note_sidebar.isHidden():
            self.note_sidebar.show()
            total=sum(self.sidebar_split.sizes())
            self.sidebar_split.setSizes([self.sidebar_width,max(1,total-self.sidebar_width)])
            self.sidebar_rail_toggle.setToolTip('Ẩn cột thư mục')
        else:
            self.sidebar_width=max(210,self.note_sidebar.width())
            self.note_sidebar.hide()
            self.sidebar_rail_toggle.setToolTip('Hiện cột thư mục')

    def icon_button(self, name, tip, action):
        button = QPushButton()
        button.setIcon(icon(name))
        button.setToolTip(tip)
        button.setAccessibleName(tip)
        button.setFixedSize(32, 32)
        button.clicked.connect(action)
        return button

    def apply_shortcuts(self):
        for shortcut in self.shortcuts:
            shortcut.setEnabled(False)
            shortcut.deleteLater()
        self.shortcuts = []
        for key, callback in [('new', self.create), ('folder', self.create_folder), ('search', self.focus_note_search), ('vault', self.vault_menu), ('settings', self.settings)]:
            shortcut = QShortcut(QKeySequence(self.prefs.get('key_'+key, DEFAULT_KEYS[key])), self)
            shortcut.activated.connect(callback)
            self.shortcuts.append(shortcut)

    def vault_pref_key(self, key, root=None):
        import hashlib
        root = root if root is not None else self.vault.root if self.vault else None
        identity = hashlib.sha256(str(root).encode()).hexdigest() if root is not None else 'none'
        return 'vaults/' + identity + '/' + key

    def vault_pref(self, key, default):
        return self.prefs.get(self.vault_pref_key(key), default)

    def set_vault_pref(self, key, value):
        self.prefs.set(self.vault_pref_key(key), value)

    def board_file_locked(self):
        return bool(self.vault and self.boards and self.active_board and
                    self.vault.is_locked(self.boards.relative_path(self.active_board)))

    def refresh_folder_filter(self):
        paths = {path: self.vault.is_locked(path) for path in self.folder_items}
        for path, item in self.folder_items.items():
            item.setIcon(0, icon('lock' if paths[path] else 'folder'))
        blocked = self.folder_filter.blockSignals(True)
        try:
            self.folder_filter.set_folders(paths, self.vault_pref('search_folders', []),
                                           self.vault_pref('search_folder_mode', 'all'))
        finally:
            self.folder_filter.blockSignals(blocked)

    def toggle_note_search(self):
        visible = self.search_toggle.isChecked()
        self.search_controls.setVisible(visible)
        self.prefs.set('sidebar_search_visible', visible)
        if visible:
            self.search.setFocus()
        else:
            self.list.setFocus()

    def focus_note_search(self):
        if self.note_sidebar.isHidden():
            self.toggle_sidebar()
        self.search_toggle.setChecked(True)
        self.toggle_note_search()

    def toggle_folder_lock(self, folder):
        vault = self.vault
        if not vault or not folder:
            self.statusBar().showMessage('Chọn một thư mục để khóa hoặc mở khóa', 4000)
            return
        if folder in vault.locked_folders:
            vault.locked_folders.remove(folder)
            vault._portable_contributions = None
        elif vault.is_locked(folder):
            self.statusBar().showMessage('Hãy mở khóa thư mục cha trước', 4000)
            return
        else:
            for document in list(self.documents.values()):
                if document.name.startswith(folder + '/') and (
                    document.input.toPlainText() != document.saved_source or
                    document.title_field.text() != document.card_title or
                    document.summary_field.text() != document.card_summary
                ):
                    if not document.save():
                        return
            if not self.save_layout():
                return
            vault.locked_folders.add(folder)
        self.set_vault_pref('locked_folders', sorted(vault.locked_folders))
        self.board.cancel_connection()
        self.board.placement.cancel()
        self.board.show_palette(None)
        for key in list(self.board.history.entries):
            if key[0] == str(vault.root):
                self.board.history.entries.pop(key)
        self.board.history.activate()
        self.sync_board_view_mode()
        self.board.junctions.sync_visibility()
        for document in self.documents.values():
            document.apply_folder_lock()
        self.refresh_folder_filter()
        self.filter(self.search.text())

    def settings(self):
        SettingsDialog(self).exec()

    def selected_folder(self):
        item = self.list.currentItem()
        if item is None:
            return ''
        note = item.data(0, Qt.ItemDataRole.UserRole)
        if item.data(0,BOARD):note=self.boards.relative_path(item.data(0,BOARD))
        if note:
            parent = str(Path(note).parent)
            return '' if parent == '.' else parent
        return item.data(0, Qt.ItemDataRole.UserRole + 1) or ''

    def create_folder(self):
        if not self.vault:
            self.open_vault()
        if not self.vault:
            return
        parent = self.selected_folder()
        name, ok = QInputDialog.getText(self, 'Tạo thư mục', 'Tên thư mục trong ' + (parent or 'gốc vault') + ':')
        if ok:
            try:
                self.vault.create_folder(name, parent)
                self.reload()
            except Exception as error:
                QMessageBox.warning(self, 'Không tạo được thư mục', str(error))

    def vault_menu(self):
        menu = QMenu(self)
        menu.addAction(icon('folder'), 'Mở vault khác…', self.open_vault)
        menu.addAction(icon('folder-plus'), 'Tạo vault mới…', self.new_vault)
        if self.vault:
            menu.addAction(icon('folder-plus'), 'Nhập dự án từ ZIP…', self.import_github_project)
            menu.addAction('Thùng rác của vault…',self.open_vault_trash)
        recent = self.prefs.get('recent_vaults', [])
        if recent:
            menu.addSeparator()
        for root in recent:
            action = menu.addAction(Path(root).name + ' — ' + root)
            action.triggered.connect(lambda checked=False, path=root: self.load(path))
        menu.exec(self.vault_label.mapToGlobal(self.vault_label.rect().topLeft()))

    def export_project(self, folder):
        from project_import import export_project
        from PyQt6.QtCore import QStandardPaths

        downloads = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DownloadLocation)
        directory = Path(downloads) if downloads and Path(downloads).is_dir() else Path.home()
        filename, _ = QFileDialog.getSaveFileName(
            self, 'Nén dự án Vision Law', str(directory / (Path(folder).name + '.zip')), 'Tệp ZIP (*.zip)')
        if not filename:
            return
        if not filename.lower().endswith('.zip'):
            filename += '.zip'
            if Path(filename).exists() and QMessageBox.question(
                    self, 'Thay thế tệp ZIP?', f'Tệp {filename} đã tồn tại. Bạn muốn thay thế tệp này?'
            ) != QMessageBox.StandardButton.Yes:
                return
        for document in list(self.documents.values()):
            if (document.name.startswith(folder + '/') and not self.vault.is_locked(document.name)
                    and not document.save()):
                return
        if not self.save_layout():
            return
        try:
            notes, boards, missing = export_project(self.vault, folder, filename)
        except (OSError, ValueError, RuntimeError, KeyError, TypeError) as error:
            QMessageBox.warning(self, 'Không nén được dự án', str(error))
            return
        message = f'Đã nén {notes} ghi chú và {boards} bảng vào {filename}'
        if missing:
            QMessageBox.information(self, 'Đã nén dự án', message +
                f'\nCó {missing} thẻ trỏ đến tệp nằm ngoài dự án hoặc đã mất. Các đường dẫn vẫn được giữ trong bảng.')
        self.statusBar().showMessage(message, 10000)

    def import_github_project(self):
        if not self.vault:return
        filename, _ = QFileDialog.getOpenFileName(
            self, 'Chọn gói Vision Law hoặc ZIP tải từ GitHub', '', 'Tệp ZIP (*.zip)')
        if not filename or not self.save_layout():return
        from project_import import import_project
        from zipfile import BadZipFile
        try:
            folder, ids, count, missing = import_project(
                self.vault, filename, (board['id'] for board in self.boards.data['boards']))
        except (OSError, ValueError, BadZipFile, RuntimeError, KeyError, TypeError, NotImplementedError) as error:
            QMessageBox.warning(self, 'Không nhập được dự án', str(error))
            return
        self.reload(preserve_documents=True)
        if folder not in self.folder_items:return
        item = self.folder_items[folder]
        if not item.isHidden():
            self.list.setCurrentItem(item)
            self.list.scrollToItem(item)
        if ids and not self.documents:
            self.open_board_id(ids[0])
        message = f'Đã nhập {folder} vào {self.vault.root.name} · {count} ghi chú · {len(ids)} bảng'
        if missing:
            QMessageBox.information(self, 'Đã nhập dự án', message +
                f'\nCó {missing} thẻ trỏ đến tệp không có trong ZIP. Các đường dẫn này được giữ trong bảng.')
        self.statusBar().showMessage(message, 10000)

    def open_vault_trash(self):
        if not self.vault:return
        from trash_dialog import TrashDialog
        try:self.trash_dialog=TrashDialog(self);self.trash_dialog.show()
        except Exception as error:QMessageBox.warning(self,'Không mở được thùng rác',str(error))

    def new_vault(self):
        parent = QFileDialog.getExistingDirectory(self, 'Chọn nơi chứa vault mới')
        if not parent:
            return
        name, ok = QInputDialog.getText(self, 'Tạo vault', 'Tên vault:')
        if ok:
            try:
                Vault.validate_name(name)
                from test_profile import root as test_root
                container=(test_root()/'vaults') if test_root() else Path(parent)
                container.mkdir(parents=True,exist_ok=True)
                root = container / name.strip()
                root.mkdir(exist_ok=False)
                self.load(root)
            except Exception as error:
                QMessageBox.warning(self, 'Không tạo được vault', str(error))

    def open_vault(self):
        root = QFileDialog.getExistingDirectory(self, 'Mở thư mục làm vault')
        if root:
            self.load(root)

    @stable_explorer
    def load(self, root, preserve_documents=False, skip_save=False):
        if not preserve_documents and not self.close_documents(): return
        new_lease=None
        try:
            if self.vault and hasattr(self.board,'history'):
                self.board.history.tim.stop();self.board.history.commit()
            from test_profile import isolated_vault
            vault = Vault(isolated_vault(root))
            vault.locked_folders = set(self.prefs.get(self.vault_pref_key('locked_folders', vault.root), []))
            from vault_lock import VaultLease
            if self._vault_lease is None or self._vault_lease.root!=vault.root:
                new_lease=VaultLease(vault.root)
            if self.vault and not skip_save and self.vault.root == vault.root and not self.save_layout():
                return
            board_store = Boards(vault)
            board_id = board_store.data.get("active")
            positions = board_store.get(board_id)["positions"] if board_id else {}
            names = vault.notes()
            # Read before replacing the visible vault; failures leave it intact.
            from note_reference_index import NoteReferenceIndex
            vault.reference_index=NoteReferenceIndex(vault,names)
            metadata={}
            for name in names:
                text=vault.read(name)[0];metadata[name]=details(text,name);vault.reference_index.update(name,text)
            vault.reference_index.last_check=__import__('time').monotonic()
            if self.vault and not skip_save and not self.save_layout():
                return
            if new_lease:
                if self._vault_lease:self._vault_lease.release()
                self._vault_lease=new_lease;new_lease=None
            self._note_details=metadata;self._note_detail_stamps=dict(vault.reference_index.stamps)
            self.vault, self.names = vault, names
            self.boards, self.active_board = board_store, board_id
            self.boards.on_change=self.board.history.changed
            self.current_root = vault.root
            self.list.rebuilding = True
            self.layout_timer.stop()
            self.board.cancel_connection()
            self.board.cancel_edge_click()
            if self.board.edge_editor: self.board.edge_editor.close()
            self.board.show_palette(None)
            self.board.cards, self.board.edges = {}, []
            self.board.scene().clear()
            self.list.clear()
            self.tree_items = {}
            folders = {}
            self.folder_items = folders
            for folder_path in vault.folders():
                parent = self.list.invisibleRootItem()
                prefix = ''
                for part in Path(folder_path).parts:
                    prefix = str(Path(prefix) / part)
                    if prefix not in folders:
                        item = ExplorerItem(parent, [part])
                        item.setData(0, Qt.ItemDataRole.UserRole + 1, prefix)
                        item.setChildIndicatorPolicy(QTreeWidgetItem.ChildIndicatorPolicy.ShowIndicator)

                        folders[prefix] = item
                    parent = folders[prefix]
            self.vault_label.setText(vault.root.name)
            recent = [str(vault.root)] + [r for r in self.prefs.get("recent_vaults", []) if r != str(vault.root)]
            self.prefs.set("recent_vaults", recent[:8])
            for i, name in enumerate(self.board_item_paths()):
                pos = positions.get(name, [(i % 3) * 310, (i // 3) * 180])
                if not isinstance(pos, list) or len(pos) != 2 or not all(isinstance(v, (int, float)) for v in pos):
                    pos = [(i % 3) * 310, (i // 3) * 180]
                if name in positions:
                    card = Card(self.board, name, pos)
                    self.board.cards[name] = card
                    self.board.scene().addItem(card)
            for name in names:
                parent = self.list.invisibleRootItem()
                prefix = ''
                for folder in Path(name).parts[:-1]:
                    prefix = str(Path(prefix) / folder)
                    if prefix not in folders:
                        folders[prefix] = ExplorerItem(parent, [folder])
                        folders[prefix].setData(0,Qt.ItemDataRole.UserRole+1,prefix)
                    parent = folders[prefix]
                item = ExplorerItem(parent, [Path(name).stem])
                item.setIcon(0,icon('note'))
                item.setData(0, Qt.ItemDataRole.UserRole, name)
                item.setToolTip(0, name)
                self.tree_items[name] = item
            self.board_tree_items={}
            for entry in self.boards.data['boards']:
                relative=self.boards.relative_path(entry['id']);parent=self.list.invisibleRootItem();prefix=''
                for folder in Path(relative).parts[:-1]:
                    prefix=str(Path(prefix)/folder)
                    if prefix not in folders:
                        folders[prefix]=ExplorerItem(parent,[folder]);folders[prefix].setData(0,Qt.ItemDataRole.UserRole+1,prefix)
                    parent=folders[prefix]
                item=ExplorerItem(parent,[Path(relative).stem]);item.setIcon(0,icon('board'));item.setData(0,BOARD,entry['id']);item.setToolTip(0,relative)
                self.board_tree_items[entry['id']]=item
            self.list.sync_file_labels()
            self.refresh_folder_filter()
            self.list.sortItems(0, Qt.SortOrder.AscendingOrder)
            expanded = self.vault_pref('expanded', [])
            for path, item in folders.items():
                item.setExpanded(path in expanded)
            self.list.rebuilding = False
            self.rebuild_tabs()
            self.refresh_links()
            self.type_filter.blockSignals(True);self.type_filter.setCurrentIndex(self.vault_pref('type_filter',0));self.type_filter.blockSignals(False)
            self.filter(self.search.text())
            self.setWindowTitle(('Vision law TEST '+__import__('version').VERSION+' — ' if __import__('test_profile').root() else 'Vision law — ') + str(vault.root))
            self.restore_board_view()
            self.board.history.activate()
        except Exception as error:
            if new_lease:new_lease.release()
            QMessageBox.warning(self, 'Không mở được vault', str(error))

    def set_board_view_only(self,enabled):
        if self.board_file_locked():return
        if not self.boards or not self.active_board:return
        self.boards.get(self.active_board)['view_only']=bool(enabled)
        self.board.cancel_connection();self.board.cancel_edge_click();self.board.clear_drop_preview();self.board._blank_click_count=0
        if self.board.edge_editor:self.board.edge_editor.close()
        self.boards.save();self.sync_board_view_mode();self.board.junctions.sync_visibility()
        self.statusBar().showMessage('Chế độ xem · Mở/xem nhanh và đổi cấp ghi chú · Có thể di chuyển góc nhìn, thu phóng' if enabled else 'Đã mở khóa chỉnh sửa bảng')

    def sync_board_view_mode(self):
        enabled=self.board.view_only
        self.board.regions.sync();self.regions_button.setEnabled(bool(self.active_board));self.find_board_button.setEnabled(bool(self.active_board));self.board.tiers.sync_control()
        blocked=self.view_only_button.blockSignals(True);self.view_only_button.setChecked(enabled);self.view_only_button.blockSignals(blocked)
        for button in self.board_edit_buttons:button.setEnabled(not enabled and bool(self.active_board))
        self.view_only_button.setEnabled(bool(self.active_board))
        self.empty_board_page.setGeometry(self.board.viewport().rect());self.empty_board_page.setVisible(not bool(self.active_board))
        if not self.active_board:self.empty_board_page.raise_()
        for card in self.board.cards.values():
            if enabled:card._dragging=False
            card.setFlag(card.GraphicsItemFlag.ItemIsMovable,not enabled and not self.vault.is_locked(card.name))

    def refresh_links(self):
        self.sync_board_view_mode()
        if not self.vault or not self.boards or not self.active_board:
            self.connections=[];return
        self.connections = [tuple(edge) for edge in self.boards.get(self.active_board)['edges']
                            if edge[0] in self.board.cards and edge[1] in self.board.cards]
        self.board.redraw_edges()
        self.statusBar().showMessage(f'{len(self.board.cards)} ghi chú trên bảng • {len(self.connections)} đường nối riêng • Bảng tự lưu')

    def save_layout(self):
        if self.board_file_locked():return True
        if self.vault and self.boards and self.active_board:
            try:
                data = self.boards.get(self.active_board)
                known=set(self.board_item_paths())
                missing = {name:pos for name,pos in data['positions'].items() if name not in known}
                data['positions'] = {**missing, **{name:[card.x(),card.y()] for name,card in self.board.cards.items()}}
                # Missing notes remain in the saved board rather than silently disappearing.
                center=self.board.mapToScene(self.board.viewport().rect().center())
                data['view']={'scale':self.board.transform().m11(),'center':[center.x(),center.y()]}
                self.boards.data['active'] = self.active_board
                self.boards.save()
            except Exception as error:
                QMessageBox.warning(self,'Không lưu được bảng',str(error))
                return False
        return True

    def rebuild_tabs(self):
        self.changing_tabs = True
        while self.tabs.count(): self.tabs.removeTab(0)
        for identity in self.boards.data['open']:
            data = self.boards.get(identity)
            index = self.tabs.addTab(data['name'])
            self.tabs.setTabData(index,identity)
        identities = self.boards.data['open']
        if self.active_board in identities: self.tabs.setCurrentIndex(identities.index(self.active_board))
        self.changing_tabs = False

    def show_board(self,identity):
        self.board.apply_pending_zoom()
        self.board.pipe_preview_panel.hide()
        self.board.history.tim.stop();self.board.history.commit()
        if not self.close_documents(): return
        self.layout_timer.stop()
        self.board.cancel_connection()
        self.board.cancel_edge_click()
        if self.board.edge_editor: self.board.edge_editor.close()
        self.active_board = identity
        self.boards.data['active'] = identity
        self.board.show_palette(None)
        self.board.cards, self.board.edges = {}, []
        self.board.scene().clear()
        known=set(self.board_item_paths())
        for name,position in self.boards.get(identity)['positions'].items():
            if name not in known: continue
            card = Card(self.board,name,position)
            self.board.cards[name] = card
            self.board.scene().addItem(card)
        self.refresh_links()
        self.restore_board_view()
        self.boards.save()
        self.board.history.activate()

    def switch_tab(self,index):
        if self.changing_tabs or index<0 or not self.boards: return
        identity = self.tabs.tabData(index)
        if identity != self.active_board:
            if not self.close_documents():
                self.rebuild_tabs();return
            if not self.save_layout():
                self.rebuild_tabs()
                return
            self.show_board(identity)

    def tabs_reordered(self,*_):
        if self.changing_tabs or not self.boards: return
        self.boards.data['open'] = [self.tabs.tabData(i) for i in range(self.tabs.count())]
        self.boards.save()

    def new_board(self):
        if not self.vault or not self.close_documents(): return
        name,ok=QInputDialog.getText(self,'Bảng mới','Tên bảng:')
        if ok and name.strip() and self.save_layout():
            identity=self.boards.create(name.strip(),self.selected_folder())
            self.show_board(identity)
            self.rebuild_tabs()
            self.reload()

    def open_board_id(self,identity):
        if not self.save_layout() or not self.close_documents():return
        if identity not in self.boards.data['open']:self.boards.data['open'].append(identity)
        self.show_board(identity);self.rebuild_tabs();self.show_board_page()

    def open_board(self):
        if not self.boards or not self.close_documents(): return
        choices=self.boards.data['boards']
        if not choices:self.new_board();return
        labels=[str(i+1)+'. '+b['name'] for i,b in enumerate(choices)]
        label,ok=QInputDialog.getItem(self,'Mở bảng đã lưu','Bảng:',labels,0,False)
        if ok and self.save_layout():
            identity=choices[labels.index(label)]['id']
            if identity not in self.boards.data['open']: self.boards.data['open'].append(identity)
            self.show_board(identity)
            self.rebuild_tabs()

    def close_tab(self,index):
        if not self.boards or not self.close_documents() or not self.save_layout(): return
        identity=self.tabs.tabData(index)
        self.boards.data['open'].remove(identity)
        if not self.boards.data['open']:
            self.layout_timer.stop();self.board.history.tim.stop();self.board.history.key=None
            self.board.cancel_connection();self.board.cancel_edge_click();self.board.clear_drop_preview();self.board.quick_preview.hide();self.board.show_palette(None)
            self.active_board=None;self.boards.data['active']=None;self.connections=[]
            self.board.cards,self.board.edges={},[];self.board.scene().clear();self.refresh_links()
        elif identity==self.active_board:self.show_board(self.boards.data['open'][max(0,index-1)])
        self.boards.save()
        self.rebuild_tabs()

    def rename_board(self,index):
        if index<0 or not self.boards: return
        data=self.boards.get(self.tabs.tabData(index))
        name,ok=QInputDialog.getText(self,'Đổi tên bảng','Tên:',text=data['name'])
        if ok and name.strip():
            try:
                target=name.strip().removesuffix('.vlaw')
                self.vault.validate_name(target)
                source=self.boards.relative_path(data['id'])
                destination=str(Path(source).with_name(target+'.vlaw'))
                if source!=destination:self.list.relocate(source,destination)
            except Exception as error:QMessageBox.warning(self,'Không đổi tên bảng được',str(error))

    def delete_note_from_vault(self,name):
        if not self.active_board or self.board.view_only:return
        item=self.tree_items.get(name)
        if item is not None:self.list.trash_item(item,from_board=True)

    def board_item_paths(self):
        return [*self.names, *self.boards.item_paths()]

    def add_board_card(self,identity):
        if identity!=self.active_board:
            self.add_to_board([self.boards.relative_path(identity)])

    def add_to_board(self,names):
        if not self.active_board or self.board.view_only:return
        count=len(self.board.cards);known=set(self.board_item_paths());added=[]
        for name in names:
            if name not in known or name in self.board.cards or self.vault.is_locked(name):continue
            self.boards.get(self.active_board).setdefault('styles',{}).setdefault(name,{'tier':10,'color':COLORS[9],'custom_color':False})
            card=Card(self.board,name,[(count%3)*310,(count//3)*180]);self.board.cards[name]=card;self.board.scene().addItem(card)
            self.board._dirty_cards.add(name);added.append(name);count+=1
        if not added:return
        self.save_layout()
        connections=[tuple(edge) for edge in self.boards.get(self.active_board)['edges'] if edge[0] in self.board.cards and edge[1] in self.board.cards]
        if connections!=self.connections:self.refresh_links()
        else:
            self.board.redraw_edges(geometry_only=True);self.board.overview.sync()
            self.statusBar().showMessage(f'{count} ghi chú trên bảng • {len(self.connections)} đường nối riêng • Bảng tự lưu')

    def add_notes_dialog(self):
        if not self.active_board or self.board.view_only:return
        if not self.vault:return
        from note_picker import NotePicker
        dialog=NotePicker(self)
        if dialog.exec()==QDialog.DialogCode.Accepted:
            if dialog.board_card_to_insert:
                self.add_board_card(dialog.board_card_to_insert)
                self.fit()
            elif dialog.board_to_insert:
                self.show_board_page();self.board.placement.start(dialog.board_to_insert)
            else:self.add_to_board(dialog.selected_names());self.fit()

    def find_on_board(self):
        from board_find import find_on_board
        find_on_board(self)

    def import_note_relations(self,name):
        if not self.active_board or self.board.view_only:return
        from dossier import legacy_related
        records=legacy_related(self,name,'out')+legacy_related(self,name,'in')
        records=list({tuple(r['pair']):r for r in records if not any(self.vault.is_locked(n) for n in r['pair'])}.values())
        dialog=QDialog(self);dialog.setWindowTitle('Chọn liên kết của '+Path(name).stem);dialog.resize(540,400)
        layout=QVBoxLayout(dialog);layout.addWidget(QLabel('Chỉ các liên kết được chọn mới xuất hiện trên bảng này.'))
        listing=QListWidget();layout.addWidget(listing)
        for record in records:
            a,b=record['pair'];listing.addItem(details(self.vault.read(a)[0],a)[0]+' → '+details(self.vault.read(b)[0],b)[0])
            item=listing.item(listing.count()-1);item.setFlags(item.flags()|Qt.ItemFlag.ItemIsUserCheckable);item.setCheckState(Qt.CheckState.Unchecked)
        button=QPushButton('Đưa các liên kết đã chọn lên bảng');layout.addWidget(button)
        def apply():
            for i,record in enumerate(records):
                if listing.item(i).checkState()==Qt.CheckState.Checked:
                    self.add_to_board(list(record['pair']));self.add_connection(*record['pair'])
            dialog.accept()
        button.clicked.connect(apply);dialog.exec()

    def add_connection(self,source,target,source_port=None,target_port=None):
        if self.vault.is_locked(source) or self.vault.is_locked(target):return
        if not self.active_board or self.board.view_only:return
        self.board.history.commit()
        if not self.save_layout(): return
        try:
            self.boards.connect(self.active_board,source,target)
            if source_port and target_port:
                data=self.boards.get(self.active_board)
                data.setdefault('ports',{})[source+'\n'+target]={'source':source_port,'target':target_port}
                self.boards.save()
            self.refresh_links();self.board.history.commit()
        except Exception as error: QMessageBox.warning(self,'Không lưu được đường nối',str(error))

    def remove_connection(self,pair):
        if any(self.vault.is_locked(name) for name in pair):return
        if not self.active_board or self.board.view_only:return
        self.board.history.commit()
        data=self.boards.get(self.active_board)
        data['edges']=[edge for edge in data['edges'] if tuple(edge)!=tuple(pair)]
        from branch_graph import prune
        prune(data)
        for field in ('edge_styles','edge_categories','ports'):data.get(field,{}).pop('\n'.join(pair),None)
        self.boards.save()
        self.refresh_links();self.board.history.commit()

    def remove_from_board(self,name):
        from board_selection import remove
        remove(self.board,[name])

    def reload(self, preserve_documents=False):
        if self.vault:
            self.layout_timer.stop()
            self.load(self.vault.root,preserve_documents=preserve_documents,skip_save=True)

    def copy_path(self, path, absolute=False):
        if absolute:
            if not self.vault:return
            path=str(self.vault.folder_path(path or ''))
        QApplication.clipboard().setText(path)
        self.statusBar().showMessage('Đã sao chép đường dẫn: '+path,5000)

    @stable_explorer
    def create_in_folder(self, folder, position=None):
        try:
            relative=self.vault.create_untitled(folder);self.names.append(relative)
            text=self.vault.read(relative)[0]
            if hasattr(self.vault,'reference_index'):
                index=self.vault.reference_index;index.paths[relative]=self.vault.root/relative;index.update(relative,text)
            self._note_details[relative]=details(text,relative)
            parent=self.folder_items.get(folder,self.list.invisibleRootItem())
            item=ExplorerItem(parent,[Path(relative).stem]);item.setIcon(0,icon('note'));item.setData(0,Qt.ItemDataRole.UserRole,relative);item.setToolTip(0,relative);self.tree_items[relative]=item
            self.list.sync_file_labels([relative])
            # Insert one row in the existing order instead of reloading/sorting the vault.
            end=parent.childCount()-1;left,right=0,end
            while left<right:
                middle=(left+right)//2
                if item<parent.child(middle):right=middle
                else:left=middle+1
            if left!=end:parent.takeChild(end);parent.insertChild(left,item)
            if self.search.text() or self.type_filter.currentIndex():self.filter(self.search.text())
            self.add_to_board([relative])
            if position is not None:self.board.cards[relative].setPos(position);self.save_layout()
            self.edit(relative)
            return relative
        except Exception as error:QMessageBox.warning(self,'Không tạo được',str(error))

    def create_on_board(self,position=None):
        if self.board.view_only:return
        if not self.vault or not self.active_board:return
        folder=Path(self.boards.relative_path(self.active_board)).parent
        return self.create_in_folder('' if folder==Path('.') else str(folder),position)

    def create_at(self,position):
        return self.create_on_board(position)

    def create(self):
        if not self.vault:
            self.open_vault()
        if not self.vault:
            return
        folder = self.vault_pref('new_folder', '')
        if folder == '@selected':
            folder = self.selected_folder()
        self.create_in_folder(folder)

    def connect_notes(self):
        names=list(self.board.cards)
        if len(names) < 2:
            return
        source, ok = QInputDialog.getItem(self, 'Nối ghi chú', 'Từ ghi chú:', names, 0, False)
        if not ok:
            return
        targets = [n for n in names if n != source]
        target, ok = QInputDialog.getItem(self, 'Nối ghi chú', 'Đến ghi chú:', targets, 0, False)
        if ok:
            try:
                self.add_connection(source, target)
            except Exception as error:
                QMessageBox.warning(self, 'Không nối được', str(error))

    def flush_documents(self):
        for document in list(self.documents.values()):
            if not document.save():return False
        return True

    def close_documents(self):
        for document in list(self.documents.values())[::-1]:
            if not document.close(): return False
        return True

    def show_board_page(self):
        self.desk.board()

    def cycle_document(self):
        self.page_switcher.advance()

    def position_document(self,document):
        pass  # The MDI window owns its position and size.

    def resizeEvent(self,event):
        super().resizeEvent(event)
        if hasattr(self,'desk'):self.desk.resize()

    def raise_document(self, document):
        document.refresh_relations()
        self.desk.open(document)
        for item in self.documents.values():item.refresh_stack()

    def edit(self, name):
        if Path(name).suffix.lower()=='.vlaw':
            identity=self.boards.identity_for_path(name)
            if identity and identity!=self.active_board:self.open_board_id(identity)
            return
        if self.boards and not self.active_board:
            self.open_board()
            if not self.active_board:return
        try:
            if name in self.documents:
                self.raise_document(self.documents[name]);return
            from dossier import Dossier
            document=Dossier(self,name)
            document.apply_folder_lock()
            self.documents[name]=document
            self.document_order.append(name)
            self.raise_document(document)
        except Exception as error:
            QMessageBox.warning(self, 'Không mở được ghi chú', str(error))

    def focus(self, name):
        if name not in self.board.cards:
            self.add_to_board([name])
        card = self.board.cards.get(name)
        if card is None:
            self.edit(name)
            return
        self.board.centerOn(card)
        self.board.scene().clearSelection()
        card.setSelected(True)
        self.edit(name)

    def change_folder_filter(self):
        if self.vault:
            self.set_vault_pref('search_folders', list(self.folder_filter.scopes))
            self.set_vault_pref('search_folder_mode', self.folder_filter.mode)
        self.filter(self.search.text(), preserve_expansion=True)

    def change_type_filter(self,index):
        if self.vault:self.set_vault_pref('type_filter',index)
        self.filter(self.search.text())

    def filter(self, query, *, preserve_expansion=False):
        tree = self.list
        kind = self.type_filter.currentIndex()
        folded_query = query.casefold()
        scope = self.folder_filter.scopes
        mode = self.folder_filter.mode
        previous_rebuilding = tree.rebuilding
        updates, animated = tree.updatesEnabled(), tree.isAnimated()
        tree.rebuilding = True
        tree.setUpdatesEnabled(False)
        tree.setAnimated(False)
        try:
            def visit(item):
                if item.childCount():
                    show = False
                    for index in range(item.childCount()):
                        show = visit(item.child(index)) or show
                    if query and not preserve_expansion and show and not item.isExpanded():
                        item.setExpanded(True)
                else:
                    note = item.data(0, NOTE)
                    board = item.data(0, BOARD)
                    name = note or (self.boards.relative_path(board) if board else item.text(0))
                    folder = item.data(0, NOTE + 1)
                    relative = folder if folder is not None else name
                    in_scope = not scope or any(relative == folder or relative.startswith(folder + '/') for folder in scope)
                    locked = bool(self.vault and self.vault.is_locked(relative))
                    searchable = mode in ('all', 'custom') or (mode == 'locked' and locked) or (mode == 'unlocked' and not locked)
                    # Empty folders must remain available for creating files while browsing.
                    matches_type = (kind == 0 or (kind == 1 and bool(note)) or
                                    (kind == 2 and bool(board)) or (folder is not None and not query))
                    show = in_scope and searchable and matches_type and folded_query in name.casefold()
                if item.isHidden() == show:
                    item.setHidden(not show)
                return show

            root = tree.invisibleRootItem()
            for index in range(root.childCount()):
                visit(root.child(index))
            if not query and not preserve_expansion:
                expanded = set(self.vault_pref('expanded', []))
                for path, item in self.folder_items.items():
                    wanted = path in expanded
                    if item.isExpanded() != wanted:
                        item.setExpanded(wanted)
        finally:
            tree.rebuilding = previous_rebuilding
            tree.setAnimated(animated)
            tree.setUpdatesEnabled(updates)

    def restore_board_view(self):
        if not self.boards or not self.active_board:return
        view=self.boards.get(self.active_board).get('view')
        if view:
            self.board.resetTransform();scale=max(0.01,min(3.0,float(view['scale'])))
            self.board.scale(scale,scale);self.board.centerOn(QPointF(*view['center']));self.update_zoom_display()
        else:self.fit()

    def update_zoom_display(self):
        if not hasattr(self,'zoom_display'):return
        self.board.overview.sync();self.board.junctions.sync_visibility()
        self.zoom_display.blockSignals(True);self.zoom_display.setValue(self.board.transform().m11()*100);self.zoom_display.blockSignals(False)

    def fit(self):
        if self.board.cards:
            visible=[card.sceneBoundingRect() for card in self.board.cards.values() if card.isVisible()]
            visible.extend(pipe.sceneBoundingRect() for pipe in self.board.edges+list(self.board.junctions.items.values()) if pipe.isVisible())
            if not visible:return
            rect=QRectF(visible[0])
            for bound in visible[1:]:rect=rect.united(bound)
            rect=rect.adjusted(-70,-70,70,70)
            self.board.fitInView(rect, Qt.AspectRatioMode.KeepAspectRatio)
            if self.board.transform().m11() > 1:
                self.board.resetTransform()
                self.board.centerOn(rect.center())
            self.update_zoom_display();self.board.history.changed()

    def restore_workspace(self):
        if not self.vault:return
        state = self.vault_pref('workspace_session', {})
        self.sidebar_width = state.get('sidebar_width', self.sidebar_width)
        sizes = state.get('sidebar_sizes')
        if sizes:self.sidebar_split.setSizes(sizes)
        if state.get('sidebar_hidden', False):self.toggle_sidebar()
        self.search.setText(state.get('search', ''))
        self.desk.restore_session(state.get('desk', {}))

    def closeEvent(self, event):
        open_documents = dict(self.documents)
        desk_state = self.desk.session_state()
        workspace = {'desk':desk_state,'sidebar_width':self.sidebar_width,
                     'sidebar_sizes':self.sidebar_split.sizes(),
                     'sidebar_hidden':self.note_sidebar.isHidden(),'search':self.search.text()}
        geometry = self.saveGeometry()
        if self.close_documents() and self.save_layout():
            if self.vault:
                # A pending title can rename the file while the editor closes.
                for group in desk_state['groups']:
                    for pane in group['panes']:
                        for note in pane['notes']:
                            note['name'] = open_documents[note['name']].name
                self.set_vault_pref('workspace_session', workspace)
            self.prefs.set('window_geometry', geometry)
            self.prefs.store.sync()
            self.layout_timer.stop()
            self.board.history.tim.stop()
            self.board.cancel_edge_click()
            self.page_switcher.finish(False)
            QApplication.instance().removeEventFilter(self.page_switcher)
            QApplication.instance().removeEventFilter(self.board_shortcuts)
            if self._vault_lease:self._vault_lease.release();self._vault_lease=None
            event.accept()
        else:
            event.ignore()

def main():
    from version import VERSION
    if '--version' in sys.argv:
        print('Vision law '+VERSION);return
    app = QApplication([sys.argv[0], '-name', 'vision-law-test' if __import__('test_profile').root() else 'vision-law'])
    testing=bool(__import__('test_profile').root())
    app.setApplicationName('Vision law TEST' if testing else 'Vision law');app.setApplicationVersion(VERSION)
    app.setApplicationDisplayName('Vision law TEST' if testing else 'Vision law');app.setDesktopFileName('vision-law-test' if testing else 'vision-law')
    app.setWindowIcon(QIcon(str(Path(__file__).parent/'assets/vision-law.svg')))
    from runtime import configure_logging,default_vault,save_recovery,offer_recovery
    smoke_errors=[]
    if '--smoke-test' in sys.argv:
        # A package probe must fail with diagnostics instead of waiting forever
        # for a modal dialog on an offscreen display.
        def smoke_dialog(parent,title,text,*args,**kwargs):
            smoke_errors.append(str(title)+': '+str(text));print('SMOKE_DIALOG_ERROR '+smoke_errors[-1],file=sys.stderr,flush=True)
            app.exit(2);return QMessageBox.StandardButton.Cancel
        QMessageBox.warning=smoke_dialog;QMessageBox.critical=smoke_dialog;QMessageBox.information=smoke_dialog
    configure_logging();apply_theme(app)
    arguments=[arg for arg in sys.argv[1:] if not arg.startswith('--')]
    root=Path(arguments[0]).expanduser() if arguments else default_vault()
    window=Window(root);app.vision_window=window
    smoke_test = '--smoke-test' in sys.argv
    if not smoke_test:
        geometry = window.prefs.get('window_geometry', QByteArray())
        if geometry:window.restoreGeometry(geometry)
    recovery_timer=QTimer(window);recovery_timer.setInterval(5000)
    recovery_timer.timeout.connect(lambda:save_recovery(window));recovery_timer.start()
    app.aboutToQuit.connect(lambda:save_recovery(window))
    window.show()
    def restore_startup():
        window.restore_board_view()
        window.board.history.activate()
        if not smoke_test:
            window.restore_workspace()
            offer_recovery(window)
    QTimer.singleShot(0,restore_startup)
    if smoke_test:
        def smoke():
            try:
                if smoke_errors:raise RuntimeError('; '.join(smoke_errors))
                if not window.vault or not window.boards:raise RuntimeError('Vault did not load')
                name=window.vault.create('Kiểm tra đóng gói')
                window.reload();window.add_to_board([name]);window.edit(name)
                document=window.documents[name];document.input.setPlainText('Nội dung kiểm tra\n\nDòng thứ ba')
                if not document.save():raise RuntimeError('Note save failed')
                if smoke_errors:raise RuntimeError('; '.join(smoke_errors))
                print('SMOKE_OK '+VERSION,flush=True)
                window.close();app.quit()
            except Exception:
                import traceback;traceback.print_exc();app.exit(2)
        QTimer.singleShot(150,smoke)
    sys.exit(app.exec())

if __name__ == '__main__':
    import runpy
    runpy.run_module('launch_test',run_name='__main__')
