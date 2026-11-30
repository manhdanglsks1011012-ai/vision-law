import os,json,unittest
from unittest.mock import patch,MagicMock
from PyQt6.QtCore import QUrl
from browser_launcher import desktop_environment,open_external
class BrowserLauncherTests(unittest.TestCase):
    def test_restores_only_desktop_xdg_without_changing_test_environment(self):
        values={'XDG_CONFIG_HOME':'/tmp/test-config','XDG_DATA_HOME':'/tmp/test-data','VISION_LAW_TEST_ROOT':'/tmp/test-vault','VISION_LAW_DESKTOP_XDG':json.dumps({'XDG_CONFIG_HOME':'/home/example/.config','XDG_DATA_HOME':None,'XDG_CACHE_HOME':None})}
        with patch.dict(os.environ,values):
            env=desktop_environment();self.assertEqual(env.value('XDG_CONFIG_HOME'),'/home/example/.config');self.assertFalse(env.contains('XDG_DATA_HOME'));self.assertEqual(os.environ['XDG_CONFIG_HOME'],'/tmp/test-config');self.assertEqual(os.environ['VISION_LAW_TEST_ROOT'],'/tmp/test-vault')
    def test_linux_dispatch_uses_argument_list_and_real_profile(self):
        with patch.dict(os.environ,{'VISION_LAW_DESKTOP_XDG':'{}'}),patch('browser_launcher.sys.platform','linux'),patch('browser_launcher.shutil.which',return_value='/usr/bin/xdg-open'),patch('browser_launcher.QProcess') as cls:
            cls.return_value.startDetached.return_value=(True,123)
            self.assertTrue(open_external(QUrl('https://example.com/?a=1&b=2')));cls.return_value.setArguments.assert_called_once_with(['https://example.com/?a=1&b=2'])
    def test_qt_fallback_and_blocked_schemes(self):
        with patch.dict(os.environ,{'VISION_LAW_DESKTOP_XDG':''}),patch('browser_launcher.QDesktopServices.openUrl',return_value=True) as opening:
            self.assertTrue(open_external(QUrl('https://example.com')));self.assertFalse(open_external(QUrl('javascript:alert(1)')));opening.assert_called_once()
