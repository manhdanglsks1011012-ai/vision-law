"""Read-only input vault, disposable copy/settings; report pan frame timings."""
import os,sys,tempfile,shutil,time,statistics,json,cProfile,pstats
from pathlib import Path
parser=__import__('argparse').ArgumentParser();parser.add_argument('--vault',required=True);parser.add_argument('--profile',action='store_true');parser.add_argument('--native',action='store_true');parser.add_argument('--force-full',action='store_true');args=parser.parse_args()
source=Path(args.vault).resolve()
with tempfile.TemporaryDirectory(prefix='vision-pan-') as temporary:
    base=Path(temporary);os.environ.update(HOME=str(base),XDG_CONFIG_HOME=str(base/'config'),XDG_DATA_HOME=str(base/'data'),QT_QPA_PLATFORM='offscreen');os.environ.pop('VISION_LAW_TEST_ROOT',None)
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    from PyQt6.QtWidgets import QApplication
    from PyQt6.QtGui import QPainter,QImage
    from PyQt6.QtCore import Qt
    from app import Window
    target=base/'vault'
    shutil.copytree(source,target,ignore=lambda directory,names:[name for name in names if name in ('vault.lock','backups','board-backups','reference-backups','.trash') or (Path(directory)/name).is_symlink()])
    app=QApplication([]);w=Window(target);w.resize(1400,900);w.show();app.processEvents();b=w.board;b.flow_timer.stop()
    try:
        image=QImage(b.viewport().size(),QImage.Format.Format_ARGB32)
        if args.force_full:
            from PyQt6.QtWidgets import QGraphicsView
            b.scrollContentsBy=lambda dx,dy:QGraphicsView.scrollContentsBy(b,dx,dy)
        def frame():
            b.horizontalScrollBar().setValue(b.horizontalScrollBar().value()+8)
            b.animate_pipes()
            if args.native:app.processEvents()
            else:
                image.fill(Qt.GlobalColor.black);p=QPainter(image);b.viewport().render(p);p.end()
        results=[]
        for zoom in (.25,.4,.49,.6,.8):
            w.fit();b.set_zoom(zoom);app.processEvents();w.layout_timer.stop();b.history.tim.stop();frame()
            elapsed=[]
            for _ in range(15):
                start=time.perf_counter();frame();elapsed.append((time.perf_counter()-start)*1000)
            results.append({'zoom':zoom,'median_ms':round(statistics.median(elapsed),2),'p95_ms':round(sorted(elapsed)[-1],2)})
        print(json.dumps({'notes':len(b.cards),'pipes':len(b.edges),'branches':len(b.junctions.items),'pan':results}),flush=True)
        if args.profile:
            w.fit();b.set_zoom(.4);app.processEvents();prof=cProfile.Profile();prof.enable()
            for _ in range(10):frame()
            prof.disable();pstats.Stats(prof).sort_stats('cumtime').print_stats(16)
    finally:w.close()
