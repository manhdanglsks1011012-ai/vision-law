"""File-backed vault. Markdown is authoritative; layout contains only presentation."""
from pathlib import Path
import hashlib
import json
import os
import re
import tempfile
import stat
import errno

class ConflictError(Exception):
    pass

def fingerprint(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()

def atomic_write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    old_mode=stat.S_IMODE(path.stat().st_mode) if path.exists() else None
    fd, temporary = tempfile.mkstemp(prefix='.vision-law-', dir=path.parent)
    try:
        if old_mode is not None:os.fchmod(fd,old_mode)
        with os.fdopen(fd, 'w', encoding='utf-8', newline='') as stream:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        if hasattr(os,'O_DIRECTORY'):
            try:directory=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
            except PermissionError:directory=None
            if directory is not None:
                try:os.fsync(directory)
                finally:os.close(directory)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)

class Vault:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.locked_folders = set()
        if not self.root.is_dir():
            raise ValueError('Thư mục không tồn tại')
        for internal in ('.vision-law','.trash'):
            target=self.root/internal
            if target.is_symlink() and not target.resolve().is_relative_to(self.root):raise ValueError('Thư mục dữ liệu nội bộ không được trỏ ra ngoài vault')
        self.layout_path = self.root / '.vision-law' / 'board.json'

    def is_locked(self, relative, *, include_children=False):
        name = str(relative).strip('/')
        return any(name == folder or name.startswith(folder + '/') or
                   (include_children and (not name or folder.startswith(name + '/')))
                   for folder in self.locked_folders)

    def require_unlocked(self, relative, *, include_children=False):
        if self.is_locked(relative, include_children=include_children):
            raise PermissionError('Thư mục đã khóa. Hãy mở khóa để thay đổi.')

    def path(self, relative):
        path = (self.root / relative).resolve()
        if not path.is_relative_to(self.root) or path.suffix.lower() != '.md':
            raise ValueError('Đường dẫn ghi chú không hợp lệ')
        return path

    def notes(self):
        return sorted(str(p.relative_to(self.root)) for p in self.root.rglob('*.md')
                      if not any(part.startswith('.') for part in p.relative_to(self.root).parts)
                      and p.resolve().is_relative_to(self.root))

    def read(self, relative):
        text = self.path(relative).read_text(encoding='utf-8')
        return text, fingerprint(text)

    def save(self, relative, text, expected):
        current, revision = self.read(relative)
        if revision != expected:
            raise ConflictError('Tệp đã thay đổi bên ngoài. Nội dung bạn đang sửa được giữ trong cửa sổ này. Hãy sao chép trước khi tải lại.')
        if current != text:
            self.require_unlocked(relative)
            backup = self.root / '.vision-law' / 'backups' / relative
            atomic_write(backup, current)
            atomic_write(self.path(relative), text)
        if hasattr(self,'reference_index'):self.reference_index.update(relative,text)
        return fingerprint(text)

    def folders(self):
        return sorted(str(p.relative_to(self.root)) for p in self.root.rglob('*')
                      if p.is_dir() and p.resolve().is_relative_to(self.root)
                      and not any(part.startswith('.') for part in p.relative_to(self.root).parts))

    def folder_path(self, relative=''):
        path = (self.root / relative).resolve()
        if not path.is_relative_to(self.root) or any(part.startswith('.') for part in Path(relative).parts):
            raise ValueError('Thư mục phải nằm trong vault và không bị ẩn')
        return path

    def create_folder(self, name, parent=''):
        self.require_unlocked(parent)
        self.validate_name(name)
        path = self.folder_path(parent) / name.strip()
        path.mkdir(exist_ok=False)
        return str(path.relative_to(self.root))

    @staticmethod
    def validate_name(name, *, allow_final_dot=False):
        if any(ord(c)<32 for c in name) or not name.strip() or name.strip().startswith('.') or (not allow_final_dot and name.strip().endswith('.')) or any(c in name for c in '/\\<>:"|?*[]'):
            raise ValueError('Tên không hợp lệ hoặc chứa ký tự đặc biệt.')

    def create_untitled(self,folder=''):
        index=0
        while True:
            name='Chưa đặt tên'+(' '+str(index) if index else '')
            try:return self.create(name,folder)
            except FileExistsError:index+=1

    def create(self, name, folder=''):
        self.require_unlocked(folder)
        name = name.strip()
        self.validate_name(name, allow_final_dot=True)
        directory = self.folder_path(folder)
        if not directory.is_dir():
            raise ValueError('Thư mục ghi chú không tồn tại')
        relative = str((directory / (name + '.md')).relative_to(self.root))
        with self.path(relative).open('x', encoding='utf-8') as stream:
            stream.write('# ' + name + '\n\n')
        return relative

    def layout(self):
        if not self.layout_path.exists():
            return {}
        data = json.loads(self.layout_path.read_text(encoding='utf-8'))
        if data.get('version') != 1 or not isinstance(data.get('positions'), dict):
            raise ValueError('Định dạng bảng không được hỗ trợ')
        return data['positions']

    def save_layout(self, positions):
        atomic_write(self.layout_path, json.dumps({'version': 1, 'positions': positions}, ensure_ascii=False, indent=2))

    def links(self, relative):
        text, _ = self.read(relative)
        return [m.split('|', 1)[0].split('#', 1)[0].strip() for m in re.findall(r'(?<!!)\[\[([^\]]+)\]\]', text)]

    def resolve(self, target, source, notes):
        target = target.removesuffix('.md')
        import posixpath
        if getattr(self,'_resolver_notes',None) is not notes or getattr(self,'_resolver_size',None)!=len(notes):
            self._resolver_notes=notes;self._resolver_size=len(notes);self._resolver_set=set(notes);self._resolver_stems={}
            for name in notes:
                stem=Path(name).stem
                if stem in self._resolver_stems:self._resolver_stems[stem]=None
                else:self._resolver_stems[stem]=name
        candidates=[posixpath.normpath(target+'.md'),posixpath.normpath(str(Path(source).parent/(target+'.md')))]
        for candidate in candidates:
            if candidate in self._resolver_set:return candidate
        return self._resolver_stems.get(target)

    def connect(self, source, target):
        text, rev = self.read(source)
        destination = target.removesuffix('.md')
        if any(self.resolve(link, source, self.notes()) == target for link in self.links(source)):
            return
        self.save(source, text.rstrip() + '\n\n[[' + destination + ']]\n', rev)

    def relocate(self, relative, destination, *, preserve_backup=False):
        """Move a note/folder and preserve resolved wikilinks and board positions."""
        self.relocate_paths([(relative, destination)], keep_backups={relative} if preserve_backup else ())

    def relocate_paths(self, moves, *, keep_backups=()):
        """Validate and apply a group of path changes in one vault transaction."""
        paths = []
        destinations = set()
        sources = set()
        for relative, destination in moves:
            source = self.folder_path(relative)
            dest = self.folder_path(destination)
            if source == self.root or not source.exists() or source.is_symlink():
                raise ValueError('Không thể di chuyển mục này')
            if dest == source:
                continue
            self.require_unlocked(source.relative_to(self.root), include_children=True)
            self.require_unlocked(dest.relative_to(self.root))
            if dest in destinations or dest.exists() or not dest.parent.is_dir():
                raise ValueError('Đích đã tồn tại, bị trùng hoặc thư mục cha không tồn tại')
            if dest.is_relative_to(source):
                raise ValueError('Không thể đặt thư mục vào bên trong chính nó')
            if source in sources:
                raise ValueError('Một tệp được chọn di chuyển nhiều lần')
            sources.add(source)
            destinations.add(dest)
            paths.append((source, dest))
        if not paths:
            return
        if len(paths) > 1 and any(not source.is_file() for source, _ in paths):
            raise ValueError('Chỉ hỗ trợ di chuyển nhiều tệp cùng lúc')
        notes = self.notes()
        mapped = relocation_mapper([(str(source.relative_to(self.root)), str(dest.relative_to(self.root)))
                                    for source, dest in paths])
        originals = {n: self.read(n) for n in notes}
        changes = {}
        for name, (text, revision) in originals.items():
            updated=rewrite_note_links(self,text,name,notes,mapped)
            from portable_refs import remap
            updated=remap(updated,mapped)
            if mapped(name)!=name and Path(mapped(name)).stem!=Path(name).stem:
                from card_visuals import META,details,with_details
                old_title,summary=details(text,name);new_title=Path(mapped(name)).stem
                updated=re.sub(r'^# +([^\n]+)',lambda m:'# '+new_title if m[1].strip() in (old_title,Path(name).stem) else m[0],updated,count=1,flags=re.M)
                if META.search(updated):updated=with_details(updated,new_title,summary)
            if updated != text:
                self.require_unlocked(name)
                changes[name] = updated
        positions = self.layout()
        def rewrite_board(board):remap_board_paths(board,mapped)
        boards_path = self.root / '.vision-law' / 'boards.json'
        boards_original = boards_path.read_text(encoding='utf-8') if boards_path.exists() else None
        boards_updated = None
        if boards_original:
            board_data = json.loads(boards_original)
            for board in board_data['boards']:rewrite_board(board)
            boards_updated = json.dumps(board_data,ensure_ascii=False,indent=2)
        board_files=[]
        for file in self.root.rglob('*.vlaw'):
            if not file.resolve().is_relative_to(self.root) or any(part.startswith('.') for part in file.relative_to(self.root).parts):continue
            original=file.read_text(encoding='utf-8');payload=json.loads(original)
            if payload.get('format')!='vision-law-board':raise ValueError('Tệp bảng không hợp lệ: '+str(file))
            rewrite_board(payload['board'])
            relative=str(file.relative_to(self.root));new_relative=mapped(relative)
            if new_relative!=relative and Path(new_relative).stem!=Path(relative).stem:
                payload['board']['name']=Path(new_relative).stem
            if json.loads(original)==payload:continue
            self.require_unlocked(relative)
            updated = json.dumps(payload,ensure_ascii=False,indent=2)
            board_files.append((relative,new_relative,original,updated))
        for name, (_, revision) in originals.items():
            if self.read(name)[1] != revision:
                raise ConflictError('Vault đã thay đổi. Hãy tải lại trước khi di chuyển.')
        for name in changes:
            if name not in keep_backups:
                atomic_write(self.root / '.vision-law/backups' / name, originals[name][0])
        for relative,new_relative,original,updated in board_files:
            if original!=updated:atomic_write(self.root/'.vision-law'/'board-backups'/relative,original)
        moved = []
        written = []
        written_boards = []
        legacy_written = False
        try:
            for source, dest in paths:
                source.rename(dest)
                moved.append((source, dest))
            for name, text in changes.items():
                written.append(name)
                atomic_write(self.path(mapped(name)), text)
            for old_relative,new_relative,original,updated in board_files:
                if original!=updated:
                    written_boards.append((new_relative, original))
                    atomic_write(self.root/new_relative,updated)
            if boards_updated:
                legacy_written = True
                atomic_write(boards_path,boards_updated)
            self.save_layout({mapped(n): pos for n, pos in positions.items()})
        except Exception:
            for new_relative, original in written_boards:
                atomic_write(self.root/new_relative,original)
            if legacy_written:
                atomic_write(boards_path, boards_original)
            for name in written:
                atomic_write(self.path(mapped(name)), originals[name][0])
            for source, dest in reversed(moved):
                dest.rename(source)
            raise

