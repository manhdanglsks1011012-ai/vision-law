"""Independent board snapshots, placed as a collision-checked building footprint."""
from copy import deepcopy
import uuid
from PyQt6.QtCore import Qt,QObject,QEvent,QTimer,QPointF,QRectF
from PyQt6.QtGui import QColor,QPainter,QPen,QFont,QFontMetricsF
from PyQt6.QtWidgets import (QDialog,QVBoxLayout,QLineEdit,QTreeWidget,QTreeWidgetItem,
    QLabel,QDialogButtonBox,QWidget,QMessageBox)
from relation_types import ensure_categories
from card_visuals import card_width, card_height

PADDING=160
SUGGESTION_GAP=PADDING+32


def bounds(data):
    result=QRectF()
    for name,(x,y) in data['positions'].items():result=result.united(QRectF(x,y,card_width(name),card_height(name)))
    for region in data.get('regions',[]):result=result.united(QRectF(*region['rect']))
    # Rails can extend beyond the outermost cards. Include their configured gap,
    # also for nested branch loops, so the footprint contains the whole diagram.
    margin=0
    for a,b in data['edges']:
        key=a+'\n'+b;ports=data.get('ports',{}).get(key,{})
        if ports.get('source')==ports.get('target') and ports.get('source'):
            margin=max(margin,data.get('edge_styles',{}).get(key,{}).get('route_gap',64))
    from branch_graph import ordered_links
    root_margin=margin;depths={}
    for link in ordered_links(data):
        depth=max((depths.get(e.get('id'),0) for e in (link['source'],link['target'])),default=0)
        if link['source'].get('port')==link['target'].get('port') and link['source'].get('port'):
            depth+=link.get('route_gap',64)
        depths[link['id']]=depth;margin=max(margin,root_margin+depth)
    result=result.adjusted(-margin,-margin,margin,margin)
    rail_bounds=QRectF(result);slots={};metrics=QFontMetricsF(QFont('Sans Serif',9))
    categories={c['id']:c['name'] for c in data.get('relation_categories',[])}
    def labels(target,side,label,note,slot=0,source=None):
        nonlocal result
        x,y=data['positions'][target]
        height=card_height(target);width=card_width(target)
        dx,dy={'left':(0,height/2),'right':(width,height/2),
               'top':(width/2,0),'bottom':(width/2,height)}[side]
        end=QPointF(x+dx,y+dy)
        for text,below in ((label,False),(note,True)):
            if not text:continue
            width=min(360,metrics.horizontalAdvance(text)+20);shift=slot*36
            if side in ('left','right'):
                rect=QRectF(end.x()-width-18 if side=='left' else end.x()+18,end.y()+12+shift if below else end.y()-40-shift,width,28)
                if source and rect.intersects(QRectF(*data['positions'][source],card_width(source),card_height(source))):
                    rect=QRectF(x+14,y+height+12+shift if below else y-40-shift,width,28)
            else:rect=QRectF(end.x()-width-14 if below else end.x()+14,end.y()-44-shift if side=='top' else end.y()+16+shift,width,28)
            result=result.united(rect)
    for a,b in data['edges']:
        key=a+'\n'+b;side=data.get('ports',{}).get(key,{}).get('target','left' if data['positions'][b][0]>=data['positions'][a][0] else 'right')
        slot=slots.get((b,side),0);slots[b,side]=slot+1;style=data.get('edge_styles',{}).get(key,{})
        label=' · '.join(categories[c] for c in data.get('edge_categories',{}).get(key,[]) if c in categories) or 'Chưa phân loại'
        note=style.get('label','') if style.get('show_note',bool(style.get('label'))) else ''
        labels(b,side,label,note,slot,a)
    for link in data.get('branch_links',[]):
        target=link['target']
        if target['kind']=='note':labels(target['note'],target['port'],' · '.join(categories[c] for c in link.get('categories',[]) if c in categories) or 'Chưa phân loại',link.get('note',''))
        else:result=result.united(rail_bounds.adjusted(-378,-76,378,76))
    return result


