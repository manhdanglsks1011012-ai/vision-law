"""Small, consistent outline icons drawn locally; no font glyph dependency."""
from PyQt6.QtCore import Qt, QSize, QRectF
from PyQt6.QtGui import QIcon, QPixmap, QPainter, QPen, QColor

def icon(name):
    image = QPixmap(24, 24)
    image.fill(Qt.GlobalColor.transparent)
    p = QPainter(image)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(QPen(QColor('#aaa9b0'), 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    def line(a,b,c,d): p.drawLine(a,b,c,d)
    if name in ('folder','folder-plus'):
        for a in [(3,7,3,19),(3,19,21,19),(21,19,21,7),(21,7,11,7),(11,7,9,4),(9,4,3,4),(3,4,3,7)]: line(*a)
        if name=='folder-plus': line(9,13,15,13); line(12,10,12,16)
    elif name in ('note','note-plus'):
        p.drawRoundedRect(QRectF(5,3,14,18),2,2); line(9,9,15,9); line(9,13,15,13); line(9,17,13,17)
        if name=='note-plus':line(16,16,24,16);line(20,12,20,20)
    elif name in ('plus','minus'):
        line(5,12,19,12)
        if name=='plus':line(12,5,12,19)
    elif name=='filter':
        for a in ((3,4,21,4),(21,4,14,12),(14,12,14,20),(14,20,10,17),(10,17,10,12),(10,12,3,4)):line(*a)
    elif name=='fit':
        for a in ((4,9,4,4),(4,4,9,4),(15,4,20,4),(20,4,20,9),(20,15,20,20),(20,20,15,20),(9,20,4,20),(4,20,4,15)):line(*a)
    elif name=='lock':
        p.drawRoundedRect(QRectF(5,10,14,11),2,2);p.drawArc(QRectF(8,2,8,14),0,180*16);line(12,14,12,17)
    elif name=='flag':
        line(5,3,5,22);line(5,4,19,4);line(19,4,16,9);line(16,9,19,14);line(19,14,5,14)
    elif name=='region-plus':
        p.setPen(QPen(QColor('#aaa9b0'),1.4,Qt.PenStyle.DashLine));p.drawRect(3,3,17,17)
        p.setPen(QPen(QColor('#aaa9b0'),1.6));line(8,12,16,12);line(12,8,12,16)
    elif name=='search':
        p.drawEllipse(QRectF(4,3,12,12)); line(15,15,21,21)
    elif name=='settings':
        p.drawEllipse(QRectF(6,6,12,12)); p.drawEllipse(QRectF(10,10,4,4))
        for a in [(12,2,12,5),(12,19,12,22),(2,12,5,12),(19,12,22,12),(5,5,7,7),(17,17,19,19),(5,19,7,17),(17,7,19,5)]: line(*a)
    elif name=='sidebar':
        p.drawRoundedRect(QRectF(3,4,18,16),2,2); line(9,4,9,20)
        line(5,8,7,8);line(5,11,7,11)
    elif name=='board':
        for x,y in [(4,4),(14,4),(4,14),(14,14)]: p.drawRoundedRect(QRectF(x,y,6,6),1,1)
    elif name=='board-plus':
        for x,y in [(3,3),(13,3),(3,13)]:p.drawRoundedRect(QRectF(x,y,6,6),1,1)
        line(13,17,23,17);line(18,12,18,22)
    elif name=='refresh':
        p.drawArc(QRectF(4,4,16,16),40*16,285*16); line(20,4,20,10); line(20,10,14,10)
    elif name=='collapse':
        line(6,5,12,10); line(12,10,18,5); line(6,19,12,14); line(12,14,18,19)
    elif name=='format':
        line(5,17,14,3);line(14,3,20,8);line(20,8,10,20);line(10,20,4,21);line(4,21,5,17)
    elif name=='paragraph':
        p.drawEllipse(QRectF(4,4,9,8));line(13,4,13,21);line(17,4,17,21);line(9,4,20,4)
    elif name=='insert':
        line(4,7,20,7);line(4,13,12,13);line(4,19,12,19);line(18,11,18,21);line(13,16,23,16)
    elif name in ('copy','paste','plain-paste'):
        p.drawRoundedRect(QRectF(7,6,13,16),2,2);line(4,17,4,3);line(4,3,16,3)
        if name!='copy':line(10,11,17,11);line(10,15,17,15)
    elif name=='cut':
        p.drawEllipse(QRectF(3,15,6,6));p.drawEllipse(QRectF(15,15,6,6));line(7,17,18,3);line(17,17,6,3)
    elif name=='trash':
        line(4,6,20,6);line(9,3,15,3);line(7,6,8,21);line(8,21,17,21);line(17,21,18,6);line(11,10,11,17);line(14,10,14,17)
    elif name=='select-all':
        p.setPen(QPen(QColor('#aaa9b0'),1.4,Qt.PenStyle.DashLine));p.drawRect(4,4,16,16)
    elif name=='chevrons':
        line(8,8,12,4); line(12,4,16,8); line(8,16,12,20); line(12,20,16,16)
    p.end()
    return QIcon(image)
