"""Selection, numbering and output safety. Run with the kit's bpy Python."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'shipkit'))
import catalog
import glb
from profiles import FACTIONS, ROLES


class SeedSelection(unittest.TestCase):
    def test_batch_defaults_and_faction_aliases(self):
        self.assertEqual(catalog.selection(), (ROLES, None))
        self.assertEqual(catalog.selection(variant='all'), (['frigate'], 'regular'))
        self.assertEqual(catalog.selection('fighter', 'corsair'), catalog.selection('fighter', 'outlaw'))
        self.assertEqual(catalog.seed_plan(['fighter'], 1), [
            dict(file='fighter_02.glb', seed=1, role='fighter', faction='corsair', variant=None)])
        self.assertEqual(catalog.seed_plan(['fighter'], 0, variant='all')[1]['variant'], 'strike')
        self.assertEqual(catalog.seed_plan(['fighter'], 1, variant='strike')[0]['file'], 'fighter_02.glb')

    def test_all_families_keep_batch_numbers_and_settings(self):
        for role in ROLES:
            for look in FACTIONS:
                variants = list(catalog.family_for(role, look, 'all')['variants'])
                for mode in (None, 'all', *variants):
                    with self.subTest(role=role, look=look, mode=mode):
                        batch = list(catalog.builds(role, 3, mode, True, look))
                        chosen = list(catalog.builds(role, 1, mode, True, look, seed=2))
                        self.assertEqual(chosen, [row for row in batch if row[1] == 2])
                        self.assertEqual(len(chosen), len(variants) if mode == 'all' else 1)
                        self.assertTrue(all(settings['wear'] for _, _, settings in chosen))

    def test_large_seed_and_sparse_rebuild(self):
        n = 10**9
        self.assertEqual(catalog.seed_plan(['fighter'], n)[0]['faction'], 'corsair')
        rows = list(catalog.builds('frigate', 1, 'all', seed=n))
        self.assertEqual([i for i, _, _ in rows], list(range(6*n, 6*n + 6)))
        keys = ['frigate_6000000006', 'frigate_01', 'frigate_01', 'fighter_02',
                'frigate_1', 'frigate_0002', 'frigate_6000000007']
        filtered = list(catalog.builds('frigate', n+1, 'all', only=keys))
        self.assertEqual(filtered, [next(catalog.builds('frigate', 1, 'all')), rows[-1]])


class SeedCLI(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def cli(self, *args, status=0):
        p = subprocess.run([sys.executable, str(ROOT / 'shipkit.py'), 'build', *args],
                           cwd=self.root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        output = p.stdout.decode('utf-8', 'replace')
        self.assertEqual(p.returncode, status, output[-1800:])
        return output

    def test_bow_decal_lift_does_not_change_reported_length(self):
        self.cli('--roles', 'battleship', '--seed', '18', '--profile', 'both', '--out', 'length')
        lengths = []
        for profile in ('game', 'hi'):
            folder = self.root / 'length' / profile
            row, = json.loads((folder / 'fleet.json').read_text('utf8'))
            doc, _ = glb.read(folder / row['file'])
            hull = next(m for m in doc['meshes'] if m['name'].endswith('_col'))
            points = doc['accessors'][hull['primitives'][0]['attributes']['POSITION']]
            length = round(points['max'][0] - points['min'][0], 2)
            self.assertEqual((row['length_m'], row['size_m'][0]), (length, length))
            lengths.append(length)
        self.assertEqual(*lengths)

    def test_validate_every_choice_before_writing(self):
        for args in [('--seed', '-1'), ('--seed', '1.5'), ('--seed', '0', '--only', 'fighter_01'),
                     ('--seed', '0', '--per-role', '3'), ('--seed', '1', '--roles', 'fighter,fighter'),
                     ('--seed', '1', '--roles', 'fighter,miner', '--variant', 'strike')]:
            with self.subTest(args=args):
                self.assertIn('build --roles fighter --seed 1', self.cli(*args, status=2))
                self.assertFalse(list(self.root.iterdir()))

    def test_invalid_batch_never_replaces_an_existing_pack(self):
        pack = self.root / '한글 묶음' / 'game'
        pack.mkdir(parents=True)
        for name in ('fleet.json', 'fighter_01.glb', 'fighter_99.glb', '메모.txt'):
            (pack / name).write_bytes(b'keep')
        for args in [('--only', '  '), ('--only', ','), ('--only', 'fighter_01,fighter_04'),
                     ('--only', 'fighter_01,miner_01'), ('--per-role', '0'),
                     ('--roles', 'fighter,fighter')]:
            with self.subTest(args=args):
                self.cli('--roles', 'fighter', '--out', pack.parent.name, *args, status=2)
                self.assertEqual([p.read_bytes() for p in pack.iterdir()], [b'keep'] * 4)
                self.assertFalse((pack.parent / 'hi').exists())

    def test_occupied_second_profile_stops_both(self):
        folder = self.root / 'existing' / 'hi'
        folder.mkdir(parents=True)
        keep = folder / 'fleet.json'
        keep.write_bytes(b'keep this')
        msg = self.cli('--roles', 'fighter', '--seed', '1', '--out', 'existing', status=2)
        self.assertIn('unused --out', msg)
        self.assertEqual(keep.read_bytes(), b'keep this')
        self.assertFalse((folder.parent / 'game').exists())

    def test_direct_seed_matches_batch_and_never_reuses_a_studio_folder(self):
        # Exercise actual exports, including a recipe that retries during balancing.
        def files(pack):
            return {p.relative_to(pack): p.read_bytes() for p in pack.rglob('*') if p.is_file()}

        args = ('--roles', 'frigate', '--profile', 'game')
        self.cli(*args, '--per-role', '2')
        batch = self.root / 'out' / 'game'
        before = files(batch)
        log = self.cli(*args, '--seed', '1', '--preview')
        pack = self.root / 'out' / 'studio' / 'seed-1' / 'game'
        self.assertTrue((pack / 'preview_frigate_02_persp.png').read_bytes().startswith(b'\x89PNG'))
        self.assertIn('input seed 1', log)
        self.assertIn('frigate_02.glb', log)
        self.assertIn('final seed frigate-1', log)
        self.assertEqual([p.name for p in pack.glob('*.glb')], ['frigate_02.glb'])
        [direct] = json.loads((pack / 'fleet.json').read_text(encoding='utf8'))
        original = json.loads((batch / 'fleet.json').read_text(encoding='utf8'))[1]
        for row in (direct, original):
            row.pop('seconds')
        self.assertEqual(direct, original)
        for name in ['frigate_02.glb', 'frigate_02.spec.json', *direct['textures']]:
            self.assertEqual((pack / name).read_bytes(), (batch / name).read_bytes())
        saved = files(pack)
        self.cli(*args, '--seed', '1')
        self.assertTrue((pack.parents[1] / 'seed-1-2' / 'game' / 'frigate_02.glb').exists())
        self.assertEqual(files(pack), saved)
        self.assertEqual(files(batch), before)

    def test_zero_and_existing_partial_update(self):
        args = ('--roles', 'fighter', '--profile', 'game', '--out', 'one ship')
        self.cli(*args, '--seed', '0')
        pack = self.root / 'one ship' / 'game'
        original = (pack / 'fighter_01.glb').read_bytes()
        self.cli(*args, '--only', 'fighter_02')
        rows = json.loads((pack / 'fleet.json').read_text(encoding='utf8'))
        self.assertEqual([r['file'] for r in rows], ['fighter_01.glb', 'fighter_02.glb'])
        self.assertEqual((pack / 'fighter_01.glb').read_bytes(), original)
        self.cli(*args, '--per-role', '1')
        self.assertFalse((pack / 'fighter_02.glb').exists())
        self.assertTrue((pack / 'fighter_01.glb').exists())


if __name__ == '__main__':
    unittest.main()
