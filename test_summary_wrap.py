import unittest
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from summary_edit import SummaryEdit

class SummaryWrapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def test_long_summary_wraps_and_grows_without_inserting_newlines(self):
        text='Câu hỏi: '+('Trình bày và phân tích nguyên tắc bảo đảm quyền. '*12)
        field=SummaryEdit(text);self.addCleanup(field.close);field.setTextMargins(24,0,24,0);field.resize(350,field.height());field.show();self.app.processEvents()
        self.assertGreater(field.document().firstBlock().layout().lineCount(),1);self.assertEqual(field.text(),text);self.assertNotIn('\n',field.text())
        self.assertEqual(field.horizontalScrollBarPolicy(),Qt.ScrollBarPolicy.ScrollBarAlwaysOff);height=field.height()
        field.resize(800,height);self.app.processEvents();self.assertLess(field.height(),height);self.assertEqual(field.text(),text)
        field.setText('Mô tả ngắn');self.app.processEvents();self.assertLess(field.height(),height)
    def test_programmatic_blocked_signal_update_still_resizes(self):
        field=SummaryEdit('Short');self.addCleanup(field.close);field.resize(300,field.height());field.show();self.app.processEvents();before=field.height()
        field.blockSignals(True);field.setText('Nội dung mô tả dài. '*50);field.blockSignals(False);self.app.processEvents()
        self.assertGreater(field.height(),before);self.assertEqual(field.text(),'Nội dung mô tả dài. '*50)