def merged(destination,source,offset):
    """Never move/reuse an existing card silently: one card per note today."""
    if set(destination['positions'])&set(source['positions']):
        raise ValueError('Hai bảng có ghi chú trùng nhau. Chưa thể chèn nguyên bố cục khi một ghi chú đã có trên bảng đích.')
    result=deepcopy(destination);source=deepcopy(source)
    ensure_categories(result);ensure_categories(source);categories={}
    for category in source['relation_categories']:
        match=next((c for c in result['relation_categories'] if (c['name'],c.get('color'))==(category['name'],category.get('color'))),None)
        if match is None:
            match={**category,'id':uuid.uuid4().hex};result['relation_categories'].append(match)
        categories[category['id']]=match['id']
    for name,(x,y) in source['positions'].items():result['positions'][name]=[x+offset.x(),y+offset.y()]
    result['edges'].extend(source['edges'])
    for field in ('styles','dossiers'):
        result.setdefault(field,{}).update({name:value for name,value in source.get(field,{}).items() if name in source['positions']})
    edge_keys={a+'\n'+b for a,b in source['edges']}
    for field in ('ports','edge_styles'):
        result.setdefault(field,{}).update({key:value for key,value in source.get(field,{}).items() if key in edge_keys})
    for key,values in source.get('edge_categories',{}).items():
        if key.split('\n')[0] in source['positions']:
            result.setdefault('edge_categories',{})[key]=[categories.get(c,c) for c in values]
    result.setdefault('hidden_references',[]).extend(key for key in source.get('hidden_references',[]) if key.split('\n')[0] in source['positions'])
    identities={link['id']:uuid.uuid4().hex for link in source.get('branch_links',[])}
    for link in source.get('branch_links',[]):
        link['id']=identities[link['id']];link['categories']=[categories.get(c,c) for c in link.get('categories',[])]
        for endpoint in (link['source'],link['target']):
            if endpoint['kind']=='branch':endpoint['id']=identities[endpoint['id']]
        result.setdefault('branch_links',[]).append(link)
    for region in source.get('regions',[]):
        region['id']=uuid.uuid4().hex;region['rect'][0]+=offset.x();region['rect'][1]+=offset.y()
        result.setdefault('regions',[]).append(region)
    return result


