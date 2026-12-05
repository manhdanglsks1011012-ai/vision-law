"""Visibility-driven pipe animation; pause when its movement cannot be seen."""
from PyQt6.QtCore import QObject,QEvent
from PyQt6.QtWidgets import QApplication
from PyQt6 import sip

class PowerFlow(QObject):
    def __init__(self,board):
        super().__init__(board);self.board=board;self.cached=set()
        board.installEventFilter(self);board.window.installEventFilter(self)
        QApplication.instance().applicationStateChanged.connect(self.sync)
    def target(self):
        b=self.board
        item=b.junctions.items.get(getattr(b,'_branch_identity',None)) if getattr(b,'_branch_hover',False) else b._edge_map.get(b.hovered_connection)
        return item if item is not None and not sip.isdeleted(item) and item.isVisible() else None
    def allowed(self):
        b=self.board
        return (b.isVisible() and b.window.isActiveWindow() and not b.window.isMinimized()
                and not (hasattr(b.window,'desk') and b.window.desk.area.isVisible())
                and not getattr(b.overview,'active',False) and b.transform().m11()>=.30
                and bool(b.edges or b.junctions.items))
    def sync(self,*_):
        if self.board.flow_timer.interval()!=40:self.board.flow_timer.setInterval(40)
        if self.allowed():
            if not self.board.flow_timer.isActive():self.board.flow_timer.start()
        else:self.board.flow_timer.stop()
    def visible_pipes(self):
        from card_visuals import Pipe
        b=self.board;rect=b.mapToScene(b.viewport().rect()).boundingRect()
        key=(rect,getattr(b,'_flow_revision',0),len(b.edges),len(b.junctions.items))
        if getattr(self,'visible_key',None)!=key:
            self.visible_key=key
            self.visible_items=[item for item in b.scene().items(rect) if isinstance(item,Pipe) and item.isVisible()]
            self.cache_bodies(self.visible_items)
            self.strips=[]
            for item in self.visible_items:
                strips=[]
                from PyQt6.QtCore import QRectF
                for polygon in item.path().toSubpathPolygons():
                    for a,c in zip(polygon,list(polygon)[1:]):
                        strip=QRectF(a,c).normalized().adjusted(-7,-7,7,7).intersected(rect)
                        if not strip.isEmpty():strips.append(strip)
                self.strips.append((item,strips))
        return [(item,strips) for item,strips in self.strips if not sip.isdeleted(item) and item.isVisible()]
    def cache_bodies(self,items):
        # Bound additional raster memory to 16 MiB; never cache giant U/C boxes.
        budget=16*1024*1024;cached=set();scale=self.board.transform().m11()*self.board.devicePixelRatioF()
        for item in items:
            rect=item.boundingRect();cost=max(1,int((rect.width()*scale+4)*(rect.height()*scale+4)*4))
            if cost<=512*1024 and cost<=budget:
                if item.cacheMode()!=item.CacheMode.DeviceCoordinateCache:item.setCacheMode(item.CacheMode.DeviceCoordinateCache)
                budget-=cost;cached.add(item)
        for item in self.cached-cached:
            if not sip.isdeleted(item):item.setCacheMode(item.CacheMode.NoCache)
        self.cached=cached
    def eventFilter(self,obj,event):
        if event.type() in (QEvent.Type.Hide,QEvent.Type.WindowDeactivate):self.board.flow_timer.stop()
        elif event.type() in (QEvent.Type.Show,QEvent.Type.WindowActivate,QEvent.Type.WindowStateChange):self.sync()
        return False
