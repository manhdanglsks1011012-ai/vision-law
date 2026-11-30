import tempfile,unittest,shutil,json,os,subprocess,sys
from pathlib import Path
from unittest.mock import patch
from urllib.parse import quote
from datetime import datetime
from storage import Vault
from trash import move,entries,restore,purge,stored_path,_local_move


class TrashSandbox:
    """No tests write into the user's actual desktop trash."""
    def __enter__(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)/'Trash'
        for name in ('files','info'):(self.root/name).mkdir(parents=True,exist_ok=True)
        self.paths=patch('system_trash.locations',return_value=[(self.root,self.root.parent)]);self.paths.start()
        self.moves=patch('system_trash.native_move',side_effect=self.move);self.moves.start();return self
    def __exit__(self,*args):self.moves.stop();self.paths.stop();self.temp.cleanup()
    def move(self,name):
        source=Path(name);target=self.root/'files'/source.name;index=1
        while target.exists():target=self.root/'files'/(source.name+'.'+str(index));index+=1
        shutil.move(str(source),str(target));(self.root/'info'/(target.name+'.trashinfo')).write_text('[Trash Info]\nPath='+quote(str(source))+'\nDeletionDate='+datetime.now().isoformat(timespec='seconds')+'\n')
        return True,str(target)


class SystemTrashTests(unittest.TestCase):
    def setUp(self):self.sandbox=TrashSandbox();self.sandbox.__enter__();self.temp=tempfile.TemporaryDirectory();self.v=Vault(self.temp.name)
    def tearDown(self):self.sandbox.__exit__();self.temp.cleanup()
    def test_native_move_folder_restore_and_external_removal(self):
        self.v.create_folder('Luật');note=self.v.create('Điều 42','Luật');identity=move(self.v,'Luật');items=entries(self.v)
        self.assertEqual(items[0]['id'],identity);self.assertEqual(items[0]['backend'],'system');self.assertTrue(stored_path(self.v,items[0]).is_dir());self.assertFalse((self.v.root/'.trash').exists())
        restore(self.v,identity);self.assertTrue(self.v.path(note).exists());self.assertFalse(entries(self.v))
        identity=move(self.v,note);item=entries(self.v)[0];stored=stored_path(self.v,item)
        stored.unlink();(self.sandbox.root/'info'/(stored.name+'.trashinfo')).unlink();self.assertFalse(entries(self.v))
    def test_no_cross_vault_items_or_permanent_deletes(self):
        a=self.v.create('A');identity=move(self.v,a)
        with tempfile.TemporaryDirectory() as other:
            other_vault=Vault(other);b=other_vault.create('B');move(other_vault,b)
            self.assertEqual(len(entries(self.v)),1);purge(self.v,identity);self.assertFalse(entries(self.v));self.assertEqual(len(entries(other_vault)),1)
    def test_conflicts_duplicates_and_legacy_access(self):
        a=self.v.create('A');first=move(self.v,a);self.v.create('A');second=move(self.v,a)
        self.assertNotEqual(first,second);self.assertEqual(len(entries(self.v)),2)
        self.v.create('A')
        with self.assertRaises(FileExistsError):restore(self.v,first)
        self.assertEqual(len(entries(self.v)),2)
        b=self.v.create('Old');legacy=_local_move(self.v,b);self.assertEqual(len(entries(self.v)),3);restore(self.v,legacy);self.assertTrue(self.v.path(b).exists())
    def test_failure_keeps_live_file_and_forged_path_rejected(self):
        a=self.v.create('A')
        with patch('system_trash.native_move',return_value=(False,'')):
            with self.assertRaises(OSError):move(self.v,a)
        self.assertTrue(self.v.path(a).exists());move(self.v,a);item=entries(self.v)[0]
        with self.assertRaises(ValueError):stored_path(self.v,{**item,'stored':str(self.v.root/'something')})
        from system_trash import identity
        bad={**item,'stored':str(self.sandbox.root/'files'/'..'),'id':identity(self.sandbox.root,'..')}
        with self.assertRaises(ValueError):stored_path(self.v,bad)
        info=self.sandbox.root/'info'/'...trashinfo';info.write_text('[Trash Info]\nPath='+quote(str(self.v.root/'A.md'))+'\nDeletionDate=2026-11-27T12:00:00\n')
        self.assertEqual(len(entries(self.v)),1)
    def test_real_qt_move_uses_isolated_linux_system_trash(self):
        # A separate process keeps Qt's cached XDG paths isolated as well.
        with tempfile.TemporaryDirectory() as data:
            env={**os.environ,'XDG_DATA_HOME':data,'QT_QPA_PLATFORM':'offscreen'}
            code="""from pathlib import Path
from storage import Vault
from trash import move,entries,restore
import os
from PyQt6.QtCore import QCoreApplication
app=QCoreApplication([])
root=Path(os.environ['XDG_DATA_HOME'])/'vault';root.mkdir()
v=Vault(root);a=v.create('Native test');identity=move(v,a)
items=entries(v);assert len(items)==1,items
assert items[0]['id']==identity
assert str(Path(os.environ['XDG_DATA_HOME'])/'Trash'/'files') in items[0]['stored']
restore(v,identity);assert v.path(a).exists();assert not entries(v)
print('NATIVE_TRASH_OK')
"""
            result=subprocess.run([sys.executable,'-c',code],env=env,capture_output=True,text=True,timeout=15)
            self.assertEqual(result.returncode,0,result.stderr+result.stdout);self.assertIn('NATIVE_TRASH_OK',result.stdout)