def relocation_mapper(moves):
    if len(moves) == 1:
        return path_mapper(*moves[0])
    mapping = dict(moves)
    return lambda name: mapping.get(name, name)


def path_mapper(source,destination):
    """Map validated vault-relative paths once, without filesystem path work.

    Rename walks live boards, editor history and up to 100 board snapshots.
    The same names recur thousands of times; cache each distinct string.
    """
    from functools import lru_cache
    prefix=source+'/'
    @lru_cache(maxsize=None)
    def mapped(name):
        if name==source:return destination
        if name.startswith(prefix):return destination+name[len(source):]
        return name
    return mapped

def remap_board_paths(board,mapped):
    for link in board.get('branch_links',[]):
        for field in ('source','target'):
            endpoint=link[field]
            if endpoint['kind']=='note':endpoint['note']=mapped(endpoint['note'])
            elif endpoint['kind']=='edge':endpoint['edge']=[mapped(name) for name in endpoint['edge']]
    board['positions'] = {mapped(n): position for n,position in board['positions'].items()}
    board['edges'] = [[mapped(a),mapped(b)] for a,b in board['edges']]
    if 'dossiers' in board:
        board['dossiers'] = {mapped(n):{side:[{**g,'members':[mapped(member) for member in g['members']]} if 'members' in g else g for g in groups] for side,groups in config.items()} for n,config in board['dossiers'].items()}
    if 'styles' in board:
        board['styles'] = {mapped(n):style for n,style in board['styles'].items()}
    if 'hidden_references' in board:
        board['hidden_references'] = ['\n'.join(mapped(n) for n in key.split('\n')) for key in board['hidden_references']]
    for field in ('edge_categories', 'edge_styles', 'ports'):
        if field in board:
            board[field] = {'\n'.join(mapped(n) for n in key.split('\n')):value for key,value in board[field].items()}

