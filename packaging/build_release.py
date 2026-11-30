"""Package an already-built PyInstaller onedir; never includes personal vaults."""
from pathlib import Path
import shutil,subprocess,tarfile,hashlib,json,platform,tempfile
ROOT=Path(__file__).resolve().parents[1]
import sys
sys.path.insert(0,str(ROOT))
from version import VERSION
OUT=ROOT/'release'
if subprocess.check_output(['git','status','--porcelain'],cwd=ROOT,text=True).strip():
    raise RuntimeError('Commit the reviewed source before packaging; source archive must match the binary.')
NAME=f'vision-law-{VERSION}-linux-x86_64'
def copy(a,b):
    b.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(a,b)
workspace=tempfile.TemporaryDirectory(prefix='stage-'+VERSION+'-',dir=OUT)
stage=Path(workspace.name)/NAME
stage.mkdir(parents=True,exist_ok=True)
shutil.copytree(ROOT/'build-dist/vision-law',stage/'app',dirs_exist_ok=True)
for name in ('install-user.sh','uninstall-user.sh'):copy(ROOT/'packaging'/name,stage/name)
shutil.copytree(ROOT/'docs',stage/'docs',dirs_exist_ok=True)
for name in ('LICENSE','THIRD_PARTY.md','README.md'):copy(ROOT/name,stage/name)
notices=stage/'THIRD-PARTY';notices.mkdir(exist_ok=True)
for name in ('python3-pyqt6','libqt6core6t64','libqt6gui6','libqt6widgets6'):
    source=Path('/usr/share/doc')/name/'copyright'
    if source.exists():copy(source,notices/(name+'-copyright'))
provenance=json.loads((ROOT/'docs/BUNDLED-SOURCES.json').read_text())
for package in provenance['packages']:
    original=Path(package['copyright_file'])
    if not original.exists():raise RuntimeError('Missing copyright: '+str(original))
    copy(original,notices/(package['binary_package'].replace(':','_')+'-copyright'))
for name in ('GPL-3','LGPL-3','LGPL-2.1','GPL-2'):
    source=Path('/usr/share/common-licenses')/name
    if source.exists():copy(source,notices/name)
for folder in (ROOT/'.build-venv/lib').glob('python*/site-packages/*dist-info'):
    for file in folder.rglob('*'):
        if file.is_file() and ('license' in file.name.lower() or file.name=='COPYING.txt'):
            copy(file,notices/folder.name/file.relative_to(folder))
copy(Path('/usr/share/doc/python3.14/copyright'),notices/'python-copyright')
manifest={'version':VERSION,'platform':platform.platform(),'python':platform.python_version(),'PyQt6':'6.10.2','Qt':'6.10.2','PyInstaller':'6.22.3','architecture':'x86_64','source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()}
(stage/'BUILD-INFO.json').write_text(json.dumps(manifest,indent=2)+'\n')
source=OUT/f'vision-law-{VERSION}-source.tar.gz'
files=subprocess.check_output(['git','ls-files'],cwd=ROOT,text=True).splitlines()
for name in files:
    if any(part in ('.test-profile','demo-vault','.env','.git','release','build-dist','.build-venv') for part in Path(name).parts):
        raise RuntimeError('Private/generated path tracked in source: '+name)
with tarfile.open(source,'w:gz',compresslevel=6) as archive:
    for name in files:archive.add(ROOT/name,arcname=f'vision-law-{VERSION}-source/'+name)
copy(source,stage/source.name)
portable=OUT/(NAME+'.tar.gz')
with tarfile.open(portable,'w:gz',compresslevel=6) as archive:archive.add(stage,arcname=NAME)
debroot=Path(workspace.name)/'deb-root';debroot.mkdir(exist_ok=True)
shutil.copytree(stage/'app',debroot/'opt/vision-law',dirs_exist_ok=True)
copy(ROOT/'packaging/vision-law.desktop',debroot/'usr/share/applications/vision-law.desktop')
copy(ROOT/'assets/vision-law.svg',debroot/'usr/share/icons/hicolor/scalable/apps/vision-law.svg')
shutil.copytree(stage/'docs',debroot/'usr/share/doc/vision-law',dirs_exist_ok=True)
shutil.copytree(notices,debroot/'usr/share/doc/vision-law/THIRD-PARTY',dirs_exist_ok=True)
for name in ('LICENSE','THIRD_PARTY.md'):copy(ROOT/name,debroot/'usr/share/doc/vision-law'/name)
copy(source,debroot/'usr/share/doc/vision-law'/source.name)
control=debroot/'DEBIAN/control';control.parent.mkdir(exist_ok=True)
control.write_text(f'''Package: vision-law
Version: {VERSION}
Section: editors
Priority: optional
Architecture: amd64
Maintainer: Vision law <vision-law@localhost>
Depends: libc6 (>= 2.43), libgl1, libegl1, libxkbcommon0, libfontconfig1, libx11-6
Description: Local Markdown notes and knowledge circuit boards
 Desktop application with independent Markdown vaults and named boards.
''')
deb=OUT/f'vision-law_{VERSION}_amd64.deb'
subprocess.run(['dpkg-deb','--build','--root-owner-group','--threads-max=2','-Zgzip','-z6',str(debroot),str(deb)],check=True)
with (OUT/'SHA256SUMS').open('w') as f:
    for file in (portable,deb,source):f.write(hashlib.sha256(file.read_bytes()).hexdigest()+'  '+file.name+'\n')
print('Built:',portable,deb,source,sep='\n')
