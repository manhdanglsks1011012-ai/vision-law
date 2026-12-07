"""Clickable pipe junctions and separately stored branch relations."""
import uuid,copy
from PyQt6 import sip
from PyQt6.QtCore import Qt,QTimer,QPointF
from PyQt6.QtGui import QPainter,QPen,QColor
from PyQt6.QtWidgets import QGraphicsEllipseItem,QDialog,QVBoxLayout,QLabel,QCheckBox,QLineEdit,QPushButton,QMenu,QMessageBox,QDialogButtonBox,QApplication,QDoubleSpinBox,QSizePolicy
from card_visuals import Pipe,orthogonal_path,style_for,stack_pipes_by_length
from branch_routing import branch_path
from branch_graph import note_endpoint,edge_endpoint,branch_endpoint,endpoint_notes,describe,prune

class Junction(QGraphicsEllipseItem):
    def __init__(self,parent,endpoint,color):
        super().__init__(-10,-10,20,20);self.owner=parent;self.endpoint=endpoint;self.color=QColor(color);self.setZValue(5);self.setAcceptedMouseButtons(Qt.MouseButton.NoButton)
    def paint(self,painter,option,widget=None):
        painter.setRenderHint(QPainter.RenderHint.Antialiasing);painter.setBrush(QColor('#211e29'));painter.setPen(QPen(self.color,1.5));painter.drawEllipse(self.rect());painter.drawLine(QPointF(-4,0),QPointF(4,0));painter.drawLine(QPointF(0,-4),QPointF(0,4))

class BranchPipe(Pipe):
    def hoverEnterEvent(self,event):self.board.junctions.highlight(self.branch_id)
    def hoverLeaveEvent(self,event):self.board.junctions.highlight(None)
    def mousePressEvent(self,event):event.accept()

