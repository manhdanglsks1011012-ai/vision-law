"""Compact bidirectional note-reference index, refreshed on writes or external edits."""
import re,time
from pathlib import Path
from portable_refs import strip_references,read_manifest

class NoteReferenceIndex:
    def __init__(self,vault,names):
        self.vault=vault;self.names=names;self.outgoing={};self.incoming={};self.stamps={};self.paths={n:vault.root/n for n in names};self.last_check=0
    def stamp(self,name):
        stat=self.paths[name].stat();return stat.st_mtime_ns,stat.st_ctime_ns,stat.st_size
    def update(self,name,text):
        if name not in self.paths:return
        raw=re.findall(r'(?<!!)\[\[([^\]]+)\]\]',strip_references(text));targets={target for target in (self.vault.resolve(link.split('|',1)[0].split('#',1)[0],name,self.names) for link in raw) if target}
        targets.update(target for target in read_manifest(text) if target in self.paths)
        previous=self.outgoing.get(name,set())
        for target in previous-targets:self.incoming.get(target,set()).discard(name)
        for target in targets-previous:self.incoming.setdefault(target,set()).add(name)
        self.outgoing[name]=targets
        try:self.stamps[name]=self.stamp(name)
        except OSError:self.stamps.pop(name,None)
    def refresh(self):
        if time.monotonic()-self.last_check<.5:return
        for name in self.names:
            try:
                stamp=self.stamp(name)
                if stamp!=self.stamps.get(name):self.update(name,self.vault.read(name)[0])
            except OSError:
                for target in self.outgoing.pop(name,set()):self.incoming.get(target,set()).discard(name)
                self.stamps.pop(name,None)
        self.last_check=time.monotonic()
    def related(self,note,side):
        self.refresh();others=self.outgoing.get(note,set()) if side=='out' else self.incoming.get(note,set())
        return [{'other':other,'pair':(note,other) if side=='out' else (other,note),'label':'Dẫn chiếu trong tệp Markdown','board':'Markdown','board_id':None,'legacy':True} for other in sorted(others) if other!=note]
