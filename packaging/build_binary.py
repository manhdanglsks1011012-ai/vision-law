"""Freeze every runtime module, including modules loaded through __import__."""
from pathlib import Path
import os
import PyInstaller.__main__
ROOT=Path(__file__).resolve().parents[1]
os.chdir(ROOT)
modules=sorted(p.stem for p in ROOT.glob('*.py') if (not p.name.startswith('test_') or p.name=='test_profile.py') and p.name not in ('launch.py','launch_test.py'))
args=['--noconfirm','--clean','--onedir','--name','vision-law','--add-data','assets:assets','--hidden-import','PyQt6.QtSvg','--exclude-module','tkinter','--exclude-module','unittest','--distpath','build-dist','--workpath','build-work']
for name in modules:args.extend(['--hidden-import',name])
PyInstaller.__main__.run(args+['launch.py'])
