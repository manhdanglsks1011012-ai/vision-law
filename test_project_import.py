import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

from PyQt6.QtWidgets import QApplication

from app import Window
from boards import Boards
from project_import import export_project, import_project
from storage import Vault


class ProjectImportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_menu_import_preserves_board_links_and_does_not_overwrite_existing_project(self):
        with tempfile.TemporaryDirectory() as root:
            vault = Vault(root)
            vault.create_folder('Luật')
            existing = vault.create('A', 'Luật')
            original = vault.read(existing)[0]
            board = Boards.make('Bảng', {'Luật/A.md': [12, 30], 'Luật/B.md': [400, 30]})
            board['edges'] = [['Luật/A.md', 'Luật/B.md']]
            archive = Path(root) / 'download.zip'
            with ZipFile(archive, 'w') as package:
                package.writestr('repo-main/README.md', 'Instructions')
                package.writestr('repo-main/Luật/A.md', '[[Luật/B]]\n![Ảnh](../_attachments/a.png)')
                package.writestr('repo-main/Luật/B.md', 'B')
                package.writestr('repo-main/_attachments/a.png', b'attachment')
                package.writestr('repo-main/Luật/Bảng.vlaw', json.dumps(
                    {'format': 'vision-law-board', 'version': 1, 'board': board}))
            window = Window(root)
            try:
                with patch('app.QFileDialog.getOpenFileName', return_value=(str(archive), '')):
                    window.import_github_project()
                self.assertEqual(window.connections, [('Luật (2)/A.md', 'Luật (2)/B.md')])
                self.assertEqual(window.board.cards['Luật (2)/A.md'].x(), 12)
                self.assertEqual(vault.read(existing)[0], original)
                self.assertIn('[[Luật (2)/B]]', vault.read('Luật (2)/A.md')[0])
                self.assertIn('(_attachments/a.png)', vault.read('Luật (2)/A.md')[0])
                self.assertTrue((vault.root/'Luật (2)/_attachments/a.png').is_file())
                self.assertNotIn('README.md', window.names)
            finally:
                window.close()

    def test_invalid_archive_does_not_publish_partial_project(self):
        with tempfile.TemporaryDirectory() as root:
            vault = Vault(root)
            archive = Path(root) / 'download.zip'
            for bad_path in ('../outside.md', 'repo-main/Project/Broken.vlaw'):
                with ZipFile(archive, 'w') as package:
                    package.writestr('repo-main/Project/A.md', 'A')
                    package.writestr(bad_path, 'invalid')
                with self.assertRaises(ValueError):
                    import_project(vault, archive, [])
                self.assertEqual(vault.notes(), [])

    def test_export_nested_project_and_reimport_renamed_zip(self):
        with tempfile.TemporaryDirectory() as root:
            vault = Vault(root)
            folder = 'Kho/Luật-main'
            nested = folder + '/Chương 1'
            (vault.root / nested).mkdir(parents=True)
            (vault.root / 'Kho/ngoài.md').write_text('Private')
            (vault.root / folder / '.private.md').write_text('Private')
            (vault.root / 'ảnh.png').write_bytes(b'image')
            (vault.root / 'other.png').write_bytes(b'private')
            source = nested + '/README.md'
            target = nested + '/B.md'
            text = f'[[{nested}/B]]\n![Ảnh](../../../ảnh.png)'
            (vault.root / source).write_text(text)
            (vault.root / target).write_text('B')
            board = Boards.make('Bảng', {source: [12, 30], target: [400, 30]})
            board['edges'] = [[source, target]]
            (vault.root / nested / 'Bảng.vlaw').write_text(json.dumps(
                {'format': 'vision-law-board', 'version': 1, 'board': board}))
            archive = vault.root / 'download.zip'
            self.assertEqual(export_project(vault, folder, archive), (2, 1, 0))
            self.assertEqual(vault.read(source)[0], text)
            with ZipFile(archive) as package:
                self.assertEqual(set(package.namelist()), {
                    'vision-law-project.json', 'Luật-main/Chương 1/README.md',
                    'Luật-main/Chương 1/B.md', 'Luật-main/Chương 1/Bảng.vlaw',
                    'Luật-main/_attachments/ảnh.png'})
            destination, ids, count, missing = import_project(vault, archive, [board['id']])
            self.assertEqual((destination, count, missing), ('Luật-main', 2, 0))
            self.assertNotEqual(ids[0], board['id'])
            imported = vault.read('Luật-main/Chương 1/README.md')[0]
            self.assertIn('[[Luật-main/Chương 1/B]]', imported)
            self.assertIn('../_attachments/%E1%BA%A3nh.png', imported)
            result = json.loads((vault.root / 'Luật-main/Chương 1/Bảng.vlaw').read_text())['board']
            self.assertEqual(result['edges'], [['Luật-main/Chương 1/README.md', 'Luật-main/Chương 1/B.md']])
            self.assertEqual(result['positions']['Luật-main/Chương 1/README.md'], [12, 30])
