"""Standalone Godot installs and refreshes. No Blender or Godot required."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'shipkit'))
from commands import cli
import file_publish
from file_publish import digest
from godot_pack import managed, project


def write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)


def snapshot(root):
    return {p.relative_to(root): digest(p) if p.is_file() else None for p in root.rglob('*')}


class ProjectProtection(unittest.TestCase):
    def setUp(self):
        # Failure injection matches the resolved paths used by the project publisher.
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.out = self.root / '한글 game'
        self.pack = self.root / 'pack'
        self.config = self.out / 'project.godot'
        self.record = self.out / managed.RECORD
        self.ships = self.out / 'ships/game'
        write(self.pack / 'fighter_01.glb', b'original')
        write(self.pack / 'textures/panel.png', b'panels')
        self.log = self.enterContext(redirect_stdout(StringIO()))

    def install(self, kind='proto', *options, build=None):
        argv = [kind, '--out', str(self.out), *options]
        if build is None:
            argv.extend(['--pack', str(self.pack)])
            build = Mock(side_effect=AssertionError('unexpected build'))
        args = cli.parser().parse_args(argv)
        return project.godot_project(args, kind, build)

    def test_named_default_backdrop_keeps_its_original_credits(self):
        self.assertEqual(self.install('proto', '--backdrop', str(project.DEFAULT_SKY)), 0)
        credits = (self.out / 'CREDITS.txt').read_text('utf8')
        self.assertIn('Deep-Fold', credits)
        self.assertIn('webgl-noise', credits)
        self.assertNotIn('Custom backdrop', credits)

    def test_foreign_game_rejected_before_preparation_or_build(self):
        for path in ('project.godot', 'main.gd', 'ships/game/maps.glb', 'ships/game/pilot.png',
                     'ships/game/textures/custom.jpg', 'backdrop/system.json'):
            write(self.out / path, b'local')
        before = snapshot(self.root)
        build = Mock()
        with patch.object(project, 'prepare_backdrop') as prepare:
            for kind in project.PROJECTS:
                for builder in (None, build):
                    with self.subTest(kind=kind, build=builder is not None):
                        self.assertEqual(self.install(kind, build=builder), 1)
                        self.assertEqual(snapshot(self.root), before)
            prepare.assert_not_called()
        build.assert_not_called()
        self.assertIn('--out', self.log.getvalue())

    def test_new_folder_inside_existing_game_is_rejected(self):
        write(self.root / 'project.godot', b'original game')
        before = snapshot(self.root)
        self.assertEqual(self.install(), 1)
        self.assertEqual(snapshot(self.root), before)
        self.assertIn('inside another Godot project', self.log.getvalue())

    def test_inputs_inside_managed_project_cannot_be_used_for_refresh(self):
        self.assertEqual(self.install(), 0)
        before = snapshot(self.root)
        self.pack = self.ships
        self.assertEqual(self.install(), 1)
        self.assertIn('--pack must be outside', self.log.getvalue())
        self.pack = self.root / 'pack'
        self.assertEqual(self.install('proto', '--backdrop', str(self.out / 'backdrop')), 1)
        self.assertIn('--backdrop must be outside', self.log.getvalue())
        self.assertEqual(snapshot(self.root), before)

    def test_legacy_copy_and_nonempty_unowned_folder_are_not_adopted(self):
        write(self.out / 'ui/hud.gd', b'my script')
        self.assertEqual(self.install(), 1)
        self.assertEqual((self.out / 'ui/hud.gd').read_bytes(), b'my script')
        (self.out / 'ui/hud.gd').unlink()
        (self.out / 'ui').rmdir()
        self.assertEqual(self.install(), 0)
        self.record.unlink()
        before = snapshot(self.out)
        self.assertEqual(self.install('proto', '--renderer', 'mobile'), 1)
        self.assertEqual(snapshot(self.out), before)

    def test_refresh_only_retires_managed_assets_and_preserves_import_settings(self):
        write(self.pack / 'fleet.json', b'[]')
        self.assertEqual(self.install('bench'), 0)
        self.assertIn('webgl-noise', (self.out / 'CREDITS.txt').read_text('utf8'))
        self.assertIn('CREDITS.txt', json.loads(self.record.read_text('utf8'))['files'])
        self.assertEqual(json.loads(self.record.read_text('utf8'))['kind'], 'bench')
        self.assertEqual(self.install('proto'), 1)
        local_files = ('ships/game/extra.glb', 'ships/game/art.jpg', 'ships/game/textures/my.png',
                       'backdrop/bodies/user.png', 'backdrop/sky/top.png.import',
                       'ships/game/fighter_01.glb.import', 'bench.gd.uid', '.godot/editor/cache.cfg')
        for name in local_files:
            write(self.out / name, b'local')
        (self.pack / 'fighter_01.glb').rename(self.pack / 'new.glb')
        (self.pack / 'textures/panel.png').unlink()
        (self.pack / 'fleet.json').unlink()
        self.assertEqual(self.install('bench', '--system-seed', 'fresh'), 0)
        for name in local_files:
            self.assertEqual((self.out / name).read_bytes(), b'local', name)
        for name in ('fighter_01.glb', 'textures/panel.png', 'fleet.json'):
            self.assertFalse((self.ships / name).exists())
        self.assertTrue((self.ships / 'new.glb').is_file())
        with patch.object(file_publish, '_move_new', side_effect=AssertionError('redundant write')):
            self.assertEqual(self.install('bench', '--system-seed', 'fresh'), 0)

    def test_read_only_input_can_refresh_but_read_only_output_stays_intact(self):
        source = self.pack / 'fighter_01.glb'
        target = self.ships / source.name
        source.chmod(stat.S_IREAD)
        try:
            self.assertEqual(self.install(), 0)
        finally:
            source.chmod(stat.S_IREAD | stat.S_IWRITE)
        write(source, b'updated')
        self.assertEqual(self.install(), 0)
        self.assertEqual(target.read_bytes(), b'updated')
        target.chmod(stat.S_IREAD)
        try:
            write(source, b'next')
            before = snapshot(self.root)
            self.assertEqual(self.install('proto', '--renderer', 'mobile'), 1)
            self.assertIn('read-only', self.log.getvalue())
            self.assertEqual(snapshot(self.root), before)
        finally:
            target.chmod(stat.S_IREAD | stat.S_IWRITE)

    def test_edits_and_deletions_block_refresh_even_when_file_would_be_retired(self):
        self.assertEqual(self.install(), 0)
        (self.pack / 'fighter_01.glb').rename(self.pack / 'next.glb')
        for rel in ('main.gd', 'project.godot', 'ships/game/fighter_01.glb',
                    'ships/game/textures/panel.png', 'backdrop/system.json'):
            path = self.out / rel
            original = path.read_bytes()
            for action in ('edit', 'delete'):
                with self.subTest(file=rel, action=action):
                    if action == 'edit':
                        path.write_bytes(b'local changes')
                    else:
                        path.unlink()
                    before = snapshot(self.root)
                    self.assertEqual(self.install(), 1)
                    self.assertIn(str(path), self.log.getvalue())
                    self.assertEqual(snapshot(self.root), before)
                    path.write_bytes(original)

    def test_new_name_collision_aborts_whole_refresh(self):
        self.assertEqual(self.install(), 0)
        for folder in (self.pack, self.ships):
            write(folder / 'new.glb', b'same bytes, different owner')
        original = snapshot(self.root)
        self.assertEqual(self.install('proto', '--renderer', 'mobile'), 1)
        self.assertEqual(snapshot(self.root), original)

    def test_invalid_or_unsafe_record_cannot_claim_files(self):
        self.assertEqual(self.install(), 0)
        marker = json.loads(self.record.read_text('utf8'))
        local = self.root / 'outside.txt'
        write(local, b'unrelated')
        for rel in ('../outside.txt', str(local), 'a/../../outside.txt', '.godot/cache', 'a/./extra'):
            with self.subTest(path=rel):
                data = dict(marker, files={**marker['files'], rel: digest(local)})
                del data['checksum']
                data['checksum'] = managed._checksum(data)
                self.record.write_text(json.dumps(data), encoding='utf8')
                before = snapshot(self.root)
                self.assertEqual(self.install(), 1)
                self.assertEqual(snapshot(self.root), before)
        for broken in (b'{', b'[]', b'{}', json.dumps(dict(marker, checksum='invalid')).encode()):
            self.record.write_bytes(broken)
            self.assertEqual(self.install(), 1)
            self.assertEqual(self.record.read_bytes(), broken)

    def test_directory_links_refused_at_root_and_at_new_destination(self):
        external = self.root / 'elsewhere'
        external.mkdir()

        def link(path):
            if sys.platform == 'win32':
                # A directory junction does not require developer mode on Windows.
                subprocess.run(['cmd.exe', '/d', '/c', 'mklink', '/J', path, external],
                               stdout=subprocess.DEVNULL, check=True)
            else:
                path.symlink_to(external, target_is_directory=True)

        link(self.out)
        self.assertEqual(self.install(), 1)
        if sys.platform == 'win32':
            self.out.rmdir()
        else:
            self.out.unlink()
        self.assertEqual(self.install(), 0)
        (self.ships / 'textures').rename(self.out / 'old')
        link(self.ships / 'textures')
        write(external / 'panel.png', b'panels')
        write(self.pack / 'textures/panel.png', b'new')
        self.assertEqual(self.install(), 1)
        self.assertEqual((external / 'panel.png').read_bytes(), b'panels')

    def test_edit_during_generation_stops_publication(self):
        self.assertEqual(self.install(), 0)

        def generate(args):
            self.config.write_bytes(b'user edit')
            write(Path(args[-1]) / 'game/new.glb', b'generated')
            return 0

        self.assertEqual(self.install(build=generate), 1)
        self.assertEqual(self.config.read_bytes(), b'user edit')
        self.assertFalse((self.ships / 'new.glb').exists())
        self.assertEqual((self.ships / 'fighter_01.glb').read_bytes(), b'original')

    def test_build_failure_and_interrupt_leave_last_good_project_intact(self):
        self.assertEqual(self.install(), 0)
        before = snapshot(self.root)
        self.assertEqual(self.install(build=Mock(return_value=9)), 9)
        self.assertEqual(snapshot(self.root), before)
        with self.assertRaises(KeyboardInterrupt):
            self.install(build=Mock(side_effect=KeyboardInterrupt))
        self.assertEqual(snapshot(self.root), before)

    def test_interrupt_immediately_after_a_move_restores_the_previous_files(self):
        self.assertEqual(self.install(), 0)
        write(self.pack / 'extra.glb', b'new ship')
        before = snapshot(self.root)
        move = file_publish._move_new
        for interrupted in (self.config, self.ships / 'extra.glb'):

            def interrupt_after_move(source, target):
                result = move(source, target)
                if (source if interrupted == self.config else target) == interrupted:
                    raise KeyboardInterrupt
                return result

            with self.subTest(path=interrupted), patch.object(file_publish, '_move_new', interrupt_after_move):
                with self.assertRaises(KeyboardInterrupt):
                    self.install('proto', '--renderer', 'mobile')
                self.assertEqual(snapshot(self.root), before)

    def test_edit_to_just_installed_file_keeps_local_copy_and_reports_backup(self):
        self.assertEqual(self.install(), 0)
        original = self.config.read_bytes()
        record = self.record.read_bytes()
        move = file_publish._move_new

        def edit_as_record_is_installed(source, target):
            move(source, target)
            if target == self.record and not source.parent.name.startswith('.previous-'):
                self.config.write_bytes(b'local save')

        with patch.object(file_publish, '_move_new', edit_as_record_is_installed):
            self.assertEqual(self.install('proto', '--renderer', 'mobile'), 1)
        self.assertEqual(self.config.read_bytes(), b'local save')
        self.assertEqual(self.record.read_bytes(), record)
        backup, = self.out.glob('.previous-*')
        self.assertIn(str(backup), self.log.getvalue())
        self.assertEqual((backup / 'project.godot').read_bytes(), original)

    def test_late_edit_to_unchanged_model_aborts_project_refresh(self):
        self.assertEqual(self.install(), 0)
        original, record = self.config.read_bytes(), self.record.read_bytes()
        model = self.ships / 'fighter_01.glb'
        move = file_publish._move_new

        def save_while_publishing(source, target):
            move(source, target)
            if target == self.record and not source.parent.name.startswith('.previous-'):
                model.write_bytes(b'user edit')

        with patch.object(file_publish, '_move_new', save_while_publishing):
            self.assertEqual(self.install('proto', '--renderer', 'mobile'), 1)
        self.assertIn('fighter_01.glb', self.log.getvalue())
        self.assertEqual(model.read_bytes(), b'user edit')
        self.assertEqual(self.config.read_bytes(), original)
        self.assertEqual(self.record.read_bytes(), record)

    def test_late_failure_restores_replaced_removed_and_added_files(self):
        self.assertEqual(self.install(), 0)
        (self.pack / 'fighter_01.glb').rename(self.pack / 'alternate.glb')
        (self.pack / 'textures/panel.png').write_bytes(b'new image')
        before = snapshot(self.root)
        move = file_publish._move_new

        def fail_on_record(source, target):
            if target == self.record and not source.parent.name.startswith('.previous-'):
                self.assertTrue((self.ships / 'alternate.glb').exists())
                self.assertFalse((self.ships / 'fighter_01.glb').exists())
                self.assertIn('renderer/rendering_method="mobile"', self.config.read_text('utf8'))
                raise PermissionError('simulated write failure')
            return move(source, target)

        with patch.object(file_publish, '_move_new', fail_on_record):
            self.assertEqual(self.install('proto', '--renderer', 'mobile'), 1)
        self.assertIn('simulated write failure', self.log.getvalue())
        self.assertEqual(snapshot(self.root), before)
