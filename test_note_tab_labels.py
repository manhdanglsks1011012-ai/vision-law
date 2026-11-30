import unittest,tempfile
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication,QStyleOptionTab
from app import Window
from storage import Vault
from theme import STYLE

class NoteTabLabelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def test_long_titles_keep_their_prefix(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root)
            names=[v.create('Điều '+str(n)+'. Quyền và nghĩa vụ của người được thi hành án dân sự với tiêu đề rất dài') for n in (5,6)]
            w=Window(root);w.setStyleSheet(STYLE);w.show()
            try:
                for name in names:w.edit(name)
                self.app.processEvents();bar=w.desk.groups[0].left.tabBar()
                self.assertEqual(bar.elideMode(),Qt.TextElideMode.ElideRight)
                for i in range(bar.count()):
                    option=QStyleOptionTab();bar.initStyleOption(option,i)
                    self.assertTrue(option.text.startswith('Điều '+str(i+5)+'.'),repr(option.text))
                    self.assertTrue(option.text.endswith('…'),repr(option.text))
                    self.assertTrue(bar.tabToolTip(i).startswith('Điều '+str(i+5)+'.'))
            finally:w.close()
