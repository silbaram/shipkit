"""Failure and interference during the shared file publication step."""
from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'shipkit'))
import file_publish
from file_publish import digest, publish_files


class PublicationTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.out, self.stage = root / 'output', root / 'stage'
        self.out.mkdir()
        self.stage.mkdir()
        self.a, self.b = Path('a'), Path('b')
        self.files = {self.a: True, self.b: True}
        for name in self.files:
            (self.out / name).write_bytes(b'old')
            (self.stage / name).write_bytes(b'new')
        self.expected = {name: digest(self.out / name) for name in self.files}

    def publish(self, commit=None):
        publish_files(self.out, self.stage, self.files, expected=self.expected, on_commit=commit)

    @unittest.skipUnless(sys.platform == 'win32', 'Windows file sharing rules')
    def test_open_file_blocks_retirement_after_another_file_was_installed(self):
        self.files[self.b] = False
        with (self.out / self.b).open('rb'), self.assertRaises(PermissionError):
            self.publish()
        self.assertEqual((self.out / self.a).read_bytes(), b'old')
        self.assertEqual((self.out / self.b).read_bytes(), b'old')
        self.assertEqual(list(self.out.glob('.previous-*')), [])
        (self.stage / self.a).write_bytes(b'new')
        self.publish()
        self.assertEqual((self.out / self.a).read_bytes(), b'new')
        self.assertFalse((self.out / self.b).exists())

    def test_late_edit_after_first_file_stops_update_and_restores_other_files(self):
        move = file_publish._move_new

        def edit_second(source, target):
            move(source, target)
            if source == self.stage / self.a:
                (self.out / self.b).write_bytes(b'local')

        with patch.object(file_publish, '_move_new', edit_second), self.assertRaisesRegex(ValueError, 'changed'):
            self.publish()
        self.assertEqual((self.out / self.a).read_bytes(), b'old')
        self.assertEqual((self.out / self.b).read_bytes(), b'local')
        self.assertEqual(list(self.out.glob('.previous-*')), [])

    def test_rollback_preserves_intervening_writes_and_keeps_the_conflicting_backup(self):
        def edit_during_commit():
            (self.out / self.b).write_bytes(b'local')
            raise PermissionError('record locked')

        with self.assertRaisesRegex(OSError, 'backups retained'):
            self.publish(edit_during_commit)
        self.assertEqual((self.out / self.b).read_bytes(), b'local')
        self.assertEqual((self.out / self.a).read_bytes(), b'old')
        backup, = self.out.glob('.previous-*')
        self.assertEqual((backup / self.b).read_bytes(), b'old')

    def test_file_created_between_backup_and_install_is_never_overwritten(self):
        move = file_publish._move_new

        def create_local(source, target):
            if source == self.stage / self.b:
                target.write_bytes(b'local')
            move(source, target)

        with patch.object(file_publish, '_move_new', create_local), self.assertRaisesRegex(OSError, 'backups retained'):
            self.publish()
        self.assertEqual((self.out / self.b).read_bytes(), b'local')
        self.assertEqual((self.out / self.a).read_bytes(), b'old')
        backup, = self.out.glob('.previous-*')
        self.assertEqual((backup / self.b).read_bytes(), b'old')

    def test_cleanup_failure_warns_after_success_instead_of_reporting_failure(self):
        log = StringIO()
        with patch('file_publish.shutil.rmtree', side_effect=PermissionError('busy')), redirect_stderr(log):
            self.publish()
        backup, = self.out.glob('.previous-*')
        self.assertIn(str(backup.resolve()), log.getvalue())
        for name in self.files:
            self.assertEqual((self.out / name).read_bytes(), b'new')
            self.assertEqual((backup / name).read_bytes(), b'old')
