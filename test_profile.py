"""Isolate test configuration and clone any external vault before opening it."""
import os,json,hashlib,shutil
from pathlib import Path

def root():
    value=os.environ.get('VISION_LAW_TEST_ROOT')
    return Path(value).resolve() if value else None

def isolated_vault(source):
    base=root()
    source=Path(source).resolve()
    if base is None:return source
    vaults=base/'vaults';vaults.mkdir(parents=True,exist_ok=True)
    if source.is_relative_to(vaults):return source
    if not source.is_dir():raise ValueError('Vault không tồn tại')
    key=hashlib.sha256(str(source).encode()).hexdigest()[:10]
    target=vaults/(source.name+'-test-'+key)
    if target.exists():return target
    # Never follow symlinks into the original vault or external locations.
    def ignore(directory,names):
        return [n for n in names if (Path(directory)/n).is_symlink() or n=='vault.lock']
    temporary=target.with_name(target.name+'.copying')
    if temporary.exists():shutil.rmtree(temporary)
    shutil.copytree(source,temporary,ignore=ignore)
    (temporary/'.vision-law').mkdir(exist_ok=True)
    (temporary/'.vision-law/test-copy.json').write_text(json.dumps({'source':str(source),'independent':True},ensure_ascii=False))
    temporary.rename(target)
    return target