def rewrite_note_links(vault,text,source,notes,mapped):
    """Rewrite resolved wikilinks and relative Markdown links, excluding code."""
    import posixpath
    from urllib.parse import unquote,quote,urlsplit
    def wiki(match):
        parts=match[1].split('|',1);head=parts[0].split('#',1)
        target=vault.resolve(head[0],source,notes)
        if target is None or (mapped(target)==target and mapped(source)==source):return match[0]
        value=mapped(target).removesuffix('.md')
        if len(head)>1:value+='#'+head[1]
        if len(parts)>1:value+='|'+parts[1]
        return '[['+value+']]'
    def markdown(match):
        raw=match[2];url=raw[1:-1] if raw.startswith('<') and raw.endswith('>') else raw
        parsed=urlsplit(url)
        if parsed.scheme or parsed.netloc or not parsed.path:return match[0]
        path=unquote(parsed.path)
        target=posixpath.normpath(posixpath.join(str(Path(source).parent),path))
        if target not in notes:return match[0]
        if mapped(target)==target and mapped(source)==source:return match[0]
        new_path=posixpath.relpath(mapped(target),str(Path(mapped(source)).parent))
        new_url=quote(new_path,safe='/@-._~')
        if parsed.query:new_url+='?'+parsed.query
        if parsed.fragment:new_url+='#'+parsed.fragment
        label=Path(mapped(target)).stem if match[1]==Path(target).stem else match[1]
        if raw.startswith('<'):new_url='<'+unquote(new_url)+'>'
        return '['+label+']('+new_url+(match[3] or '')+')'
    result=[];fence=None
    for line in text.split('\n'):
        mark=re.match(r'^\s*(```+|~~~+)',line)
        if mark:
            token=mark[1][0];fence=None if fence==token else token;result.append(line);continue
        if fence:result.append(line);continue
        pieces=re.split(r'(`+[^`]*`+)',line)
        for i,piece in enumerate(pieces):
            if piece.startswith('`'):continue
            piece=re.sub(r'\[\[([^\]]+)\]\]',wiki,piece)
            pieces[i]=re.sub(r'\[([^\]\n]*)\]\((<[^>]+>|[^)\s]+)(\s+"[^"\n]*")?\)',markdown,piece)
            from note_images import rewrite_image_sources
            pieces[i]=rewrite_image_sources(vault,pieces[i],source,mapped)
        result.append(''.join(pieces))
    return '\n'.join(result)
