"""Cached segment geometry; generate only arrows visible in the viewport."""
import math
from PyQt6.QtCore import QPointF,QLineF

def arrow_lines(item,step,phase,visible):
    segments=getattr(item,'_arrow_segments',None)
    if segments is None:
        segments=[];offset=0.
        for polygon in item.path().toSubpathPolygons():
            for a,b in zip(polygon,list(polygon)[1:]):
                length=math.hypot(b.x()-a.x(),b.y()-a.y())
                if length:
                    segments.append((a.x(),a.y(),(b.x()-a.x())/length,(b.y()-a.y())/length,length,offset));offset+=length
        item._arrow_segments=segments
    lines=[];phase=phase%step;c=math.cos(.65);s=math.sin(.65)
    for x,y,ux,uy,length,offset in segments:
        low,high=0.,length
        if visible is not None:
            for origin,direction,start,end in ((x,ux,visible.left(),visible.right()),(y,uy,visible.top(),visible.bottom())):
                if abs(direction)<1e-9:
                    if not start<=origin<=end:high=-1;break
                else:
                    a,b=sorted(((start-origin)/direction,(end-origin)/direction));low=max(low,a);high=min(high,b)
        if high<low:continue
        first=max(0,math.ceil((offset+low-phase)/step));last=math.floor((offset+high-phase)/step)
        for index in range(first,last+1):
            distance=phase+index*step-offset;point=QPointF(x+ux*distance,y+uy*distance)
            for sign in (-1,1):lines.append(QLineF(point,QPointF(point.x()-5*(ux*c-sign*uy*s),point.y()-5*(uy*c+sign*ux*s))))
    return lines
