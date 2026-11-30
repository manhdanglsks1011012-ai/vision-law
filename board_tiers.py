"""Presentation-only tier filter; hidden cards remain in the board model."""
from PyQt6.QtWidgets import QMessageBox
from card_visuals import style_for


class BoardTiers:
    def __init__(self,board):self.board=board
    def level(self):
        w=self.board.window
        return w.boards.get(w.active_board).get('visible_tier',0) if w.boards and w.active_board else 0
    def levels(self):
        w=self.board.window
        data=w.boards.get(w.active_board) if w.boards and w.active_board else {}
        return data.get('visible_tiers',[self.level()] if self.level() else list(range(1,11)))
    def accepts(self,name):return style_for(self.board.window,name)['tier'] in self.levels()
    def apply_cards(self):
        w=self.board.window;levels=self.levels();styles=w.boards.get(w.active_board).get('styles',{}) if w.active_board else {}
        scene=self.board.scene();blocked=scene.blockSignals(True)
        try:
            for name,card in self.board.cards.items():
                visible=max(1,min(10,int(styles.get(name,{}).get('tier',1)))) in levels
                if not visible:card.setSelected(False)
                if card.isVisible()!=visible:card.setVisible(visible)
        finally:scene.blockSignals(blocked)
        if self.board.palette_name and self.board.palette_name in self.board.cards and not self.board.cards[self.board.palette_name].isVisible():self.board.show_palette(None)
        preview=self.board.quick_preview
        if preview.isVisible() and getattr(preview,'name',None) in self.board.cards and not self.board.cards[preview.name].isVisible():preview.hide()
        self.sync_control()
    def sync_control(self):
        w=self.board.window;combo=getattr(w,'tier_filter_combo',None)
        if combo is not None:
            blocked=combo.blockSignals(True);combo.set_selection(self.levels());combo.setEnabled(bool(w.active_board));combo.blockSignals(blocked)
    def set(self,level):
        w=self.board.window
        if type(level) is not int or not 0<=level<=10 or not w.active_board:return False
        return self.set_levels([level] if level else list(range(1,11)))
    def set_levels(self,levels):
        w=self.board.window
        if not w.active_board or not isinstance(levels,list) or any(type(t) is not int or not 1<=t<=10 for t in levels):return False
        levels=sorted(set(levels));data=w.boards.get(w.active_board);previous=dict(data)
        if levels==self.levels():self.sync_control();return True
        self.board.history.commit();self.board.cancel_connection();self.board.placement.cancel();self.board.regions.clear();self.board.quick_preview.hide()
        data['visible_tiers']=levels;data['visible_tier']=levels[0] if len(levels)==1 else 0
        try:w.boards.save()
        except Exception as error:
            data.clear();data.update(previous);self.sync_control();QMessageBox.warning(w,'Chưa đổi được bộ lọc',str(error));return False
        self.board.redraw_edges();self.board.overview.invalidate();self.board.viewport().update()
        count=sum(card.isVisible() for card in self.board.cards.values())
        label='Tất cả cấp' if len(levels)==10 else ', '.join('T'+str(t) for t in levels) if levels else 'Không chọn cấp'
        w.statusBar().showMessage(f'Hiện {count}/{len(self.board.cards)} ghi chú · '+label,4000)
        return True
