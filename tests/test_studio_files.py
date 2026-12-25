"""15-4. Keep the accepted ship, restore its inputs and deliver only the requested pack."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'shipkit'))
import assembly
import balance
import catalog
import quality
import roles
from profiles import PROFILES
from studio import Build, CLI, Design, recent
import studio_files as files


class Editing(unittest.TestCase):
    def test_choices_follow_station_faction_and_variant(self):
        for look in catalog.LOOKS:
            self.assertEqual(catalog.part_choices('miner', look), ('drill_head', 'drill_long'))
            self.assertFalse(catalog.part_choices('miner', look, 'bore'))
        self.assertEqual(catalog.part_choices('fighter', 'regular'),
                         ('arm_canted_short', 'arm_canted', 'arm_canted_long'))
        self.assertFalse(catalog.part_choices('fighter', 'regular', 'strike'))
        self.assertFalse(catalog.part_choices('fighter', 'outlaw'))
        self.assertFalse(catalog.part_choices('freighter', 'regular'))
        recipe = catalog.recipe_for('miner', 'regular')
        next(s for s in recipe['slots'] if s['at'] == 'tip')['pick'] = ['drill_head']
        with patch.object(catalog, 'recipe_for', return_value=recipe):
            self.assertEqual(catalog.part_choices('miner', 'regular'), ('drill_head',))
            with self.assertRaises(ValueError):
                Design('miner', part='drill_long').filename()

    def test_edit_changes_only_one_requested_slot(self):
        for role, look in [('miner', x) for x in catalog.LOOKS] + [('fighter', 'regular')]:
            original = roles.ship_from_role(role, 0, look)
            snapshot = copy.deepcopy(original)
            for part in catalog.part_choices(role, look):
                edited = catalog.with_part(original, part)
                self.assertEqual(edited.pop('manual_part'), part)
                p = next(p for p in edited['parts'] if p['use'] == part)
                index = edited['parts'].index(p)
                p['use'] = original['parts'][index]['use']
                self.assertEqual(edited, snapshot)
                self.assertEqual(original, snapshot)

    def test_failed_edit_does_not_reroll_or_mutate_the_original(self):
        original = balance.build_role('fighter', 0)
        before = copy.deepcopy(original[0])
        with (patch.object(roles, 'ship_from_role', side_effect=AssertionError('reroll')),
              patch.object(assembly, 'mount_issues', return_value=[('detached', 'R0')]),
              patch.object(balance.arcs, 'problems', return_value=['blocked']),
              patch.object(balance, 'game_tris', return_value=100000)):
            with self.assertRaises(ValueError) as err:
                balance.edit_part(original, 'arm_canted_short')
        for explanation in ('detached', 'blocked', '100000'):
            self.assertIn(explanation, str(err.exception))
        self.assertEqual(original[0], before)

    def test_invalid_cli_edit_stops_before_writing(self):
        with tempfile.TemporaryDirectory() as tmp:
            for args in (['--seed', '0', '--roles', 'fighter', '--variant', 'strike'],
                         ['--seed', '0', '--roles', 'fighter,miner'],
                         ['--roles', 'fighter'], ['--seed', '0', '--roles', 'fighter', '--no-balance']):
                child = subprocess.run([sys.executable, str(CLI), 'build', '--part', 'arm_canted_short', *args],
                                       cwd=tmp, capture_output=True, timeout=20)
                self.assertEqual(child.returncode, 2)
                self.assertFalse(list(Path(tmp).iterdir()))


class SavedSettings(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.path = self.root / '내 설정.shipkit.json'

    def test_settings_and_versions(self):
        for design in (Design('fighter', 'sovereign', 'strike', 0, 'hi', True, True, self.root),
                       Design('miner', 'outlaw', seed=1, parent=self.root, part='drill_long')):
            files.save_settings(self.path, design)
            self.assertEqual(files.load_settings(self.path, self.root), (design, []))
        data = json.loads(self.path.read_text(encoding='utf8'))
        self.assertNotIn('parent', data)
        def write(**values):
            self.path.write_text(json.dumps(dict(data, **values)), encoding='utf8')
        write(generator_version='older', bpy_version='older')
        restored, notes = files.load_settings(self.path, self.root)
        self.assertEqual(len(notes), 2)
        self.assertEqual(restored, design)
        for invalid in (dict(manual_part='obsolete'), dict(required_parts=['lost_nose']), dict(seed=-1), dict(seed=True),
                        dict(profile='both'), dict(schema=999), dict(variant='survey')):
            write(**invalid)
            with self.assertRaises(ValueError):
                files.load_settings(self.path, self.root)

    def test_existing_non_settings_file_survives_duplicate_names(self):
        parent = self.root / '설정 복원'
        parent.mkdir()
        path = parent / '기본형.shipkit.json'
        path.write_bytes(b'{"user":true}')
        with self.assertRaises(ValueError):
            files.save_settings(path, Design())
        self.assertEqual(path.read_bytes(), b'{"user":true}')
        for _ in range(2):
            work = catalog.reserve_folder(0, parent)
            (work / 'memo').write_bytes(b'keep')
        self.assertEqual(catalog.reserve_folder(0, parent).name, 'seed-0-3')
        self.assertEqual([p.read_bytes() for p in parent.glob('*/memo')], [b'keep', b'keep'])

    def test_legacy_spec_with_retry(self):
        spec = roles.ship_from_role('miner', '1r1', 'outlaw')
        spec.update(bevel_segments=1, bevel_limit='VGROUP', wear=True)
        path = self.root / 'miner_02.spec.json'
        path.write_text(json.dumps(spec), encoding='utf8')
        design, notes = files.load_settings(path, self.root)
        self.assertEqual(design, Design('miner', 'outlaw', seed=1, wear=True, parent=self.root))
        self.assertTrue(notes)
        with self.assertRaises(ValueError):
            files.save_settings(path, design)
        self.assertEqual(json.loads(path.read_text(encoding='utf8')), spec)
        spec['parts'][0]['use'] = 'lost_drill'
        path.write_text(json.dumps(spec), encoding='utf8')
        with self.assertRaisesRegex(ValueError, 'lost_drill'):
            files.load_settings(path, self.root)

    def test_ultra_blueprint_opens_at_high_quality(self):
        spec = roles.ship_from_role('fighter', '4', 'outlaw')
        spec.update({k: v for k, v in PROFILES['ultra'].items() if k in ('bevel_segments', 'bevel_limit', 'bevel_profile', 'detail')})
        path = self.root / 'fighter_05.spec.json'
        path.write_text(json.dumps(spec), encoding='utf8')
        design, notes = files.load_settings(path, self.root)
        self.assertEqual(design, Design('fighter', 'outlaw', seed=4, profile='hi', parent=self.root))
        self.assertTrue(any('ultra' in n for n in notes))
        design.filename()

    def test_save_reopen_rebuild_and_delivery(self):
        def run(design):
            job = Build(design)
            job.process.wait(timeout=120)
            job.result()
            return job

        design = Design('fighter', 'regular', seed=0, wear=True, parent=self.root, part='arm_canted_short')
        first = run(design)
        files.save_settings(self.path, design, first)
        data = json.loads(self.path.read_text(encoding='utf8'))
        self.assertIn(first.spec['hull'], data['required_parts'])
        restored, _ = files.load_settings(self.path, self.root)
        second = run(restored)
        self.assertNotEqual(first.folder, second.folder)
        self.assertEqual(quality.differences(first.folder, first.row, second.folder), [])
        self.assertEqual(recent(self.root)[0].design, design)
        self.assertIn('--part arm_canted_short', first.command())
        self.assertEqual(files.load_settings(first.blueprint, self.root), (design, []))
        (first.folder / 'keep.txt').write_text('source')
        parent = self.root / '내보내기'
        copied = files.export_ship(first, parent, 'game', False)
        self.assertEqual(quality.differences(first.folder, first.row, copied), [])
        self.assertEqual({p.relative_to(copied).as_posix() for p in copied.rglob('*') if p.is_file()},
                         {first.filename, first.blueprint.name, 'fleet.json', 'CREDITS.txt', *first.row['textures']})
        export = files.export_ship(first, parent, 'hi', True)
        self.addCleanup(export.temp.cleanup)
        export.process.wait(timeout=120)
        delivered = export.result()
        self.assertEqual(delivered.name, 'hi')
        self.assertEqual({p.name for p in delivered.iterdir()}, {first.filename, first.blueprint.name, 'fleet.json', 'CREDITS.txt'})
        result, _ = files.load_settings(delivered / first.blueprint.name, parent)
        self.assertEqual((result.part, result.profile, result.embed), (design.part, 'hi', True))
        self.assertEqual(quality.differences(first.folder, first.row, copied), [])
