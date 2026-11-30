"""Native Qt trash moves; Linux trash browsing scoped to one vault only."""
import configparser,hashlib,os,shutil,sys,uuid
from pathlib import Path
from urllib.parse import unquote
from PyQt6.QtCore import QFile,QStandardPaths


def locations(vault):
    if not sys.platform.startswith('linux'):return []
    home=Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.GenericDataLocation))/'Trash'
    result=[(home,home.parent)];top=vault.root
    while top.parent!=top and top.parent.stat().st_dev==top.stat().st_dev:top=top.parent
    shared=top/'.Trash'
    if shared.is_dir() and not shared.is_symlink() and shared.stat().st_mode&0o1000:result.append((shared/str(os.getuid()),top))
    result.append((top/('.Trash-'+str(os.getuid())),top))
    unique={}
    for root,mount in result:unique.setdefault(str(root),(root,mount))
    return list(unique.values())


def usable(root):
    return (root.is_dir() and not root.is_symlink() and root.stat().st_uid==os.getuid()
            and (root/'files').is_dir() and not (root/'files').is_symlink()
            and (root/'info').is_dir() and not (root/'info').is_symlink())


def identity(root,name):return 'system:'+hashlib.sha256((str(root)+'\0'+name).encode('utf-8')).hexdigest()


def read_entry(vault,root,mount,info):
    if info.is_symlink():return None
    name=info.name.removesuffix('.trashinfo')
    if name in ('','.','..'):return None
    parser=configparser.ConfigParser(interpolation=None);parser.read_string(info.read_text(encoding='utf-8'))
    section=parser['Trash Info'];original=Path(unquote(section['Path']))
    if not original.is_absolute():
        if mount is None or '..' in original.parts:return None
        original=mount/original
    if '..' in original.parts or not original.is_relative_to(vault.root) or original==vault.root:return None
    relative=str(original.relative_to(vault.root));vault.folder_path(relative)
    stored=root/'files'/name
    if not stored.exists() and not stored.is_symlink():return None
    return {'id':identity(root,name),'backend':'system','original':relative,'stored':str(stored),'trash_root':str(root),'time':section.get('DeletionDate','')}


def entries(vault):
    result=[]
    for root,mount in locations(vault):
        if not usable(root):continue
        for info in (root/'info').glob('*.trashinfo'):
            try:
                item=read_entry(vault,root,mount,info)
                if item:result.append(item)
            except (OSError,ValueError,KeyError,configparser.Error):continue
    return sorted(result,key=lambda item:item['time'])


def native_move(source):return QFile.moveToTrash(str(source))


def move(vault,relative):
    source=vault.folder_path(relative)
    if (vault.root/relative).is_symlink() or source==vault.root or not source.exists():raise ValueError('Không thể chuyển mục này vào thùng rác')
    ok,path=native_move(source)
    if not ok:raise OSError('Không chuyển được vào thùng rác của máy. Tệp chưa bị xóa; hãy kiểm tra quyền truy cập hoặc thiết bị lưu trữ.')
    if path:
        stored=Path(path);return identity(stored.parent.parent,stored.name)
    return 'system:'+uuid.uuid4().hex


def stored_path(vault,item):
    root=Path(item.get('trash_root',''));path=Path(item.get('stored',''))
    allowed={str(candidate):mount for candidate,mount in locations(vault)}
    if str(root) not in allowed or not usable(root) or path.name in ('','.','..') or path.parent!=root/'files' or item.get('id')!=identity(root,path.name):raise ValueError('Đường dẫn thùng rác hệ thống không hợp lệ')
    if path.is_symlink():raise ValueError('Không thao tác trên liên kết tượng trưng trong thùng rác')
    # Re-read native metadata rather than trusting cached UI rows.
    current=read_entry(vault,root,allowed[str(root)],root/'info'/(path.name+'.trashinfo'))
    if current is None or current['original']!=item['original']:raise ValueError('Mục đã thay đổi hoặc không còn trong thùng rác của máy')
    return path


def restore(vault,item):
    source=stored_path(vault,item);target=vault.folder_path(item['original']);info=source.parent.parent/'info'/(source.name+'.trashinfo')
    if target.exists() or target.is_symlink():raise FileExistsError('Đường dẫn gốc đã tồn tại. Hãy đổi tên mục hiện có trước khi khôi phục.')
    target.parent.mkdir(parents=True,exist_ok=True);shutil.move(str(source),str(target))
    try:info.unlink()
    except Exception:shutil.move(str(target),str(source));raise
    return item['original']


def purge(vault,item):
    source=stored_path(vault,item);info=source.parent.parent/'info'/(source.name+'.trashinfo')
    if source.is_dir():shutil.rmtree(source)
    else:source.unlink()
    info.unlink()
