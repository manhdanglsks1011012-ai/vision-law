"""Keep explorer navigation independent from board/document updates."""
from functools import wraps
from PyQt6.QtCore import Qt,QItemSelectionModel
from PyQt6.QtWidgets import QAbstractItemView
from explorer import NOTE,FOLDER,BOARD

class ExplorerState:
    def __init__(self,window):
        self.window=window;self.tree=window.list
        self.root=window.vault.root if window.vault else None
        tree=self.tree
        self.current=self.key(tree.currentItem());self.selected=[self.key(i) for i in tree.selectedItems()]
        self.expanded={path for path,item in getattr(window,'folder_items',{}).items() if item.isExpanded()}
        self.vertical=tree.verticalScrollBar().value();self.horizontal=tree.horizontalScrollBar().value()
        top=tree.itemAt(1,0)
        if top is None:
            for y in range(min(tree.viewport().height(),40)):
                top=tree.itemAt(1,y)
                if top is not None:break
        self.anchor=self.key(top);self.offset=tree.visualItemRect(top).top() if top else 0
        self.updates=tree.updatesEnabled();self.animated=tree.isAnimated()
        tree.setUpdatesEnabled(False);tree.setAnimated(False)
    @staticmethod
    def key(item):
        if item is None:return None
        for role in (NOTE,FOLDER,BOARD):
            value=item.data(0,role)
            if value is not None:return (role,value)
        return None
    def restore(self,mapped=lambda name:name):
        w=self.window;tree=self.tree
        try:
            if self.root is None or not w.vault or self.root!=w.vault.root:return
            rebuilding=tree.rebuilding;tree.rebuilding=True
            try:
                expanded={mapped(p) for p in self.expanded}
                for path,item in w.folder_items.items():
                    if item.isExpanded()!=(path in expanded):item.setExpanded(path in expanded)
                def find(key):
                    if key is None:return None
                    role,value=key
                    if role==BOARD:return getattr(w,'board_tree_items',{}).get(value)
                    return (w.tree_items if role==NOTE else w.folder_items).get(mapped(value))
                current=find(self.current)
                tree.setCurrentItem(current,0,QItemSelectionModel.SelectionFlag.NoUpdate)
                tree.clearSelection()
                for key in self.selected:
                    item=find(key)
                    if item is not None:item.setSelected(True)
                tree.doItemsLayout()
                anchor=find(self.anchor)
                if anchor is not None and not anchor.isHidden() and tree.visualItemRect(anchor).isValid():
                    tree.scrollToItem(anchor,QAbstractItemView.ScrollHint.PositionAtTop)
                    if tree.verticalScrollMode()==QAbstractItemView.ScrollMode.ScrollPerPixel:
                        tree.verticalScrollBar().setValue(tree.verticalScrollBar().value()-self.offset)
                else:tree.verticalScrollBar().setValue(self.vertical)
                tree.horizontalScrollBar().setValue(self.horizontal)
            finally:tree.rebuilding=rebuilding
        finally:
            tree.setAnimated(self.animated);tree.setUpdatesEnabled(self.updates)

def stable_explorer(method):
    @wraps(method)
    def run(window,*args,**kwargs):
        state=ExplorerState(window)
        try:return method(window,*args,**kwargs)
        finally:state.restore()
    return run
