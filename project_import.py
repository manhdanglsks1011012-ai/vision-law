"""Exchange a single Vision Law project as a portable ZIP."""
import json
import os
import shutil
import stat
import tempfile
import uuid
from pathlib import Path, PurePosixPath
from zipfile import ZIP_DEFLATED, ZipFile

from boards import Boards
from portable_refs import remap, split_references, read_manifest
from storage import Vault, remap_board_paths, rewrite_note_links

CONTENT = {'.md', '.vlaw'}
IMAGES = {'.png', '.jpg', '.jpeg', '.gif', '.webp', '.bmp', '.svg'}
ROOT_GUIDES = {'readme.md', 'muc-luc.md', 'changelog.md', 'contributing.md'}
PROJECT_MANIFEST = 'vision-law-project.json'


def read_board(text, name):
    payload = json.loads(text)
    if (not isinstance(payload, dict) or payload.get('format') != 'vision-law-board'
            or payload.get('version') != 1):
        raise ValueError('Tệp bảng không được hỗ trợ: ' + name)
    Boards.validate(payload.get('board'))
    return payload


def export_project(vault, folder, zip_path):
    """Rebase project paths in the ZIP only, including referenced vault images."""
    root = vault.folder_path(folder)
    name = root.name
    Vault.validate_name(name)
    if root == vault.root or root != vault.root / folder or not root.is_dir():
        raise ValueError('Hãy chọn một thư mục dự án trong vault.')
    paths = {}
    for file in sorted(root.rglob('*')):
        relative = file.relative_to(root)
        if (any(part.startswith('.') or part == '__MACOSX' for part in relative.parts)
                or file.is_symlink() or not file.is_file()
                or file.suffix.lower() not in CONTENT | IMAGES):
            continue
        paths[str(file.relative_to(vault.root))] = str(Path(name) / relative)
    sources = list(paths)
    notes = [path for path in sources if Path(path).suffix.lower() == '.md']
    boards = [path for path in sources if Path(path).suffix.lower() == '.vlaw']
    if not notes and not boards:
        raise ValueError('Thư mục chưa có ghi chú hoặc bảng để nén.')

    missing = set()
    def mapped(path):
        if path in paths:
            return paths[path]
        image = Path(path)
        if (image.suffix.lower() in IMAGES and not image.is_absolute()
                and not any(part.startswith('.') or part == '__MACOSX' for part in image.parts)):
            file = vault.root / image
            if file.is_file() and file.resolve() == file:
                if image.parts[0] == '_attachments':
                    image = image.relative_to('_attachments')
                target = Path(name) / '_attachments' / image
                if str(target) in paths.values():
                    raise ValueError('Trùng đường dẫn ảnh đính kèm: ' + path)
                paths[path] = str(target)
                return paths[path]
        if path.startswith(folder + '/'):
            return name + path[len(folder):]
        return path

    destination = Path(zip_path)
    if destination.suffix.lower() != '.zip':
        raise ValueError('Hãy chọn tên tệp có đuôi .zip.')
    with tempfile.TemporaryDirectory(dir=destination.parent, prefix='.vision-law-export-') as temp:
        output = Path(temp) / 'project.zip'
        with ZipFile(output, 'w', compression=ZIP_DEFLATED) as archive:
            archive.writestr(PROJECT_MANIFEST, json.dumps(
                {'format': 'vision-law-project', 'version': 1, 'folder': name},
                ensure_ascii=False))
            for path in notes:
                text = vault.read(path)[0]
                split_references(text)
                text = rewrite_note_links(vault, text, path, notes, mapped)
                archive.writestr(paths[path], remap(text, mapped))
            for path in boards:
                payload = read_board((vault.root / path).read_text(encoding='utf-8-sig'), path)
                board = payload['board']
                missing.update(key for key in board['positions'] if key not in paths)
                remap_board_paths(board, mapped)
                Boards.validate(board)
                archive.writestr(paths[path], json.dumps(payload, ensure_ascii=False, indent=2))
            for path, target in paths.items():
                if Path(path).suffix.lower() in IMAGES:
                    archive.write(vault.root / path, target)
        with ZipFile(output) as archive:
            package_layout(archive, destination.stem)
        os.replace(output, destination)
    return len(notes), len(boards), len(missing)


def archive_files(archive):
    """Validate archive members before writing anything into the vault."""
    files = {}
    total = 0
    for info in archive.infolist():
        path = PurePosixPath(info.filename)
        if (path.is_absolute() or '..' in path.parts or '\\' in info.filename
                or any(':' in part for part in path.parts)
                or stat.S_ISLNK(info.external_attr >> 16)):
            raise ValueError('ZIP chứa đường dẫn không an toàn.')
        if info.is_dir() or any(part.startswith('.') or part == '__MACOSX' for part in path.parts):
            continue
        if path.suffix.lower() not in CONTENT | IMAGES:
            continue
        if path.suffix.lower() in CONTENT:
            path = path.with_suffix(path.suffix.lower())
        if path in files:
            raise ValueError('ZIP có tệp trùng đường dẫn.')
        total += info.file_size
        if len(files) >= 20000 or total > 512 * 1024**2:
            raise ValueError('Dự án quá lớn để nhập (tối đa 20.000 tệp, 512 MiB sau giải nén).')
        files[path] = info
    return files


