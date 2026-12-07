"""Keep pipe junctions on an exposed part of their route, clear of note ports."""
import math
from PyQt6.QtCore import QPointF,QRectF
from card_visuals import Pipe


class JunctionPlacement:
    # Junction radius 10 + the largest note-port radius 12 + a small gap.
    clearance=24

    def __init__(self,board):
        self.board=board;self.positions={};self.card_rects={};self.cells={}

    def cell_keys(self,rect):
        for x in range(math.floor(rect.left()/512),math.floor(rect.right()/512)+1):
            for y in range(math.floor(rect.top()/512),math.floor(rect.bottom()/512)+1):yield x,y

    def update_card(self,name):
        previous=self.card_rects.pop(name,None)
        if previous is not None:
            for key in self.cell_keys(previous):
                names=self.cells[key];names.discard(name)
                if not names:del self.cells[key]
        card=self.board.cards.get(name)
        if card is not None:
            rect=card.mapRectToScene(card.rect());self.card_rects[name]=rect
            for key in self.cell_keys(rect):self.cells.setdefault(key,set()).add(name)

    def refresh(self,dirty_notes=None):
        if dirty_notes is None:
            self.positions.clear();self.card_rects.clear();self.cells.clear()
            for name in self.board.cards:self.update_card(name)
            return set()
        affected=set()
        for name in dirty_notes:
            previous=self.card_rects.get(name);card=self.board.cards.get(name)
            current=card.mapRectToScene(card.rect()) if card is not None else None
            for rect in (previous,current):
                if rect is None:continue
                for item in self.board.scene().items(rect.adjusted(-self.clearance,-self.clearance,self.clearance,self.clearance)):
                    if isinstance(item,Pipe):affected.add(item)
            self.update_card(name)
        for item in affected:self.positions.pop(item,None)
        return affected

    def locate(self,item):
        path=item.path();cached=self.positions.get(item)
        if cached is not None and cached[0]==path:return cached[1:]
        length=path.length();middle=length/2
        polygons=path.toSubpathPolygons();nearby=set()
        # A card-only grid avoids querying/reindexing every pipe while markers
        # are being inserted into the scene during a full graph redraw.
        for polygon in polygons:
            for a,b in zip(polygon,list(polygon)[1:]):
                corridor=QRectF(a,b).normalized().adjusted(-self.clearance,-self.clearance,self.clearance,self.clearance)
                for key in self.cell_keys(corridor):nearby.update(self.cells.get(key,()))
        rects=[self.card_rects[name].adjusted(-self.clearance,-self.clearance,self.clearance,self.clearance)
               for name in nearby if self.board.cards[name].isVisible()]
        blocked=[];offset=0.
        for polygon in polygons:
            for a,b in zip(polygon,list(polygon)[1:]):
                dx,dy=b.x()-a.x(),b.y()-a.y();span=math.hypot(dx,dy)
                if not span:continue
                for rect in rects:
                    low,high=0.,1.
                    for origin,delta,start,end in ((a.x(),dx,rect.left(),rect.right()),(a.y(),dy,rect.top(),rect.bottom())):
                        if abs(delta)<1e-9:
                            if not start<=origin<=end:high=-1;break
                        else:
                            first,last=sorted(((start-origin)/delta,(end-origin)/delta))
                            low=max(low,first);high=min(high,last)
                    if high>=low:blocked.append((offset+low*span,offset+high*span))
                offset+=span
        # Search the free intervals by distance along the pipe to its midpoint.
        free=[];start=0.
        for low,high in sorted(blocked):
            if low>start:free.append((start,low))
            start=max(start,high)
        if start<length:free.append((start,length))
        candidates=[max(low+.01,min(high-.01,middle)) for low,high in free if high-low>.02]
        available=bool(candidates)
        distance=min(candidates,key=lambda value:(abs(value-middle),value)) if available else middle
        point=path.pointAtPercent(path.percentAtLength(distance)) if length else QPointF(path.currentPosition())
        self.positions[item]=(path,point,available)
        return point,available
