"""Keep the quick preview inside the viewport and away from its tier palette."""
from PyQt6.QtCore import QRect,QPoint

def placement(area,card,palette=None,others=(),width=560,height=390):
    width=min(width,area.width());height=min(height,area.height());gap=14
    protected=card.united(palette) if palette is not None else card
    preferred=QPoint(protected.right()+gap,card.top())
    candidates=[]
    def add(x,y,w=width,h=height):
        w=min(w,area.width());h=min(h,area.height())
        if w<=0 or h<=0:return
        x=max(area.left(),min(int(x),area.right()-w+1));y=max(area.top(),min(int(y),area.bottom()-h+1))
        candidates.append(QRect(x,y,w,h))
    xs=[preferred.x(),protected.left()-width-gap,card.left(),area.left(),area.right()-width+1]
    ys=[card.top(),protected.top()-height-gap,protected.bottom()+gap,area.top(),area.bottom()-height+1]
    for x in xs:
        for y in ys:add(x,y)
    # If a full-size preview cannot fit, use available room above/below/beside the controls.
    for block in (protected,palette):
        if block is None:continue
        regions=[QRect(area.left(),area.top(),max(0,block.left()-gap-area.left()),area.height()),
                 QRect(block.right()+gap,area.top(),max(0,area.right()-block.right()-gap+1),area.height()),
                 QRect(area.left(),area.top(),area.width(),max(0,block.top()-gap-area.top())),
                 QRect(area.left(),block.bottom()+gap,area.width(),max(0,area.bottom()-block.bottom()-gap+1))]
        for region in regions:
            region=region.intersected(area);w=min(width,region.width());h=min(height,region.height())
            if w>=min(260,area.width()) and h>=min(150,area.height()):
                x=max(region.left(),min(card.left(),region.right()-w+1));y=max(region.top(),min(card.top(),region.bottom()-h+1));add(x,y,w,h)
    def overlap(a,b):
        if b is None:return 0
        r=a.intersected(b);return max(0,r.width())*max(0,r.height())
    def score(rect):
        distance=(rect.topLeft()-preferred).manhattanLength()
        return (overlap(rect,palette),overlap(rect,card),width*height-rect.width()*rect.height(),sum(overlap(rect,r) for r in others),distance)
    return min(candidates,key=score)
