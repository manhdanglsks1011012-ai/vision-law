import json
import re
import math
from pathlib import Path
from PyQt6.QtCore import Qt, QPointF, QLineF
from PyQt6.QtGui import QColor, QPen, QPainterPath, QFont, QFontMetricsF, QPolygonF
from PyQt6.QtWidgets import QGraphicsPathItem, QGraphicsItem

NOTE_CARD_WIDTH = 260
NOTE_CARD_HEIGHT = 104
BOARD_CARD_SIDE = 156


def card_height(name):
    return BOARD_CARD_SIDE if Path(name).suffix.lower()=='.vlaw' else NOTE_CARD_HEIGHT


def card_width(name):
    return BOARD_CARD_SIDE if Path(name).suffix.lower()=='.vlaw' else NOTE_CARD_WIDTH


OLD_TIER_COLORS=['#ad8aff','#61b5ff','#49d4c6','#87cf74','#ddce69','#f5b469','#ed8f79','#e98bc0','#ac9de8','#9ba9ba']
PREVIOUS_TIER_COLORS=['#f06464','#f39452','#e7b94f','#e4d66a','#e58abb','#b18aff','#6aabf5','#5acbd0','#86bc83','#9ba0a8']
COLORS=['#f06464','#e58abb','#f39452','#e7b94f','#e4d66a','#b18aff','#6aabf5','#5acbd0','#86bc83','#9ba0a8']
TIER_NAMES=['Đỏ','Hồng','Cam','Vàng kim','Vàng nhạt','Tím','Xanh dương','Xanh ngọc','Xanh lá','Xám']
TIER_MODULES=['LEGENDARY MODULE','MYTHIC MODULE','ANCIENT MODULE','EXALTED MODULE','EXCEPTIONAL MODULE','EPIC MODULE','RARE MODULE','REFINED MODULE','UNCOMMON MODULE','NORMAL MODULE']
META=re.compile(r'^<!-- vision-law-card: (.*?) -->\n?',re.M)
def details(text,name):
    match=META.search(text)
    try: data=json.loads(match[1]) if match else {}
    except (ValueError,TypeError): data={}
    return str(data.get('title',Path(name).stem)),str(data.get('summary',''))
def with_details(text,title,summary):
    text=META.sub('',text)
    return '<!-- vision-law-card: '+json.dumps({'title':title,'summary':summary},ensure_ascii=False).replace('-->','--\\u003e')+' -->\n'+text

def style_for(window,name):
    if not window.boards or not window.active_board: return {'tier':1,'color':COLORS[0]}
    data=window.boards.get(window.active_board).get('styles',{}).get(name,{})
    tier=max(1,min(10,int(data.get('tier',1))))
    return {'tier':tier,'color':COLORS[tier-1]}

def orthogonal_path(a,b,source_side='right',target_side=None,top_rail=None,bottom_rail=None,left_rail=None,right_rail=None):
    path=QPainterPath(a)
    if source_side=='top' and target_side=='top':
        rail=min(a.y(),b.y())-64 if top_rail is None else min(top_rail,min(a.y(),b.y())-16)
        path.lineTo(QPointF(a.x(),rail));path.lineTo(QPointF(b.x(),rail));path.lineTo(b)
        return path
    if source_side=='bottom' and target_side=='bottom':
        rail=max(a.y(),b.y())+64 if bottom_rail is None else max(bottom_rail,max(a.y(),b.y())+16)
        path.lineTo(QPointF(a.x(),rail));path.lineTo(QPointF(b.x(),rail));path.lineTo(b)
        return path
    if source_side==target_side and source_side in ('left','right'):
        if source_side=='left':rail=min(a.x(),b.x())-64 if left_rail is None else min(left_rail,min(a.x(),b.x())-16)
        else:rail=max(a.x(),b.x())+64 if right_rail is None else max(right_rail,max(a.x(),b.x())+16)
        path.lineTo(QPointF(rail,a.y()));path.lineTo(QPointF(rail,b.y()));path.lineTo(b)
        return path
    if abs(a.x()-b.x())<0.01 or abs(a.y()-b.y())<0.01:
        path.lineTo(b)
    else:
        corner=QPointF(a.x(),b.y()) if source_side in ('top','bottom') else QPointF(b.x(),a.y())
        path.lineTo(corner)
        path.lineTo(b)
    return path

