"""Batched overview rendering; scene items remain indexed and interactive."""
from PyQt6.QtGui import QPen,QColor
from PyQt6.QtCore import QLineF,QPointF,Qt
import math
from PyQt6.QtWidgets import QGraphicsItem
from PyQt6 import sip
from card_visuals import COLORS, NOTE_CARD_WIDTH, BOARD_CARD_SIDE

class BoardOverview:
    def __init__(self,board):self.board=board;self.active=False;self.dirty=True;self.paths=None;self.counts=None
    def invalidate(self):self.dirty=True
    def sync(self):
        b=self.board;active=len(b.cards)>=120 and b.transform().m11()<.20
        counts=(len(b.cards),len(b.edges),len(b.junctions.items))
        if active!=self.active or counts!=self.counts:
            for item in list(b.cards.values())+b.edges+list(b.junctions.items.values()):
                if not sip.isdeleted(item):item.setFlag(QGraphicsItem.GraphicsItemFlag.ItemHasNoContents,active)
            self.active=active;self.counts=counts;self.dirty=True
        b.viewport().update()
    def build(self):
        b=self.board;data=b.window.boards.get(b.window.active_board);styles=data.get('styles',{});tiles={};long_lines={};size=2048
        def bucket(x,y):return tiles.setdefault((math.floor(x/size),math.floor(y/size)),({},{}))
        for name,card in b.cards.items():
            if not card.isVisible():continue
            color=COLORS[max(1,min(10,int(styles.get(name,{}).get('tier',1))))-1];rect=card.mapRectToScene(card.rect())
            bucket(rect.left(),rect.top())[0].setdefault(color,[]).append(rect)
        for edge in b.edges+list(b.junctions.items.values()):
            if not edge.isVisible():continue
            path=edge.path();color=edge.color.name()
            for index in range(1,path.elementCount()):
                a,c=path.elementAt(index-1),path.elementAt(index);horizontal=abs(a.y-c.y)<.001;vertical=abs(a.x-c.x)<.001
                low,high=sorted((a.x,c.x) if horizontal else (a.y,c.y));first,last=math.floor(low/size),math.floor(high/size)
                if not (horizontal or vertical) or last-first>64:
                    long_lines.setdefault(color,[]).append(QLineF(QPointF(a.x,a.y),QPointF(c.x,c.y)));continue
                for cell in range(first,last+1):
                    start,end=max(low,cell*size),min(high,(cell+1)*size)
                    if end-start<.001:continue
                    if horizontal:x,y=start,a.y;line=QLineF(start,a.y,end,a.y)
                    else:x,y=a.x,start;line=QLineF(a.x,start,a.x,end)
                    bucket(x,y)[1].setdefault(color,[]).append(line)
        self.paths = (tiles, long_lines)
        self.dirty = False

    def paint(self,painter,view=None):
        if not self.active or not self.board.window.active_board:return
        if self.dirty or self.paths is None:self.build()
        b=self.board;painter.save();painter.setRenderHint(painter.RenderHint.Antialiasing,False);hovered=b.hovered_connection
        if hovered or getattr(b,'_branch_hover',False):painter.setOpacity(.28)
        tiles,long_lines=self.paths
        if view is None:view=b.mapToScene(b.viewport().rect()).boundingRect()
        size=2048
        left,right=math.floor((view.left()-NOTE_CARD_WIDTH)/size),math.floor(view.right()/size);top,bottom=math.floor((view.top()-BOARD_CARD_SIDE)/size),math.floor(view.bottom()/size)
        if (right-left+1)*(bottom-top+1)<=max(1,len(tiles))*2:
            visible=[((x,y),tiles[(x,y)]) for x in range(left,right+1) for y in range(top,bottom+1) if (x,y) in tiles]
        else:visible=[((x,y),tile) for (x,y),tile in tiles.items() if left<=x<=right and top<=y<=bottom]
        # Thin strokes can disappear when a raster tile is resized. Paint
        # visible segments directly at screen scale, grouped by color.
        lines_by_color = {color: list(lines) for color, lines in long_lines.items()}
        rects_by_color = {}
        for _, (notes, pipes) in visible:
            for color, lines in pipes.items():
                lines_by_color.setdefault(color, []).extend(lines)
            for color, rects in notes.items():
                rects_by_color.setdefault(color, []).extend(rects)
        for color, lines in lines_by_color.items():
            pen = QPen(QColor(color), 1)
            pen.setCosmetic(True)
            painter.setPen(pen)
            painter.drawLines(lines)
        for color, rects in rects_by_color.items():
            pen = QPen(QColor(color), 1)
            pen.setCosmetic(True)
            painter.setPen(pen)
            painter.setBrush(QColor(color).darker(220))
            painter.drawRects(rects)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setOpacity(1)
        hovered_card=b.cards.get(getattr(b,'hovered_card',None))
        if hovered_card is not None and hovered_card.isVisible() and getattr(hovered_card,'_hovered',False):
            from card_visuals import style_for
            color=QColor(style_for(b.window,hovered_card.name)['color']);fill=QColor(color);fill.setAlpha(45)
            pen=QPen(color.lighter(130),2);pen.setCosmetic(True);painter.setPen(pen);painter.setBrush(fill);painter.drawRect(hovered_card.mapRectToScene(hovered_card.rect()));painter.setBrush(Qt.BrushStyle.NoBrush)
        for name in set(hovered or ())|set(getattr(b,'_branch_names',()) if getattr(b,'_branch_hover',False) else ())|{item.name for item in b.scene().selectedItems() if hasattr(item,'name')}:
            card=b.cards.get(name)
            if card and card.isVisible():
                pen=QPen(QColor('#e4d9ff'),2);pen.setCosmetic(True);painter.setPen(pen);painter.drawRect(card.mapRectToScene(card.rect()))
        if hovered:
            edge=b._edge_map.get(hovered)
            if edge and not sip.isdeleted(edge):pen=QPen(edge.color,2);pen.setCosmetic(True);painter.setPen(pen);painter.drawPath(edge.path())
        if getattr(b,'_branch_hover',False):
            edge=b.junctions.items.get(getattr(b,'_branch_identity',None))
            if edge and not sip.isdeleted(edge):pen=QPen(edge.color,2);pen.setCosmetic(True);painter.setPen(pen);painter.drawPath(edge.path())
        painter.restore()
