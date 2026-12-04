import unittest
from types import SimpleNamespace
from PyQt6.QtCore import QSize
from pipe_preview import pipe_preview

class PipePreviewTests(unittest.TestCase):
    def board(self,links=None):
        return SimpleNamespace(cards={'a.md':SimpleNamespace(title='Tên mới <A>'),'b.md':SimpleNamespace(title='Đích B'),'c.md':SimpleNamespace(title='Ghi chú C')},junctions=SimpleNamespace(_branch_links=links or {}),viewport=lambda:QSize(1000,700))
    def pipe(self,pair=('a.md','b.md'),**kw):return SimpleNamespace(label='Giải thích & ví dụ',data=lambda _:pair,**kw)
    def test_direction_uses_current_titles_and_escapes_markup(self):
        b=self.board();p=self.pipe();text=pipe_preview(b,p)
        self.assertIn('Tên mới &lt;A&gt;',text);self.assertIn('Đích B',text);self.assertIn('Giải thích &amp; ví dụ',text)
        self.assertLess(text.index('Tên mới'),text.index('Đích B'));self.assertNotIn('.md',text)
        b.cards['a.md'].title='Đã đổi tên';self.assertIn('Đã đổi tên',pipe_preview(b,p))
    def test_branch_to_pipe_describes_junction_without_inventing_note_edge(self):
        links={'branch':{'source':{'kind':'note','note':'c.md'},'target':{'kind':'edge','edge':['a.md','b.md']}}}
        text=pipe_preview(self.board(links),self.pipe(branch_id='branch'))
        self.assertIn('Ghi chú C',text);self.assertIn('Nút rẽ trên ống:',text);self.assertIn('Đích B',text)
    def test_nested_and_cyclic_branches_terminate_without_raw_ids(self):
        links={'one':{'source':{'kind':'branch','id':'two'},'target':{'kind':'note','note':'a.md'}},'two':{'source':{'kind':'branch','id':'one'},'target':{'kind':'note','note':'b.md'}}}
        text=pipe_preview(self.board(links),self.pipe(branch_id='one'))
        self.assertIn('Nút rẽ trên nhánh',text);self.assertLess(len(text),4000)
    def test_fallback_and_small_viewport(self):
        b=self.board();b.viewport=lambda:QSize(280,400)
        text=pipe_preview(b,self.pipe(('missing.md','b.md')))
        self.assertIn('width="240"',text);self.assertIn('<b>missing</b>',text)
