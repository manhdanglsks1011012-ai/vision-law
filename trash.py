"""Native system trash, with backwards-compatible access to vault-local trash."""
from pathlib import Path
from datetime import datetime,timezone
import uuid,json,shutil,re
from storage import atomic_write

def legacy_entries(vault):
    path=vault.root/'.trash/index.json'
    return json.loads(path.read_text(encoding='utf-8')) if path.exists() else []
def entries(vault):
    from system_trash import entries as native_entries
    return legacy_entries(vault)+native_entries(vault)

def move(vault,relative):
    vault.require_unlocked(relative, include_children=True)
    from system_trash import move as native_move
    return native_move(vault,relative)

def _local_move(vault,relative):
    if (vault.root/relative).is_symlink():raise ValueError('Không chuyển liên kết tượng trưng vào thùng rác bằng thao tác này.')
    source=vault.folder_path(relative)
    if source==vault.root or not source.exists():raise ValueError('Không thể xóa mục này')
    identity=uuid.uuid4().hex;target=vault.root/'.trash'/identity/source.name
    items=legacy_entries(vault)
    item={'id':identity,'original':relative,'stored':str(target.relative_to(vault.root)),'time':datetime.now(timezone.utc).isoformat()}
    target.parent.mkdir(parents=True,exist_ok=False)
    source.rename(target)
    try:atomic_write(vault.root/'.trash/index.json',json.dumps(items+[item],ensure_ascii=False,indent=2))
    except Exception:target.rename(source);raise
    return identity

def stored_path(vault,item):
    if item.get('backend')=='system':
        from system_trash import stored_path as native_path
        return native_path(vault,item)
    identity=item.get('id','');stored=item.get('stored','');original=item.get('original','')
    if not all(isinstance(value,str) for value in (identity,stored,original)):raise ValueError('Thông tin thùng rác không hợp lệ')
    original_path=Path(original)
    if original_path.is_absolute() or '..' in original_path.parts or original_path.name in ('','.','..'):raise ValueError('Đường dẫn gốc không hợp lệ')
    relative=Path(stored)
    if not re.fullmatch(r'[0-9a-f]{32}',identity) or relative.parts!=('.trash',identity,Path(item.get('original','')).name):
        raise ValueError('Đường dẫn mục trong thùng rác không hợp lệ')
    root=vault.root/'.trash';path=vault.root/relative
    if root.is_symlink() or path.parent.is_symlink() or path.is_symlink():raise ValueError('Không thao tác trên liên kết tượng trưng trong thùng rác')
    if not path.resolve().is_relative_to(root.resolve()):raise ValueError('Mục không nằm trong thùng rác của vault')
    return path

def purge(vault,identity):
    item=next(i for i in entries(vault) if i['id']==identity)
    if item.get('backend')=='system':
        from system_trash import purge as native_purge
        return native_purge(vault,item)
    items=legacy_entries(vault);source=stored_path(vault,item)
    if source.is_dir():shutil.rmtree(source)
    elif source.exists():source.unlink()
    # Keep the index entry on failure, allowing the user to retry.
    atomic_write(vault.root/'.trash/index.json',json.dumps([i for i in items if i['id']!=identity],ensure_ascii=False,indent=2))
    try:source.parent.rmdir()
    except OSError:pass

def restore(vault,identity):
    item=next(i for i in entries(vault) if i['id']==identity)
    vault.require_unlocked(item['original'], include_children=True)
    if item.get('backend')=='system':
        from system_trash import restore as native_restore
        return native_restore(vault,item)
    items=legacy_entries(vault)
    source=stored_path(vault,item);target=vault.folder_path(item['original'])
    if not source.is_relative_to((vault.root/'.trash').resolve()):raise ValueError('Đường dẫn thùng rác không hợp lệ')
    if target.exists():raise FileExistsError('Đường dẫn gốc đã tồn tại. Hãy đổi tên mục hiện có trước khi khôi phục.')
    target.parent.mkdir(parents=True,exist_ok=True);source.rename(target)
    try:atomic_write(vault.root/'.trash/index.json',json.dumps([i for i in items if i['id']!=identity],ensure_ascii=False,indent=2))
    except Exception:target.rename(source);raise
    return item['original']
