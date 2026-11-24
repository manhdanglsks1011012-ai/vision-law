"""Run the development app with independent settings and copied vaults."""
import os,sys
from pathlib import Path
base=Path(os.environ.get('VISION_LAW_TEST_ROOT',str(Path(__file__).resolve().parent/'.test-profile'))).resolve()
base.mkdir(exist_ok=True)
os.environ['VISION_LAW_TEST_ROOT']=str(base)
os.environ['XDG_CONFIG_HOME']=str(base/'config')
os.environ['XDG_DATA_HOME']=str(base/'data')
os.environ['XDG_CACHE_HOME']=str(base/'cache')
from test_profile import isolated_vault
if len(sys.argv)==1:
    from preferences import Preferences
    # Read production configuration only; no writes to it.
    from PyQt6.QtCore import QSettings
    production=QSettings(str(Path.home()/'.config/VisionLaw/VisionLaw.conf'),QSettings.Format.IniFormat)
    recent=Preferences().get('recent_vaults',[]) or production.value('recent_vaults',[],type=list)
    source=next((Path(v) for v in recent if Path(v).is_dir()),None)
    if source:sys.argv.append(str(isolated_vault(source)))
from app import main
main()
