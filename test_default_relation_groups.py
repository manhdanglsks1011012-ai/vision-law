import tempfile,unittest
from PyQt6.QtWidgets import QApplication,QPushButton
from unittest.mock import patch
from app import Window
from storage import Vault
from relation_types import ensure_categories,DEFAULT_CATEGORIES,NEUTRAL_COLOR

class DefaultRelationGroupTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])
    def test_existing_custom_ids_and_assignments_are_preserved_without_duplicates(self):
        board={'relation_categories':[{'id':'q-old','name':'Câu hỏi','color':'#123456'},{'id':'custom','name':'Nhóm riêng'},{'id':'next-old','name':'Đi tiếp'}],'edge_categories':{'A.md\nB.md':['q-old','next-old']}}
        ensure_categories(board);ensure_categories(board)
        self.assertEqual([g['name'] for g in board['relation_categories']],['Đi tiếp','Nhóm riêng','Câu hỏi'])
        self.assertEqual(board['relation_categories'][0]['id'],'next-old');self.assertEqual(board['relation_categories'][-1]['id'],'q-old');self.assertEqual(board['edge_categories']['A.md\nB.md'],['q-old','next-old'])
    def test_both_sides_have_next_first_and_question_last(self):
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a=v.create('A');w=Window(root);w.show();w.edit(a)
            try:
                doc=w.documents[a]
                for side in ('in','out'):
                    layout=doc.panels[side][1].layout();names=[]
                    for i in range(layout.count()):
                        widget=layout.itemAt(i).widget()
                        if widget and widget.objectName()=='relationGroup':names.append(widget.findChildren(QPushButton)[0].toolTip())
                    self.assertEqual(names[0],'Đi tiếp');self.assertEqual(names[-2],'Câu hỏi');self.assertEqual(names[-1],'Chưa phân loại')
            finally:w.close()

    def test_default_colors_are_distinct_and_new_custom_group_is_gray(self):
        self.assertEqual(len({c['color'] for c in DEFAULT_CATEGORIES}),len(DEFAULT_CATEGORIES))
        with tempfile.TemporaryDirectory() as root:
            v=Vault(root);a=v.create('A');w=Window(root);w.show();w.edit(a)
            try:
                doc=w.documents[a]
                with patch('dossier.QInputDialog.getText',return_value=('Nhóm riêng mới',True)):doc.add_group('out')
                group=next(c for c in doc.config('out') if c['name']=='Nhóm riêng mới');self.assertEqual(group['color'],NEUTRAL_COLOR)
                board={'relation_categories':[{'id':'old','name':'Đi tiếp','color':'#b69af3'},{'id':'q','name':'Câu hỏi','color':'#b69af3'}]};ensure_categories(board)
                self.assertNotEqual(board['relation_categories'][0]['color'],board['relation_categories'][-1]['color'])
            finally:w.close()