class BoardInsertPicker(QDialog):
    def __init__(self,window, *, as_card=False):
        self.as_card=as_card
        super().__init__(window);self.setWindowTitle('Thêm thẻ bảng' if as_card else 'Chèn bảng vào bảng hiện tại');self.resize(700,460)
        self.window=window;layout=QVBoxLayout(self)
        self.search=QLineEdit();self.search.setPlaceholderText('Tìm tên bảng hoặc thư mục…');layout.addWidget(self.search)
        self.listing=QTreeWidget();self.listing.setHeaderLabels(['Bảng','Thư mục','Ghi chú']);self.listing.setRootIsDecorated(False);layout.addWidget(self.listing,1)
        self.info=QLabel();self.info.setWordWrap(True);layout.addWidget(self.info)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel)
        self.place=buttons.button(QDialogButtonBox.StandardButton.Ok);self.place.setText('Thêm thẻ bảng' if as_card else 'Chọn vị trí đặt')
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText('Hủy');layout.addWidget(buttons)
        from pathlib import Path
        self.rows=[]
        for data in window.boards.data['boards']:
            if data['id']==window.active_board:continue
            path=window.boards.relative_path(data['id'])
            if window.vault.is_locked(path) or (not as_card and any(window.vault.is_locked(name) for name in data['positions'])):continue
            item=QTreeWidgetItem([data['name'],str(Path(path).parent),str(len(data['positions']))])
            item.setData(0,Qt.ItemDataRole.UserRole,data['id']);item.setToolTip(0,path);self.listing.addTopLevelItem(item);self.rows.append(item)
        self.listing.setColumnWidth(0,300);self.listing.setColumnWidth(1,230)
        self.search.textChanged.connect(self.filter);self.listing.currentItemChanged.connect(self.refresh)
        self.listing.itemActivated.connect(lambda *_:self.accept() if self.place.isEnabled() else None)
        buttons.accepted.connect(self.accept);buttons.rejected.connect(self.reject);self.filter()
    def selected_id(self):
        item=self.listing.currentItem()
        return item.data(0,Qt.ItemDataRole.UserRole) if item and not item.isHidden() else None
    def filter(self):
        query=self.search.text().casefold()
        for item in self.rows:item.setHidden(query not in (item.text(0)+' '+item.text(1)).casefold())
        if not self.selected_id():self.listing.setCurrentItem(next((r for r in self.rows if not r.isHidden()),None))
        self.refresh()
    def refresh(self,*_):
        identity=self.selected_id();message='Chọn bảng, sau đó di chuột trên bảng trắng để đặt sơ đồ.';valid=False
        if identity:
            data=self.window.boards.get(identity);target=self.window.boards.get(self.window.active_board)
            if self.as_card:
                path=self.window.boards.relative_path(identity)
                valid=path not in target['positions']
                self.info.setText('Nhấp đúp vào thẻ để mở bảng trong tab riêng.' if valid else 'Bảng này đã có thẻ.')
                self.place.setEnabled(valid)
                return
            overlap=set(data['positions'])&set(target['positions'])
            missing=set(data['positions'])-set(self.window.board_item_paths())
            locked = any(self.window.vault.is_locked(name) for name in data['positions'])
            valid=bool(data['positions']) and not overlap and not missing and not locked
            if locked:message='Bảng nguồn có ghi chú trong thư mục đã khóa.'
            elif overlap:message=f'Có {len(overlap)} ghi chú đã nằm trên bảng đích. Chưa thể chèn nguyên bố cục; các thẻ hiện có sẽ được giữ nguyên.'
            elif missing:message=f'Bảng nguồn có {len(missing)} ghi chú không còn trong vault.'
            elif not data['positions']:message='Bảng này chưa có ghi chú.'
        elif not self.rows:message='Chưa có bảng khác để chèn.'
        self.info.setText(message);self.place.setEnabled(valid)
    def accept(self):
        if self.place.isEnabled():super().accept()


class Footprint(QWidget):
    def __init__(self,manager):
        super().__init__(manager.board.viewport());self.manager=manager
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
    def paintEvent(self,event):
        m=self.manager
        if not m.source:return
        p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect=m.board.viewportTransform().mapRect(m.rect)
        color=QColor('#86bc83' if m.valid else '#f06464');fill=QColor(color);fill.setAlpha(35)
        p.setPen(QPen(color,2,Qt.PenStyle.DashLine));p.setBrush(fill);p.drawRect(rect)
        text=m.source['name']+' · '+str(len(m.source['positions']))+' ghi chú\n'+('Click để đặt' if m.valid else 'Chồng lấn — hãy chọn chỗ trống')+' · Esc / chuột phải để hủy'
        label=QRectF(max(8,min(rect.left(),self.width()-350)),max(8,min(rect.top()-66,self.height()-66)),340,58)
        p.fillRect(label,QColor('#24212b'));p.setPen(color);p.drawText(label.adjusted(8,4,-8,-4),Qt.TextFlag.TextWordWrap,text)


class OccupiedIndex:
    """Static bounding volume tree for placement without scanning a large board on every move."""
    def __init__(self,rectangles):
        rects=sorted(rectangles,key=lambda r:(r.center().x(),r.center().y()))
        def build(low,high):
            if high-low<=12:
                leaves=rects[low:high];box=QRectF()
                for rect in leaves:box=box.united(rect)
                return box,leaves,None
            mid=(low+high)//2;left,right=build(low,mid),build(mid,high)
            return left[0].united(right[0]),left,right
        self.root=build(0,len(rects))
    def intersects(self,rect):
        def hit(node):
            box,left,right=node
            if not box.intersects(rect):return False
            return any(r.intersects(rect) for r in left) if right is None else hit(left) or hit(right)
        return hit(self.root)


