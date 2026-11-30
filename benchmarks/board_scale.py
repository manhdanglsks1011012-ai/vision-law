"""Reproducible offscreen graph benchmark; temporary vault, no user data.
Disk/reference synchronization is excluded from frame measurements.
"""
import sys,os,tempfile,time,json,statistics
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QPointF,QPoint,Qt,QEvent
from PyQt6.QtGui import QImage,QPainter
from app import Window
from pipe_interactions import nearest_pipe

def timed(fn,count=1):
    values=[]
    for _ in range(count):
        start=time.perf_counter();fn();values.append((time.perf_counter()-start)*1000)
    return round(statistics.median(values),3)

def run(count):
    with tempfile.TemporaryDirectory(prefix='vision-law-scale-') as root:
        for i in range(count):(Path(root)/f'N{i:05}.md').write_text('# Note '+str(i)+'\n\nContent',encoding='utf-8')
        start=time.perf_counter();w=Window(root);load=(time.perf_counter()-start)*1000;w.show();b=w.board
        b.flow_timer.stop();b.batch_moving=True
        for i,card in enumerate(b.cards.values()):card.setPos((i%100)*360,(i//100)*180)
        b.batch_moving=False
        names=list(b.cards);pairs=[(names[i],names[i+1]) for i in range(count-1) if (i+1)%100]
        data=w.boards.get(w.active_board);data['edges']=[list(p) for p in pairs];w.connections=pairs
        redraw=timed(b.redraw_edges);b.set_zoom(.8);b.centerOn(650,250);QApplication.processEvents()
        w.layout_timer.stop();b.history.tim.stop();b.history.key=None
        image=QImage(b.viewport().size(),QImage.Format.Format_ARGB32)
        def frame():
            image.fill(Qt.GlobalColor.black);p=QPainter(image);b.viewport().render(p);p.end()
        frame()
        near=b.mapFromScene(QPointF(300,52));point=b.mapFromScene(QPointF(260,52))
        metrics={'notes':count,'edges':len(pairs),'load_ms':round(load,1),'initial_edges_ms':redraw,
                 'port_pick_ms':timed(lambda:b.port_at(point),10),'pipe_pick_ms':timed(lambda:nearest_pipe(b,near),10),
                 'hover_pair_ms':timed(lambda:(b.set_hover_connection(pairs[0]),b.set_hover_connection(None)),5),'frame_detail_ms':timed(frame,5)}
        b.set_zoom(.02);b.centerOn((100*360)/2,((count+99)//100*180)/2);frame();metrics['frame_overview_ms']=timed(frame,3)
        if os.environ.get('VISION_SCALE_PROFILE'):
            import cProfile,pstats
            profile=cProfile.Profile();profile.runcall(frame);pstats.Stats(profile).sort_stats('cumtime').print_stats(16)
        b.set_zoom(.8)
        card=b.cards[names[0]]
        def drag():
            card._dragging=True;card.setPos(card.pos()+QPointF(8,7));b.edge_redraw_timer.stop();b.redraw_edges(geometry_only=True);card._dragging=False
        metrics['drag_frame_ms']=timed(drag,3)
        metrics['note_open_ms']=timed(lambda:w.edit(names[0]));w.close_documents();w.layout_timer.stop();b.history.tim.stop()
        import resource
        metrics['peak_rss_mib']=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,1)
        data['edges']=[];w.connections=[];b.cancel_connection();b.flow_timer.stop();w.layout_timer.stop();b.history.tim.stop();w.close();w.deleteLater();QApplication.sendPostedEvents(None,QEvent.Type.DeferredDelete)
        return metrics
if __name__=='__main__':
    app=QApplication.instance() or QApplication([])
    for count in map(int,sys.argv[1:] or ['1000']):print(json.dumps(run(count)),flush=True)
