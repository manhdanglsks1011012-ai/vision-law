"""Range extrema for U/C rails: logarithmic queries, sparse moving-card overlay."""
import bisect,math

class Axis:
    def __init__(self,entries):
        entries=sorted(entries);self.coordinates=[value[0] for value in entries];self.indices={value[1]:i for i,value in enumerate(entries)};self.size=1
        while self.size<len(entries):self.size*=2
        self.minimum=[math.inf]*(2*self.size);self.maximum=[-math.inf]*(2*self.size)
        for i,(_,_,low,high) in enumerate(entries):self.minimum[self.size+i]=low;self.maximum[self.size+i]=high
        for i in range(self.size-1,0,-1):self.minimum[i]=min(self.minimum[2*i],self.minimum[2*i+1]);self.maximum[i]=max(self.maximum[2*i],self.maximum[2*i+1])
    def exclude(self,name):
        if name not in self.indices:return
        i=self.size+self.indices[name];self.minimum[i]=math.inf;self.maximum[i]=-math.inf;i//=2
        while i:self.minimum[i]=min(self.minimum[2*i],self.minimum[2*i+1]);self.maximum[i]=max(self.maximum[2*i],self.maximum[2*i+1]);i//=2
    def query(self,low,high):
        left=bisect.bisect_left(self.coordinates,low)+self.size;right=bisect.bisect_right(self.coordinates,high)+self.size;a,b=math.inf,-math.inf
        while left<right:
            if left%2:a=min(a,self.minimum[left]);b=max(b,self.maximum[left]);left+=1
            if right%2:right-=1;a=min(a,self.minimum[right]);b=max(b,self.maximum[right])
            left//=2;right//=2
        return a,b

class RouteIndex:
    def __init__(self,board):self.board=board;self.pending=set();self.overlay={};self.rebuild()
    def rebuild(self):
        positions=[(name,card.x(),card.y(),card.rect().width(),card.rect().height()) for name,card in self.board.cards.items()]
        self.max_height=max((height for _,_,_,_,height in positions),default=0)
        self.axes=[Axis([(x,name,y,y+height) for name,x,y,width,height in positions]),Axis([(y,name,x,x+width) for name,x,y,width,height in positions])];self.overlay={};self.pending=set();self.count=len(positions)
    def changed(self,name):self.pending.add(name)
    def prepare(self):
        if self.count!=len(self.board.cards) or len(self.pending|set(self.overlay))>128:self.rebuild();return
        for name in self.pending:
            card=self.board.cards.get(name)
            if card is None:self.rebuild();return
            if name not in self.overlay:
                for axis in self.axes:axis.exclude(name)
            self.overlay[name]=(card.x(),card.y(),card.rect().width(),card.rect().height())
        self.pending.clear()
    def query(self,vertical,low,high):
        self.prepare();span=260 if vertical else self.max_height;low-=span
        a,b=self.axes[0 if vertical else 1].query(low,high)
        for x,y,width,height in self.overlay.values():
            coordinate=x if vertical else y
            if low<=coordinate<=high:
                value=y if vertical else x;a=min(a,value);b=max(b,value+(height if vertical else width))
        return a,b
