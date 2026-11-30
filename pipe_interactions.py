"""Screen-space picking shared by every pipe geometry and branch."""
import math
from PyQt6 import sip
from PyQt6.QtCore import QPointF,QRect

def distance_to_pipe(board,item,position):
    point=QPointF(position);best=float('inf')
    for polygon in item.path().toSubpathPolygons(board.viewportTransform()):
        for a,b in zip(polygon,list(polygon)[1:]):
            dx,dy=b.x()-a.x(),b.y()-a.y();length=dx*dx+dy*dy
            t=max(0,min(1,((point.x()-a.x())*dx+(point.y()-a.y())*dy)/length)) if length else 0
            best=min(best,math.hypot(point.x()-a.x()-t*dx,point.y()-a.y()-t*dy))
    return best

def nearest_pipe(board,position,radius=10):
    candidates=[];scene=board.mapToScene(position)
    from card_visuals import Pipe
    query=board.mapToScene(QRect(position.x()-radius,position.y()-radius,2*radius+1,2*radius+1)).boundingRect()
    for item in board.scene().items(query):
        if not isinstance(item,Pipe) or item.data(0) is None:continue
        if sip.isdeleted(item) or not item.isVisible():continue
        distance=distance_to_pipe(board,item,position)
        if (item.label and item.label_rect().contains(scene)) or (item.note and item.note_rect().contains(scene)):distance=0
        if distance<=radius:candidates.append((distance,item.path().length(),item))
    return min(candidates,key=lambda value:(value[0],value[1]))[2] if candidates else None
