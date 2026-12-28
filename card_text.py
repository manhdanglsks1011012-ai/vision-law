"""Zoom-aware text layout in logical screen pixels, clipped inside each card."""
from PyQt6.QtCore import Qt,QRectF,QPointF
from PyQt6.QtGui import QFont,QFontMetricsF,QColor
from card_visuals import NOTE_CARD_WIDTH, NOTE_CARD_HEIGHT

def text_mode(scale):
    return 'full' if scale>=.5 else 'summary' if scale>=.4 else 'title' if scale>=.2 else 'overview'

def draw_compact_text(painter,title,summary,scale, *, width=NOTE_CARD_WIDTH,height=NOTE_CARD_HEIGHT):
    mode=text_mode(scale)
    if mode=='overview':return
    painter.save();painter.setRenderHint(painter.RenderHint.TextAntialiasing,True)
    painter.setClipRect(QRectF(12,8,width-24,height-16),Qt.ClipOperation.IntersectClip)
    # Work in screen-space units, without scaling an already rasterized label.
    painter.scale(1/scale,1/scale)
    left=14*scale;width=(width-28)*scale;height=(height-16)*scale;top=8*scale
    font=QFont('Sans Serif');font.setPixelSize(11);font.setWeight(QFont.Weight.DemiBold)
    painter.setFont(font);painter.setPen(QColor('#f5f2fa'));metrics=QFontMetricsF(font)
    line_height=metrics.height();room=height-(14 if mode=='summary' else 0)
    count=max(1,min(2,int(room/line_height)))
    lines=[];rest=title.strip()
    for index in range(count):
        if index==count-1:
            lines.append(metrics.elidedText(rest,Qt.TextElideMode.ElideRight,width));break
        if metrics.horizontalAdvance(rest)<=width:lines.append(rest);break
        end=1
        while end<len(rest) and metrics.horizontalAdvance(rest[:end+1])<=width:end+=1
        space=rest.rfind(' ',0,end+1);end=space if space>0 else end
        lines.append(rest[:end].rstrip());rest=rest[end:].lstrip()
    text_height=len(lines)*line_height
    y=top+max(0,(room-text_height)/2)+metrics.ascent()
    for line in lines:painter.drawText(QPointF(left,y),line);y+=line_height
    if mode=='summary':
        font.setPixelSize(10);font.setWeight(QFont.Weight.Normal);painter.setFont(font);painter.setPen(QColor('#c9c3d1'))
        metrics=QFontMetricsF(font);text=metrics.elidedText(summary,Qt.TextElideMode.ElideRight,width)
        painter.drawText(QPointF(left,top+height-2),text)
    painter.restore()
