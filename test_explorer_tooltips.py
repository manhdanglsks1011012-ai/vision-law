import unittest
from PyQt6.QtWidgets import QApplication
from explorer import ExplorerItem,NOTE,BOARD,FOLDER

class ExplorerTooltipTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def test_note_tooltip_uses_full_name_and_updates_after_rename(self):
        name='Biện pháp bảo đảm bằng quyền tài sản thường được sử dụng trong biện pháp thế chấp'
        item=ExplorerItem([name]);item.setData(0,NOTE,'Luật dân sự/Ghi chú/'+name+'.md')
        item.setToolTip(0,'Luật dân sự/Ghi chú/'+name+'.md')
        self.assertEqual(item.toolTip(0),'<qt>'+name+'</qt>')
        item.setText(0,'Tên mới');self.assertEqual(item.toolTip(0),'<qt>Tên mới</qt>')
    def test_board_title_and_special_characters(self):
        item=ExplorerItem(['Bảng <A> & B']);item.setData(0,BOARD,'board-id')
        self.assertEqual(item.toolTip(0),'<qt>Bảng &lt;A&gt; &amp; B</qt>')
    def test_folder_keeps_existing_hover_information(self):
        item=ExplorerItem(['Chương I']);item.setData(0,FOLDER,'Luật/Chương I')
        self.assertIn('Chương I',item.toolTip(0));self.assertIn('Luật/Chương I',item.toolTip(0))