class PipeJunctions:
    def __init__(self,board):
        self.board=board;self.markers=[];self.marker_map={};self.items={};self.edge_items={};self.pending=None;self.armed=False;self.rewire=None;self.start=None
        from junction_placement import JunctionPlacement
        self.placement=JunctionPlacement(board)
        self.click_id=None;self.click_count=0;self.click_position=None
        self.click_timer=QTimer(board);self.click_timer.setSingleShot(True);self.click_timer.timeout.connect(self.finish_click)
        self.timer=QTimer(board);self.timer.setSingleShot(True);self.timer.setInterval(1000);self.timer.setTimerType(Qt.TimerType.PreciseTimer);self.timer.timeout.connect(self.arm)
    def data(self):return self.board.window.boards.get(self.board.window.active_board)
    def point(self,endpoint):
        if endpoint['kind']=='note':
            card=self.board.cards.get(endpoint['note']);return card.mapToScene(card.PORTS[endpoint['port']]) if card else None
        item=self.items.get(endpoint['id']) if endpoint['kind']=='branch' else self.edge_items.get(tuple(endpoint['edge']))
        if item is None or sip.isdeleted(item):return None
        return self.placement.locate(item)[0]
    def endpoint_visible(self,endpoint):
        if endpoint['kind']=='note':item=self.board.cards.get(endpoint['note'])
        elif endpoint['kind']=='edge':item=self.edge_items.get(tuple(endpoint['edge']))
        else:item=self.items.get(endpoint['id'])
        return item is not None and not sip.isdeleted(item) and item.isVisible()
    def refresh(self,dirty_pairs=None,dirty_notes=None):
        self.board._flow_revision=getattr(self.board,'_flow_revision',0)+1
        from collections import deque
        if dirty_pairs is None:self.edge_items={tuple(item.data(0)):item for item in self.board.edges}
        if not self.board.window.active_board:return
        displaced=self.placement.refresh(dirty_notes if dirty_pairs is not None else None)
        if dirty_pairs is not None:
            dirty_pairs=set(dirty_pairs)|{tuple(item.data(0)) for item in displaced if not isinstance(item,BranchPipe)}
        all_links=self.data().get('branch_links',[])
        if dirty_pairs is None:
            self._branch_links={link['id']:link for link in all_links};self._note_branches={};self._edge_branches={};self._branch_children={};self._loop_branches=set()
            for link in all_links:
                identity=link['id']
                for endpoint in (link['source'],link['target']):
                    if endpoint['kind']=='note':self._note_branches.setdefault(endpoint['note'],set()).add(identity)
                    elif endpoint['kind']=='edge':self._edge_branches.setdefault(tuple(endpoint['edge']),set()).add(identity)
                    else:self._branch_children.setdefault(endpoint['id'],set()).add(identity)
                if link['source'].get('port') and link['source'].get('port')==link['target'].get('port'):self._loop_branches.add(identity)
            links=all_links;old=self.items;self.items={}
        else:
            affected=set(self._loop_branches)|{item.branch_id for item in displaced if isinstance(item,BranchPipe)}
            for pair in dirty_pairs:affected.update(self._edge_branches.get(pair,()))
            for name in dirty_notes or ():affected.update(self._note_branches.get(name,()))
            queue=list(affected)
            while queue:
                for child in self._branch_children.get(queue.pop(),()):
                    if child not in affected:affected.add(child);queue.append(child)
            links=[self._branch_links[identity] for identity in affected];old={identity:self.items.pop(identity) for identity in affected if identity in self.items}
        lookup={link['id']:link for link in links};children={};indegree={}
        for link in links:
            dependencies={e['id'] for e in (link['source'],link['target']) if e['kind']=='branch' and e['id'] in lookup};indegree[link['id']]=len(dependencies)
            for dependency in dependencies:children.setdefault(dependency,[]).append(link['id'])
        ready=deque(identity for identity,count in indegree.items() if not count)
        while ready:
            identity=ready.popleft();link=lookup[identity];a,b=self.point(link['source']),self.point(link['target'])
            if a is not None and b is not None:
                target=link['target'];parent=self.edge_items.get(tuple(target['edge'])) if target['kind']=='edge' else self.items.get(target['id']) if target['kind']=='branch' else None
                color=parent.color.name() if parent else style_for(self.board.window,target['note'])['color'] if target['kind']=='note' else '#a88bfa'
                labels=[c['name'] for c in self.data().get('relation_categories',[]) if c['id'] in link.get('categories',[])];label=' · '.join(labels) or 'Chưa phân loại'
                path=branch_path(self.board,a,b,link['source'],target,link.get('route_gap',64))
                item=old.pop(identity,None)
                if item is None or sip.isdeleted(item):
                    item=BranchPipe(path,color,self.board,label,link.get('note',''),target.get('port'));self.board.scene().addItem(item)
                else:
                    item.prepareGeometryChange();item.setPath(path);item.color=QColor(color);item.label=label;item.note=link.get('note','');item.target_side=target.get('port');item.update()
                item.branch_id=identity;item.setData(0,('@branch',identity));item.setToolTip(label);self.items[identity]=item
                item.setVisible(self.endpoint_visible(link['source']) and self.endpoint_visible(link['target']) and not (self.rewire and self.rewire[0]==identity))
            for child in children.get(identity,[]):
                indegree[child]-=1
                if not indegree[child]:ready.append(child)
        for item in old.values():
            if not sip.isdeleted(item) and item.scene():item.scene().removeItem(item)
        roots=self.board.edges if dirty_pairs is None else [self.edge_items[pair] for pair in dirty_pairs if pair in self.edge_items]
        changed_branches=[self.items[identity] for identity in lookup if identity in self.items]
        stack_pipes_by_length(list(roots)+changed_branches)
        if dirty_pairs is None:self.marker_map={str(marker.endpoint):marker for marker in self.markers if not sip.isdeleted(marker)}
        marker_map=self.marker_map
        desired=[(item,edge_endpoint(item.data(0))) for item in roots]+[(self.items[identity],branch_endpoint(identity)) for identity in lookup if identity in self.items]
        valid=set();enabled=self.board.connections_enabled();self._ports_enabled=enabled
        for item,endpoint in desired:
            key=str(endpoint);valid.add(key);marker=marker_map.get(key)
            if marker is None:marker=Junction(item,endpoint,item.color);self.board.scene().addItem(marker);marker_map[key]=marker
            marker.owner=item;marker.color=QColor(item.color);point=self.point(endpoint)
            if point is not None and point!=marker.pos():marker.setPos(point)
            marker.setVisible(enabled and item.isVisible() and self.placement.locate(item)[1]);marker.setOpacity(item.opacity())
        if dirty_pairs is None:
            for key in list(marker_map):
                if key not in valid:
                    marker=marker_map.pop(key)
                    if marker.scene():marker.scene().removeItem(marker)
        if dirty_pairs is None:self.markers=list(marker_map.values())
    def sync_visibility(self):
        enabled=self.board.connections_enabled()
        if enabled==getattr(self,'_ports_enabled',None):return
        self._ports_enabled=enabled
        for marker in self.markers:
            if not sip.isdeleted(marker) and not sip.isdeleted(marker.owner):marker.setVisible(enabled and marker.owner.isVisible() and self.placement.locate(marker.owner)[1])
    def hit(self,point):
        if not self.board.connections_enabled():return None
        candidates=[]
        port=self.board.port_at(point)
        if port:
            card=self.board.cards[port[0]];pixel=self.board.mapFromScene(card.mapToScene(card.PORTS[port[1]]));delta=pixel-point
            candidates.append(((delta.x()**2+delta.y()**2)**.5,note_endpoint(*port)))
        from PyQt6.QtCore import QRect
        query=self.board.mapToScene(QRect(point.x()-12,point.y()-12,25,25)).boundingRect()
        for marker in self.board.scene().items(query):
            if not isinstance(marker,Junction) or sip.isdeleted(marker) or not marker.isVisible():continue
            delta=self.board.mapFromScene(marker.scenePos())-point;distance=(delta.x()**2+delta.y()**2)**.5
            if distance<=12:candidates.append((distance,marker.endpoint))
        return min(candidates,key=lambda value:value[0])[1] if candidates else None
    def attached(self,endpoint):return [(link['id'],field) for link in self.data().get('branch_links',[]) for field in ('source','target') if link[field]==endpoint]
    def arm(self):
        if self.pending:
            endpoint, self.pending = self.pending, None
            self.board.choose_rewire_at(endpoint, self.start)

    def begin_rewire(self, endpoint, identity, field):
        if not self.board.connections_enabled() or identity not in self.items:
            return
        self.pending = endpoint
        self.rewire = (identity, field)
        self.armed = True
        self.items[identity].hide()
        self.board.window.statusBar().showMessage('Chọn dấu + mới cho nhánh • Bấm nền hoặc Esc để hủy')

    def cancel(self):
        self.timer.stop();self.pending=None;self.rewire=None;self.armed=False;self.board.port_hold_ring.stop()
        from branch_graph import ordered_links
        window=self.board.window;data=self.data() if window.boards and window.active_board else {}
        for link in ordered_links(data):
            item=self.items.get(link['id'])
            if item is not None and not sip.isdeleted(item):item.setVisible(self.endpoint_visible(link['source']) and self.endpoint_visible(link['target']))
    def endpoints_locked(self, *endpoints):
        vault = self.board.window.vault
        if not vault or not vault.locked_folders:
            return False
        return any(vault.is_locked(name) for endpoint in endpoints
                   for name in endpoint_notes(self.data(), endpoint))

    def commit(self,source,target):
        if source==target:return
        previous = self._branch_links.get(self.rewire[0]) if self.rewire else None
        if self.endpoints_locked(source, target) or (
            previous and self.endpoints_locked(previous['source'], previous['target'])
        ):
            self.board.cancel_connection()
            return
        data=self.data();before=copy.deepcopy(data.get('branch_links',[]));self.board.history.commit()
        if self.rewire:
            identity,field=self.rewire;next(link for link in data['branch_links'] if link['id']==identity)[field]=copy.deepcopy(target)
        else:
            if any(link['source']==source and link['target']==target for link in before):self.board.cancel_connection();return
            data.setdefault('branch_links',[]).append({'id':uuid.uuid4().hex,'source':copy.deepcopy(source),'target':copy.deepcopy(target),'categories':[],'note':''})
        try:self.board.window.boards.save()
        except Exception as error:data['branch_links']=before;QMessageBox.warning(self.board,'Không nối được nhánh',str(error));return
        self.board.cancel_connection();self.board.redraw_edges();self.board.history.commit()
    def note_source(self):
        if self.board.connecting:
            return note_endpoint(self.board.connecting,self.board.source_port)
        if self.board.rewiring:
            pair,field=self.board.rewiring
            forward=self.board.cards[pair[1]].x()>=self.board.cards[pair[0]].x()
            defaults={'source':'right' if forward else 'left','target':'left' if forward else 'right'}
            ports=self.data().get('ports',{}).get('\n'.join(pair),defaults)
            return note_endpoint(pair[0] if field=='source' else pair[1],ports.get(field,defaults[field]))
        return None
    def press(self,event):
        if event.button()!=Qt.MouseButton.LeftButton:return False
        if not self.board.connections_enabled():
            item=self.board.itemAt(event.position().toPoint())
            if not self.board.view_only and isinstance(item,BranchPipe):
                self.register_click(item.branch_id,event.position().toPoint());event.accept();return True
            return False
        hit=self.hit(event.position().toPoint())
        if self.pending:
            if hit and hit!=self.pending:self.commit(self.pending,hit)
            elif not hit:self.board.cancel_connection()
            event.accept();return True
        branch_note=bool(hit and hit['kind']=='note' and self.attached(hit) and not self.board.connecting and not self.board.rewiring and not self.board.attached_ports((hit['note'],hit['port'])))
        if hit and (hit['kind']!='note' or branch_note):
            if self.note_source():self.commit(self.note_source(),hit)
            else:
                self.pending=hit;self.start=event.position().toPoint();self.armed=not bool(self.attached(hit));self.board.quick_preview.hide()
                if not self.armed:self.timer.start();self.board.port_hold_ring.start(hit,self.timer.interval())
                self.board.window.statusBar().showMessage('Chọn dấu + đích để nối nhánh • Giữ 1 giây để chọn nhánh cần chuyển • Esc hủy')
            event.accept();return True
        item=self.board.itemAt(event.position().toPoint())
        if isinstance(item,BranchPipe):self.register_click(item.branch_id,event.position().toPoint());event.accept();return True
        return False
    def move(self,event):
        if not self.pending:return False
        hit=self.hit(event.position().toPoint())
        if not self.armed and (event.position().toPoint()-self.start).manhattanLength()>QApplication.startDragDistance() and hit!=self.pending:
            self.click_timer.stop();self.timer.stop();self.board.port_hold_ring.stop();self.rewire=self.attached(self.pending)[0];self.armed=True
            if self.rewire[0] in self.items:self.items[self.rewire[0]].hide()
        self.update_preview(event.position().toPoint())
        event.accept();return True
    def update_preview(self,position):
        self.board.edge_autopan.update(position)
        if self.armed:
            a=self.point(self.pending)
            cursor=self.board.mapToScene(position)
            hit=self.hit(position)
            snapped=self.point(hit) if hit else None
            if snapped is not None:cursor=snapped
            if self.rewire:
                identity,field=self.rewire;link=next(link for link in self.data()['branch_links'] if link['id']==identity)
                a=self.point(link['target'] if field=='source' else link['source'])
                if a is not None:
                    start,end=(cursor,a) if field=='source' else (a,cursor)
                    source,target=(hit,link['target']) if field=='source' else (link['source'],hit)
                    self.board.draw_connection_preview(start,end,path=branch_path(self.board,start,end,source,target,link.get('route_gap',64)))
            elif a is not None:self.board.draw_connection_preview(a,cursor,path=branch_path(self.board,a,cursor,self.pending,hit))
    def release(self,event):
        if event.button()!=Qt.MouseButton.LeftButton:return False
        hit=self.hit(event.position().toPoint())
        if self.pending:
            self.timer.stop()
            if not self.armed:
                self.armed=True;self.board.port_hold_ring.stop()
                if self.pending['kind']=='note':
                    source=self.pending;self.pending=None;self.board.start_connection((source['note'],source['port']));event.accept();return True
            if hit and hit!=self.pending:self.commit(self.pending,hit)
            event.accept();return True
        if hit and hit['kind']!='note' and self.note_source():self.commit(self.note_source(),hit);event.accept();return True
        return False
    def register_click(self,identity,position):
        if self.board.view_only:return
        near=self.click_position is not None and (position-self.click_position).manhattanLength()<=QApplication.startDragDistance()*2
        self.click_count=self.click_count+1 if self.click_timer.isActive() and self.click_id==identity and near else 1
        self.click_id=identity;self.click_position=position
        if self.click_count>=3 and self.board.window.prefs.get('triple_click_unlink',True):
            self.click_timer.stop();self.click_id=None;self.remove(identity)
        else:self.click_timer.start(QApplication.doubleClickInterval())
    def finish_click(self):
        identity=self.click_id;self.click_id=None;self.click_count=0
        if any(link['id']==identity for link in self.data().get('branch_links',[])):self.edit(identity)
    def remove(self,identity):
        link = self._branch_links.get(identity)
        if self.board.view_only or not link or self.endpoints_locked(link['source'], link['target']):return
        self.board.history.commit();self.board.cancel_connection()
        self.data()['branch_links']=[link for link in self.data().get('branch_links',[]) if link['id']!=identity]
        prune(self.data());self.board.window.boards.save();self.board.redraw_edges();self.board.history.commit()

    def highlight(self,identity):
        if identity is None:self.board.set_hover_connection(None);return
        if not self.board.link_hover_enabled():self.board.set_hover_connection(None);return
        if getattr(self.board,'_branch_hover',False) and getattr(self.board,'_branch_identity',None)==identity:return
        link=next((link for link in self.data().get('branch_links',[]) if link['id']==identity),None)
        if not link:return
        names=endpoint_notes(self.data(),link['source'])|endpoint_notes(self.data(),link['target'])
        self.board.set_hover_connection(None,force=True)
        if not self.board.overview.active:
            from app import Card
            for item in self.board.scene().items(self.board.mapToScene(self.board.viewport().rect()).boundingRect()):
                owner=getattr(item,'owner',item)
                opacity=1 if isinstance(item,Card) and item.name in names or isinstance(owner,BranchPipe) and owner.branch_id==identity else .25
                if isinstance(item,Card) or isinstance(owner,Pipe):
                    if opacity!=1:item.setOpacity(opacity);self.board._hover_modified.add(item)
        self.board._branch_hover=True;self.board._branch_names=names;self.board._branch_identity=identity;self.board.viewport().update()
        self.board.power_flow.sync()
    def edit(self,identity):
        link = self._branch_links.get(identity)
        if self.board.view_only or not link or self.endpoints_locked(link['source'], link['target']):return
        link=next((link for link in self.data().get('branch_links',[]) if link['id']==identity),None)
        if not link:return
        dialog=QDialog(self.board);dialog.setWindowTitle('Phân loại nhánh liên kết');layout=QVBoxLayout(dialog);title=QLabel(describe(self.data(),link['source'])+' → '+describe(self.data(),link['target']));title.setObjectName('connectionEndpoints');title.setTextFormat(Qt.TextFormat.PlainText);title.setWordWrap(True);title.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred);layout.addWidget(title);fields={}
        dialog.setMaximumWidth(min(620,dialog.screen().availableGeometry().width()-40));dialog.resize(min(520,dialog.maximumWidth()),300)
        for category in self.data().get('relation_categories',[]):
            field=QCheckBox(category['name']);field.setChecked(category['id'] in link.get('categories',[]));fields[category['id']]=field;layout.addWidget(field)
        note=QLineEdit(link.get('note',''));note.setPlaceholderText('Ghi chú riêng cho nhánh…');layout.addWidget(note)
        route_gap=QDoubleSpinBox();route_gap.setObjectName('routeGap');route_gap.setAccessibleName('Khoảng vòng ra ngoài');route_gap.setToolTip('Khoảng vòng ra ngoài của ống U/C; tăng để đẩy xa, giảm để thu gần.');route_gap.setRange(16,10000);route_gap.setDecimals(0);route_gap.setSuffix(' đơn vị');route_gap.setSingleStep(16);route_gap.setValue(link.get('route_gap',64));layout.addWidget(route_gap)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Save|QDialogButtonBox.StandardButton.Cancel);buttons.accepted.connect(dialog.accept);buttons.rejected.connect(dialog.reject);layout.addWidget(buttons)
        if dialog.exec()==QDialog.DialogCode.Accepted:
            self.board.history.commit();link['categories']=[key for key,field in fields.items() if field.isChecked()];link['note']=note.text();link['route_gap']=route_gap.value();self.board.window.boards.save();self.board.redraw_edges();self.board.history.commit()
    def menu(self,item,position):
        if self.board.view_only:return
        menu=QMenu(self.board)
        if not self.board.view_only:
            menu.addAction('Phân loại nhánh…',lambda:self.edit(item.branch_id))
            menu.addAction('Xóa nhánh liên kết',lambda:self.remove(item.branch_id))
        menu.exec(position)
