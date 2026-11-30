"""Open URLs using desktop defaults, outside the isolated test XDG profile."""
import os,json,sys,shutil
from PyQt6.QtCore import QProcess,QProcessEnvironment
from PyQt6.QtGui import QDesktopServices
XDG_KEYS=('XDG_CONFIG_HOME','XDG_DATA_HOME','XDG_CACHE_HOME')

def desktop_environment():
    env=QProcessEnvironment.systemEnvironment()
    try:original=json.loads(os.environ.get('VISION_LAW_DESKTOP_XDG','{}'))
    except (ValueError,TypeError):original={}
    if not isinstance(original,dict):original={}
    for key in XDG_KEYS:
        if key not in original:continue
        if original[key] is None:env.remove(key)
        elif isinstance(original[key],str):env.insert(key,original[key])
    return env

def open_external(url):
    if url.scheme().lower() not in ('http','https','mailto'):return False
    if sys.platform.startswith('linux') and os.environ.get('VISION_LAW_DESKTOP_XDG') and shutil.which('xdg-open'):
        process=QProcess();process.setProcessEnvironment(desktop_environment());process.setProgram(shutil.which('xdg-open'));process.setArguments([url.toString()])
        process.setStandardOutputFile(QProcess.nullDevice());process.setStandardErrorFile(QProcess.nullDevice())
        started,_=process.startDetached()
        if started:return True
    return QDesktopServices.openUrl(url)