def stack_pipes_by_length(items):
    """Shorter routes paint and receive clicks above longer routes, below cards."""
    for item in items:
        length=item.path().length();item._base_z=-2+1/(1+length/1000);item.setZValue(item._base_z)

def geometry_property(name):
    def get(self):return self.__dict__.get('_'+name)
    def set(self,value):
        self.__dict__['_'+name]=value;self._text_rect_cache={};self._bounds_cache=None;self._shape_cache=None
    return property(get,set)

class PipeArrows(QGraphicsItem):
    """Separate moving layer; the pipe body can stay in Qt's raster cache."""
    def __init__(self,pipe):
        super().__init__(pipe);self.pipe=pipe
        self.setAcceptedMouseButtons(Qt.MouseButton.NoButton)
    def boundingRect(self):return self.pipe.path().boundingRect().adjusted(-7,-7,7,7)
    def shape(self):return QPainterPath()  # Never intercept ports, labels or pipe picking.
    def paint(self,painter,option,widget=None):
        if getattr(getattr(self.pipe.board,'overview',None),'active',False):return
        self.pipe.paint_arrows(painter)

class Pipe(QGraphicsPathItem):
    label=geometry_property('label');note=geometry_property('note');target_side=geometry_property('target_side');label_slot=geometry_property('label_slot')
    def __init__(self,path,color,board,label='',note='',target_side=None):
        super().__init__(path)
        self.color=QColor(color); self.board=board;self._flow_cache=None
        self.label=label
        self.note=note;self.target_side=target_side;self.label_slot=0
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAcceptHoverEvents(True)
        self.setPen(QPen(self.color,10,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap,Qt.PenJoinStyle.RoundJoin))
        self.setZValue(-1)
        self.arrows=PipeArrows(self)
    def hoverEnterEvent(self,event):
        if hasattr(self.board,'set_hover_connection'):self.board.set_hover_connection(self.data(0))
        super().hoverEnterEvent(event)
    def hoverLeaveEvent(self,event):
        if hasattr(self.board,'set_hover_connection') and getattr(self.board,'hovered_connection',None)==self.data(0):self.board.set_hover_connection(None)
        super().hoverLeaveEvent(event)
    def mousePressEvent(self,event):
        if event.button()==Qt.MouseButton.LeftButton:
            self.board.edit_connection(self.data(0));event.accept();return
        super().mousePressEvent(event)

    def setData(self,key,value):
        super().setData(key,value)
        self._text_rect_cache={};self._bounds_cache=None;self._shape_cache=None
    def setPath(self,path):
        if hasattr(self,'arrows'):self.arrows.prepareGeometryChange()
        if getattr(self,'board',None) is not None:self.board._flow_revision=getattr(self.board,'_flow_revision',0)+1
        self._flow_cache=None;self._arrow_segments=None;self._flow_length=None
        self._text_rect_cache={};self._bounds_cache=None;self._shape_cache=None
        super().setPath(path)
        self._text_rect_cache={};self._bounds_cache=None;self._shape_cache=None
    def text_rect(self,text,below=False):
        key=(text,below,self.target_side,self.label_slot,self.data(0))
        cache=getattr(self,'_text_rect_cache',None)
        if cache is None:self._text_rect_cache={};cache=self._text_rect_cache
        if key not in cache:cache[key]=self._text_rect(text,below)
        return cache[key]
    def _text_rect(self,text,below=False):
        from PyQt6.QtCore import QRectF
        path=self.path();end=path.pointAtPercent(1);side=self.target_side
        if side is None:
            side='left'
            for i in range(path.elementCount()-1,0,-1):
                a,b=path.elementAt(i-1),path.elementAt(i)
                if abs(a.x-b.x)+abs(a.y-b.y)<.01:continue
                side=('left' if b.x>a.x else 'right') if abs(a.y-b.y)<.01 else ('top' if b.y>a.y else 'bottom')
                break
        font=QFont('Sans Serif',9);width=min(360,QFontMetricsF(font).horizontalAdvance(text)+20)
        slot=self.label_slot*36
        if side in ('left','right'):
            x=end.x()-width-18 if side=='left' else end.x()+18
            rect=QRectF(x,end.y()+12+slot if below else end.y()-40-slot,width,28)
            cards=getattr(self.board,'cards',{});pair=self.data(0)
            if pair and pair[0] in cards and pair[1] in cards:
                source=cards[pair[0]].mapRectToScene(cards[pair[0]].rect());target=cards[pair[1]].mapRectToScene(cards[pair[1]].rect())
                if rect.intersects(source):rect=QRectF(target.left()+14,target.bottom()+12+slot if below else target.top()-40-slot,width,28)
            return rect
        x=end.x()-width-14 if below else end.x()+14
        y=end.y()-44-slot if side=='top' else end.y()+16+slot
        return QRectF(x,y,width,28)

    def label_rect(self):return self.text_rect(self.label)

    def note_rect(self):return self.text_rect(self.note,True)

    def boundingRect(self):
        cached=getattr(self,'_bounds_cache',None)
        if cached is not None:return cached
        if self.label is None:return super().boundingRect().adjusted(-6,-6,6,6)
        rect=super().boundingRect().adjusted(-6,-6,6,6)
        if self.label:rect=rect.united(self.label_rect())
        if self.note:rect=rect.united(self.note_rect())
        self._bounds_cache=rect
        return rect

    def shape(self):
        cached = getattr(self, '_shape_cache', None)
        if cached is None:
            from PyQt6.QtGui import QPainterPathStroker

            stroker = QPainterPathStroker()
            stroker.setWidth(20)
            cached = stroker.createStroke(self.path())
            if self.label:
                cached.addRect(self.label_rect())
            if self.note:
                cached.addRect(self.note_rect())
            self._shape_cache = cached
        return cached

    def paint(self,painter,option,widget=None):
        path=self.path()
        if len(getattr(self.board,'cards',{}))>=500 and painter.worldTransform().m11()<.15:
            pen=QPen(self.color,1);pen.setCosmetic(True);painter.setPen(pen);painter.drawPath(path);return
        if getattr(self.board,'hovered_connection',None) is not None and getattr(self.board,'hovered_connection',None)==self.data(0):
            glow=QColor(self.color.lighter(160));glow.setAlpha(145);painter.setPen(QPen(glow,17,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap,Qt.PenJoinStyle.RoundJoin));painter.drawPath(path)
        painter.setPen(QPen(self.color.darker(260),11,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap,Qt.PenJoinStyle.RoundJoin)); painter.drawPath(path)
        painter.setPen(QPen(self.color.darker(140),7,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap,Qt.PenJoinStyle.RoundJoin)); painter.drawPath(path)
        painter.setPen(QPen(self.color.lighter(120),1)); painter.drawPath(path)
        endpoint = path.pointAtPercent(1)
        for content, below in ((self.label, False), (self.note, True)):
            if not content:continue
            rect = self.text_rect(content, below)
            anchor=QPointF(max(rect.left(),min(rect.right(),endpoint.x())),max(rect.top(),min(rect.bottom(),endpoint.y())))
            leader=QColor(self.color);leader.setAlpha(135);painter.setPen(QPen(leader,1,Qt.PenStyle.DotLine));painter.drawLine(anchor,endpoint)
            painter.setPen(QPen(self.color,1))
            painter.setBrush(QColor('#25232d'))
            painter.drawRoundedRect(rect,5,5)
            painter.setFont(QFont('Sans Serif',9));painter.setPen(self.color.lighter(140))
            text=QFontMetricsF(painter.font()).elidedText(content,Qt.TextElideMode.ElideRight,rect.width()-16)
            painter.drawText(rect,Qt.AlignmentFlag.AlignCenter,text)

    def paint_arrows(self,painter):
        length = getattr(self, '_flow_length', None)
        if length is None:
            length = self._flow_length = self.path().length()
        if length < 1: return
        painter.setPen(QPen(self.color.lighter(150),1.8,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap))
        scale=max(.01,abs(painter.worldTransform().m11()))
        step=max(65,length/256,24/scale if scale<.5 else 0)
        phase=self.board.flow_phase
        visible=None
        if hasattr(self.board,'viewport'):
            visible=self.board.mapToScene(self.board.viewport().rect()).boundingRect().adjusted(-12,-12,12,12)
        key=(step,phase,visible)
        cache=getattr(self,'_flow_cache',None)
        if cache is None or cache[0]!=key:
            from flow_geometry import arrow_lines
            self._flow_cache=(key,arrow_lines(self,step,phase,visible))
        if self._flow_cache[1]:painter.drawLines(self._flow_cache[1])
