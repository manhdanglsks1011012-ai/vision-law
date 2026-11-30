"""Temporary-vault rename benchmark. Run with QT_QPA_PLATFORM=offscreen."""
import argparse,json,sys,tempfile,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PyQt6.QtWidgets import QApplication
from app import Window
from note_rename import relocate

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--notes',type=int,default=300);parser.add_argument('--states',type=int,default=45);parser.add_argument('--renames',type=int,default=4);args=parser.parse_args()
    if args.notes<2:parser.error('notes must be at least 2')
    app=QApplication.instance() or QApplication([])
    with tempfile.TemporaryDirectory() as root:
        for i in range(args.notes):
            (Path(root)/f'Note {i}.md').write_text(f'# Note {i}\n\n[[Note 0]] [[Note 1]]\n'+('text '*50),encoding='utf-8')
        w=Window(root);w.show();app.processEvents()
        try:
            for i in range(args.states):w.board.cards['Note 1.md'].setPos(i*10,20);w.board.history.commit()
            name='Note 0.md';elapsed=[]
            for i in range(args.renames):
                target=f'Renamed {i}.md';start=time.perf_counter()
                if not relocate(w,name,target):raise RuntimeError('Rename failed')
                elapsed.append(round(time.perf_counter()-start,4));name=target;app.processEvents()
            print(json.dumps({'notes':args.notes,'history_states':len(w.board.history.entries[w.board.history.key][0]),'rename_seconds':elapsed,'maximum_seconds':max(elapsed)},ensure_ascii=False))
        finally:w.close()
if __name__=='__main__':main()
