import os,unittest
from unittest.mock import patch
import launch_live

class LiveLauncherTests(unittest.TestCase):
    def test_launch_uses_daily_profile_without_test_clone(self):
        with patch.dict(os.environ,{'VISION_LAW_TEST_ROOT':'/tmp/old-test','VISION_LAW_DESKTOP_XDG':'{}'}),patch('app.main') as run:
            launch_live.main();run.assert_called_once()
            self.assertNotIn('VISION_LAW_TEST_ROOT',os.environ)
            self.assertNotIn('VISION_LAW_DESKTOP_XDG',os.environ)
