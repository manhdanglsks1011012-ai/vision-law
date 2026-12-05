"""Orthogonal branch paths respect actual note ports, including aligned endpoints."""
from PyQt6.QtCore import QPointF
from PyQt6.QtGui import QPainterPath

DIRECTIONS={'left':(-1,0),'right':(1,0),'top':(0,-1),'bottom':(0,1)}

def frame_straight(board,a,b,source,target):
    """Slide edge anchors within the shared span of facing card frames."""
    def rect(endpoint):
        if not endpoint or endpoint.get('kind')!='note':return None
        card=board.cards.get(endpoint['note'])
        return card.mapRectToScene(card.rect()) if card else None
    ra,rb=rect(source),rect(target)
    if ra is not None and rb is None:
        result=frame_straight(board,b,a,target,source)
        return result.toReversed() if result is not None else None
    if rb is None:return None
    sa=source.get('port') if source else None;sb=target.get('port')
    if ra is None:
        if not source or source.get('kind') not in ('edge','branch'):return None
        if sb in ('left','right') and rb.top()<a.y()<rb.bottom() and ((sb=='left' and a.x()<rb.left()) or (sb=='right' and a.x()>rb.right())):
            b=QPointF(rb.left() if sb=='left' else rb.right(),a.y())
        elif sb in ('top','bottom') and rb.left()<a.x()<rb.right() and ((sb=='top' and a.y()<rb.top()) or (sb=='bottom' and a.y()>rb.bottom())):
            b=QPointF(a.x(),rb.top() if sb=='top' else rb.bottom())
        else:return None
    elif (sa,sb) in (('right','left'),('left','right')):
        if not (rb.left()>ra.right() if sa=='right' else ra.left()>rb.right()):return None
        low,high=max(ra.top(),rb.top()),min(ra.bottom(),rb.bottom())
        if high-low<=.001:return None
        y=max(low,min(high,(a.y()+b.y())/2))
        a=QPointF(ra.right() if sa=='right' else ra.left(),y);b=QPointF(rb.left() if sb=='left' else rb.right(),y)
    elif (sa,sb) in (('bottom','top'),('top','bottom')):
        if not (rb.top()>ra.bottom() if sa=='bottom' else ra.top()>rb.bottom()):return None
        low,high=max(ra.left(),rb.left()),min(ra.right(),rb.right())
        if high-low<=.001:return None
        x=max(low,min(high,(a.x()+b.x())/2))
        a=QPointF(x,ra.bottom() if sa=='bottom' else ra.top());b=QPointF(x,rb.top() if sb=='top' else rb.bottom())
    else:return None
    path=QPainterPath(a);path.lineTo(b);return path

def note_path(board,a,b,source_name,target_name,source_side,target_side,gap=64,align_frames=True):
    source={'kind':'note','note':source_name,'port':source_side}
    target={'kind':'note','note':target_name,'port':target_side}
    return branch_path(board,a,b,source,target,gap,align_frames)

def branch_path(board,a,b,source,target,gap=64,align_frames=True):
    def side(endpoint):return endpoint.get('port') if endpoint and endpoint.get('kind')=='note' else None
    first,last=side(source),side(target)
    if first and first==last:return board.pipe_path(a,b,first,last,gap)
    if align_frames:
        straight=frame_straight(board,a,b,source,target)
        if straight is not None:return straight
    def clean(points):
        result=[]
        for p in points:
            if not result or (p-result[-1]).manhattanLength()>.001:result.append(p)
        return result
    def valid(points):
        if len(points)<2:return True
        for delta,direction in ((points[1]-points[0],first),(points[-2]-points[-1],last)):
            if direction:
                x,y=DIRECTIONS[direction]
                if delta.x()*x+delta.y()*y<=.001 or abs(delta.x()*y-delta.y()*x)>.001:return False
        # Do not cut through either endpoint card on the way to its port.
        for endpoint in (source,target):
            if not endpoint or endpoint.get('kind')!='note':continue
            card=board.cards.get(endpoint['note'])
            if card is None:continue
            rect=card.mapRectToScene(card.rect())
            for p,q in zip(points,points[1:]):
                if abs(p.x()-q.x())<.001:
                    if rect.left()+.001<p.x()<rect.right()-.001 and min(max(p.y(),q.y()),rect.bottom())-max(min(p.y(),q.y()),rect.top())>.001:return False
                elif rect.top()+.001<p.y()<rect.bottom()-.001 and min(max(p.x(),q.x()),rect.right())-max(min(p.x(),q.x()),rect.left())>.001:return False
        return True
    def path(points):
        points=clean(points);result=QPainterPath(points[0])
        for p in points[1:]:result.lineTo(p)
        return result
    # Geometry and port direction, never tier/color, determine the route.
    candidates=([[a,b]] if abs(a.x()-b.x())<.001 or abs(a.y()-b.y())<.001 else [])
    x=(a.x()+b.x())/2;y=(a.y()+b.y())/2
    candidates.extend([[a,QPointF(x,a.y()),QPointF(x,b.y()),b],
                       [a,QPointF(a.x(),y),QPointF(b.x(),y),b]])
    # A side port may require an outside rail even when endpoints share x/y.
    # Keep three real segments instead of running down the card's border.
    for rail in (min(a.x(),b.x())-gap,max(a.x(),b.x())+gap):
        candidates.append([a,QPointF(rail,a.y()),QPointF(rail,b.y()),b])
    for rail in (min(a.y(),b.y())-gap,max(a.y(),b.y())+gap):
        candidates.append([a,QPointF(a.x(),rail),QPointF(b.x(),rail),b])
    # Perpendicular note ports require L; a three-segment Z cannot respect both.
    candidates.extend([[a,QPointF(a.x(),b.y()),b],[a,QPointF(b.x(),a.y()),b]])
    for points in candidates:
        points=clean(points)
        if valid(points):return path(points)
    if first and not last:return branch_path(board,b,a,target,source,gap).toReversed()
    if last and not first:
        x,y=DIRECTIONS[last];stub=b+QPointF(x*gap,y*gap)
        corner=QPointF(stub.x(),a.y()) if x else QPointF(a.x(),stub.y())
        points=[a,corner,stub,b]
        if valid(clean(points)):return path(points)
        card=board.cards.get(target['note'])
        if card is not None:
            rect=card.mapRectToScene(card.rect());detours=[]
            if x:
                for rail in (min(a.y(),rect.top())-gap,max(a.y(),rect.bottom())+gap):detours.append([a,QPointF(a.x(),rail),QPointF(stub.x(),rail),stub,b])
            else:
                for rail in (min(a.x(),rect.left())-gap,max(a.x(),rect.right())+gap):detours.append([a,QPointF(rail,a.y()),QPointF(rail,stub.y()),stub,b])
            choices=[clean(p) for p in detours if valid(clean(p))]
            if choices:return path(min(choices,key=lambda p:sum((q-r).manhattanLength() for q,r in zip(p,p[1:]))))
        return path(points)
    if first and last:
        sx,sy=DIRECTIONS[first];tx,ty=DIRECTIONS[last]
        start=a+QPointF(sx*gap,sy*gap);end=b+QPointF(tx*gap,ty*gap)
        middle=board.pipe_path(start,end,first,last,gap)
        result=QPainterPath(a);result.lineTo(start)
        for i in range(1,middle.elementCount()):
            p=middle.elementAt(i);result.lineTo(QPointF(p.x,p.y))
        result.lineTo(b);return result
    return board.pipe_path(a,b,'right',None,gap)