def project_layout(files, zip_name):
    roots = {path.parts[0] for path in files}
    wrapper = next(iter(roots)) if len(roots) == 1 else ''
    has_guide = any(len(path.parts)==2 and path.name.casefold() in ROOT_GUIDES for path in files)
    if wrapper and all(len(path.parts)>1 for path in files) and (
            wrapper.endswith(('-main','-master')) or has_guide or wrapper==zip_name):
        files = {path.relative_to(wrapper):info for path,info in files.items()}
        zip_name = wrapper.removesuffix('-main').removesuffix('-master')
    content = [path for path in files if path.suffix.lower() in CONTENT]
    if any(len(path.parts)>1 for path in content):
        content = [path for path in content if len(path.parts)>1 or path.name.casefold() not in ROOT_GUIDES]
    if not content:
        raise ValueError('ZIP không chứa ghi chú Markdown hoặc bảng Vision Law.')
    roots = {path.parts[0] for path in content if len(path.parts)>1}
    folder = next(iter(roots)) if len(roots)==1 and all(len(path.parts)>1 for path in content) else ''
    name = folder or zip_name.removesuffix('-main').removesuffix('-master')
    Vault.validate_name(name)
    selected = set(content)
    selected.update(path for path in files if path.suffix.lower() in IMAGES
                    and (len(path.parts)>1 or not folder))
    return name, folder, {path:files[path] for path in sorted(selected)}


def package_layout(archive, zip_name):
    files = archive_files(archive)
    if PROJECT_MANIFEST not in archive.namelist():
        return project_layout(files, zip_name)
    info = archive.getinfo(PROJECT_MANIFEST)
    if info.file_size > 8192 or archive.namelist().count(PROJECT_MANIFEST) != 1:
        raise ValueError('Thông tin dự án ZIP không hợp lệ.')
    manifest = json.loads(archive.read(info))
    if (not isinstance(manifest, dict) or manifest.get('format') != 'vision-law-project'
            or manifest.get('version') != 1 or not isinstance(manifest.get('folder'), str)):
        raise ValueError('Định dạng dự án Vision Law không được hỗ trợ.')
    name = manifest['folder']
    Vault.validate_name(name)
    if (any(len(path.parts) < 2 or path.parts[0] != name for path in files)
            or not any(path.suffix in CONTENT for path in files)):
        raise ValueError('Cấu trúc ZIP không khớp với thư mục dự án.')
    return name, name, files


def import_project(vault, zip_path, existing_ids):
    """Build and validate a complete project in a hidden staging directory."""
    zip_path = Path(zip_path)
    with ZipFile(zip_path) as archive:
        name, folder, files = package_layout(archive, zip_path.stem)
        standardized = PROJECT_MANIFEST in archive.namelist()
        destination = name
        number = 2
        while (vault.root/destination).exists() or (vault.root/destination).is_symlink() or vault.is_locked(destination):
            destination = f'{name} ({number})'
            number += 1
        vault.require_unlocked(destination, include_children=True)
        paths = {}
        for path in files:
            relative = path.relative_to(folder) if folder and path.parts[0]==folder else path
            paths[str(path)] = str(PurePosixPath(destination)/relative)
        if len(set(paths.values()))!=len(paths):
            raise ValueError('Các tệp trong ZIP trùng vị trí sau khi sắp xếp.')

        notes = [path for path in paths if path.endswith('.md')]
        aliases = {}
        for path in paths:
            if not standardized and folder and path.startswith(folder+'/'):
                aliases[path[len(folder)+1:]] = paths[path]
        board_ids = []
        missing = set()
        used_ids = set(existing_ids)
        internal = vault.root/'.vision-law'
        internal.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=internal,prefix='import-') as temp:
            stage = Path(temp)
            def mapped(path):
                return paths.get(path,aliases.get(path,path))

            def board_path(path):
                if path in paths or path in aliases:
                    return mapped(path)
                if folder and path.startswith(folder+'/'):
                    return str(PurePosixPath(destination)/path[len(folder)+1:])
                if standardized:
                    return path
                return str(PurePosixPath(destination)/path)

            for path,info in files.items():
                target = stage/paths[str(path)]
                target.parent.mkdir(parents=True,exist_ok=True)
                with archive.open(info) as source, target.open('xb') as output:
                    shutil.copyfileobj(source,output)
                if path.suffix=='.md':
                    text = target.read_text(encoding='utf-8-sig')
                    split_references(text)
                    read_manifest(text)
                    text = rewrite_note_links(vault,text,str(path),notes,mapped)
                    target.write_text(remap(text,mapped),encoding='utf-8')
                elif path.suffix=='.vlaw':
                    payload = read_board(target.read_text(encoding='utf-8-sig'), path.name)
                    board = payload.get('board')
                    if board['id'] in used_ids:
                        board['id'] = uuid.uuid4().hex
                    used_ids.add(board['id'])
                    board_ids.append(board['id'])
                    board['name'] = target.stem
                    missing.update(key for key in board['positions'] if key not in paths and key not in aliases)
                    remap_board_paths(board,board_path)
                    Boards.validate(board)
                    target.write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding='utf-8')
            final = vault.root/destination
            if final.exists() or final.is_symlink():
                raise FileExistsError('Thư mục đích đã tồn tại.')
            (stage/destination).rename(final)
    return destination, board_ids, len(notes), len(missing)