class BoardPlacement(QObject):
    def __init__(self,board):
        super().__init__(board);self.board=board;self.source=None;self.rect=QRectF();self.valid=False;self.suppress_right=False;self.swallow_release=False;self.pan=None
        self.overlay=Footprint(self);self.overlay.hide();self.timer=QTimer(self);self.timer.setInterval(33);self.timer.timeout.connect(self.refresh)
        board.viewport().installEventFilter(self);board.installEventFilter(self)
    def cancel(self):
        self.source=None;self.pan=None;self.timer.stop();self.overlay.hide()
    def start(self,identity):
        w=self.board.window
        if not w.active_board or self.board.view_only or identity==w.active_board:return False
        if w.vault.is_locked(w.boards.relative_path(identity)):return False
        source=deepcopy(w.boards.get(identity));target=w.boards.get(w.active_board)
        if not source['positions'] or set(source['positions'])&set(target['positions']) or set(source['positions'])-set(w.board_item_paths()) or any(w.vault.is_locked(name) for name in source['positions']):return False
        self.cancel();self.board.cancel_connection();self.board.regions.clear();self.board.quick_preview.hide();self.board.show_palette(None)
        self.source=source;self.target=target;self.identity=w.active_board;self.box=bounds(source)
        self.content_counts=(len(self.board.cards),len(self.board.edges),len(target.get('regions',[])))
        self.anchor=self.board.mapToScene(self.board.viewport().rect().center());self.position=None
        self.obstacles=[card.mapRectToScene(card.rect()) for card in self.board.cards.values()]
        for pipe in [*self.board.edges,*self.board.junctions.items.values()]:
            path=pipe.path()
            for i in range(1,path.elementCount()):
                a,b=path.elementAt(i-1),path.elementAt(i)
                self.obstacles.append(QRectF(QPointF(a.x,a.y),QPointF(b.x,b.y)).normalized().adjusted(-6,-6,6,6))
            if pipe.label:self.obstacles.append(pipe.label_rect())
            if pipe.note:self.obstacles.append(pipe.note_rect())
        self.obstacles.extend(QRectF(*r['rect']) for r in target.get('regions',[]))
        self.occupied=OccupiedIndex(self.obstacles)
        center=self.anchor;candidates=[center]
        for obstacle in self.obstacles:
            candidates.extend([QPointF(obstacle.left()-SUGGESTION_GAP-self.box.width()/2,center.y()),QPointF(obstacle.right()+SUGGESTION_GAP+self.box.width()/2,center.y()),QPointF(center.x(),obstacle.top()-SUGGESTION_GAP-self.box.height()/2),QPointF(center.x(),obstacle.bottom()+SUGGESTION_GAP+self.box.height()/2)])
        outer=self.occupied.root[0]
        fallback=[QPointF(outer.right()+SUGGESTION_GAP+self.box.width()/2,center.y()),QPointF(outer.left()-SUGGESTION_GAP-self.box.width()/2,center.y()),QPointF(center.x(),outer.top()-SUGGESTION_GAP-self.box.height()/2),QPointF(center.x(),outer.bottom()+SUGGESTION_GAP+self.box.height()/2)]
        near=sorted(candidates,key=lambda p:(p-center).manhattanLength())[:256]
        for candidate in sorted(near+fallback,key=lambda p:(p-center).manhattanLength()):
            self.anchor=candidate
            if self.is_free(self.footprint()):break
        self.board.setFocus();self.refresh();self.timer.start()
        w.statusBar().showMessage('Đặt bảng · Di chuột chọn vị trí · Cuộn để di chuyển / thu phóng · Giữ chuột giữa để kéo · Esc hủy')
        return True
    def footprint(self):
        rect=QRectF(self.box);rect.moveCenter(self.anchor);return rect
    def is_free(self,rect):
        padded=rect.adjusted(-PADDING,-PADDING,PADDING,PADDING)
        return not self.occupied.intersects(padded)
    def refresh(self):
        if not self.source:return
        w=self.board.window
        desk=getattr(w,'desk',None)
        if w.active_board!=self.identity or self.board.view_only or w.boards.get(w.active_board) is not self.target or (desk and desk.area.isVisible()):self.cancel();return
        if self.content_counts!=(len(self.board.cards),len(self.board.edges),len(self.target.get('regions',[]))):self.cancel();return
        if self.position is not None:self.anchor=self.board.mapToScene(self.position)
        self.rect=self.footprint();self.valid=self.is_free(self.rect)
        if not self.board.sceneRect().contains(self.rect):
            center=self.board.mapToScene(self.board.viewport().rect().center())
            self.board.setSceneRect(self.board.sceneRect().united(self.rect.adjusted(-1000,-1000,1000,1000)));self.board.centerOn(center)
        self.overlay.setGeometry(self.board.viewport().rect());self.overlay.show();self.overlay.raise_();self.overlay.update()
    def place(self):
        if not self.source:return False
        self.refresh()
        if not self.source or not self.valid:return False
        w=self.board.window;data=w.boards.get(w.active_board)
        if not w.save_layout():return False
        self.board.history.commit();before=deepcopy(data)
        try:
            updated=merged(data,self.source,self.rect.topLeft()-self.box.topLeft())
            w.boards.validate(updated);data.clear();data.update(updated);w.boards.save()
        except Exception as error:
            data.clear();data.update(before);QMessageBox.warning(w,'Chưa chèn được bảng',str(error));return False
        from app import Card
        for name in self.source['positions']:
            card=Card(self.board,name,data['positions'][name]);self.board.cards[name]=card;self.board.scene().addItem(card)
        title=self.source['name'];self.cancel();w.refresh_links()
        for doc in w.documents.values():doc.refresh_relations()
        self.board.history.commit();w.statusBar().showMessage('Đã chèn '+title+' · Ctrl+Z để hoàn tác');return True
    def eventFilter(self,obj,event):
        kind=event.type()
        if kind==QEvent.Type.ContextMenu and (self.source or self.suppress_right):return True
        if kind==QEvent.Type.MouseButtonRelease and self.swallow_release:self.swallow_release=False;return True
        if not self.source:
            if kind==QEvent.Type.MouseButtonPress:self.suppress_right=False
            return False
        if kind==QEvent.Type.KeyPress:
            if event.key()==Qt.Key.Key_Escape:self.cancel();return True
            if event.key() in (Qt.Key.Key_Z,Qt.Key.Key_Y) and event.modifiers()&Qt.KeyboardModifier.ControlModifier:self.cancel();return True
        if obj is not self.board.viewport():return False
        if kind==QEvent.Type.MouseButtonPress:
            self.suppress_right=False
            if event.button()==Qt.MouseButton.RightButton:self.cancel();self.suppress_right=True;self.swallow_release=True;return True
            if event.button()==Qt.MouseButton.MiddleButton:self.pan=event.position().toPoint();return True
            if event.button()==Qt.MouseButton.LeftButton:
                self.position=event.position().toPoint();self.refresh();self.place();self.swallow_release=True;return True
        if kind==QEvent.Type.MouseMove:
            point=event.position().toPoint()
            if self.pan is not None:
                delta=point-self.pan;self.pan=point
                for bar,d in ((self.board.horizontalScrollBar(),delta.x()),(self.board.verticalScrollBar(),delta.y())):bar.setValue(bar.value()-d)
            self.position=point;self.refresh();return True
        if kind==QEvent.Type.MouseButtonRelease:self.pan=None;return True
        if kind==QEvent.Type.MouseButtonDblClick:return True
        return False
