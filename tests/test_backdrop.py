"""Seed reproducibility, continuity and Godot project packaging."""
import importlib.util
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import zlib

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backdrop import surfaces, systems

spec = importlib.util.spec_from_file_location('shipkit_cli', ROOT / 'shipkit.py')
cli = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cli)
SOURCE = ROOT / 'godot/benchmark/backdrop'


class Fields(unittest.TestCase):
    def test_storm_follows_seed(self):
        positions = []
        for seed in ('one', 'one', 'two'):
            metadata = {}
            surfaces.generate('gas', seed, 96, metadata)
            u, v, radius = metadata['storm']
            self.assertLess(abs(u), np.pi)
            self.assertLess(abs(v), np.pi/2)
            self.assertGreater(radius, 0)
            positions.append((u, v))
        self.assertEqual(positions[0], positions[1])
        self.assertNotEqual(positions[0], positions[2])

    def test_seed_and_channels(self):
        for kind in (*surfaces.FIELDS, *surfaces.TERRAIN, *surfaces.SATELLITES):
            with self.subTest(kind=kind):
                a = surfaces.generate(kind, '테스트', 96)
                self.assertEqual(a.shape, (96, 192, 3))
                np.testing.assert_array_equal(a, surfaces.generate(kind, '테스트', 96))
                b = surfaces.generate(kind, '테스트2', 96)
                self.assertGreater(np.mean(a != b), 0.4)
                self.assertTrue((np.ptp(a, axis=(0, 1)) > 50).all())
                # Crossing the longitude seam should look like any other one-pixel step.
                a = a.astype(float)
                across = np.abs(a[:, 0] - a[:, -1]).mean()
                self.assertLess(across, 2 * np.abs(np.diff(a, axis=1)).mean())

    def test_default_pack_is_reproducible(self):
        folder = SOURCE / 'bodies'
        extra = [*surfaces.TERRAIN, *surfaces.SATELLITES]
        actual = surfaces.bake(folder, surfaces.DEFAULT_SEED, extra)
        for kind in (*surfaces.FIELDS, *extra):
            with self.subTest(kind=kind):
                if kind in surfaces.FIELDS:
                    meta = f'{kind}.json'
                    self.assertEqual(json.loads(actual[meta]), json.loads((folder/meta).read_bytes()))
                name = f'{kind}_field.png'
                # Compare uncompressed rows. Different zlib versions can encode them differently.
                def rows(png):
                    self.assertEqual(png[37:41], b'IDAT')
                    return np.frombuffer(zlib.decompress(png[41:]), dtype=np.uint8)
                expected = rows((folder/name).read_bytes())
                np.testing.assert_allclose(rows(actual[name]), expected, atol=1, rtol=0)

    def test_geography(self):
        data = {kind: surfaces.generate(kind, 'topography', 160)/255
                for kind in ('ice', 'desert', 'ocean', 'lava', 'terran')}
        for kind in ('ice', 'desert', 'lava'):
            # Leads, canyon beds and lava channels are below the surrounding rock.
            h, feature = data[kind][:,:,0], data[kind][:,:,1]
            self.assertGreater((feature > 0.6).mean(), 0.01)
            self.assertLess(h[feature > 0.6].mean(), h[feature < 0.1].mean())
        islands = (data['ocean'][:,:,0] > 0.74).mean()
        self.assertTrue(0.005 < islands < 0.15)
        for kind in surfaces.TERRAIN:
            self.assertLess(abs(np.corrcoef(data[kind][:,:,0].ravel(), data['terran'][:,:,0].ravel())[0,1]), 0.5)


class StarSystems(unittest.TestCase):
    def test_first_view_and_unique_moons(self):
        # At the fleet, moving the camera sideways changes x by focal * dx / depth.
        def depth(p):
            return -systems.position(p)[2]

        def projected_radius(p):
            r = p['radius_m']
            return r / (depth(p) * math.sqrt(1 - (r / p['distance_m'])**2))

        materials = set()
        for seed in map(str, range(1000)):
            layout = systems.generate(seed)
            self.assertEqual(layout['version'], 3)
            near, far = sorted(layout['planets'][:2], key=lambda p: p['distance_m'])
            self.assertGreater(depth(far), 1.8 * depth(near), seed)
            self.assertGreater(projected_radius(near), 1.35 * projected_radius(far), seed)
            self.assertLess(near['direction'][1], far['direction'][1])
            names = systems.fields(layout)
            self.assertEqual(len(names), len(set(names)))
            star = systems.position(layout['star'])
            discs = [systems._disc(star, layout['star']['radius_m'])]
            for p in layout['planets']:
                center = systems.position(p)
                discs.append(systems._disc(center, p['radius_m']))
                if p['kind'] in surfaces.TERRAIN:
                    self.assertEqual(p['field'], p['kind'])
                for moon in p['moons']:
                    self.assertEqual(surfaces.SATELLITES[moon['field']], moon['material'])
                    materials.add(moon['material'])
                    frame = systems._orbit_frame(center, star, moon)
                    at = systems._on_orbit(center, frame, moon['orbit_m'], moon['phase_deg'])
                    self.assertAlmostEqual(math.dist(at, center), moon['orbit_m'])
                    discs.append(systems._disc(at, moon['radius_m']))
            for i, disc in enumerate(discs):
                for other in discs[:i] + systems._PILOT:
                    self.assertGreater(systems._gap(disc, other), 0, seed)
        self.assertEqual(materials, set(systems.MOON_TYPES))

    def test_default_frame(self):
        layout = systems.generate()
        systems.validate(layout)
        self.assertIsNone(layout['seed'])
        self.assertEqual(layout['star']['direction'], [0.85, 0.15, 0.1])
        self.assertEqual([(p['kind'], p['distance_m'], p['radius_m']) for p in layout['planets']],
                         [('gas', 55000, 5000), ('terran', 12000, 1800)])
        self.assertEqual(layout['planets'][1]['moons'][0]['offset_m'], [2880, 1060, 815])

    def test_layout_diversity_and_separation(self):
        temperatures, kinds, counts, moons, rings = set(), set(), set(), set(), set()
        for seed in ['5821', '하늘', 'meridian', *map(str, range(512))]:
            layout = systems.generate(seed)
            self.assertEqual(layout, systems.generate(seed))
            temperatures.add(layout['star']['temperature_k'])
            counts.add(len(layout['planets']))
            names = {'star'}
            for p in layout['planets']:
                self.assertGreaterEqual(p['distance_m'] - systems.extent(p), systems.CLEARANCE_M)
                kinds.add(p['kind'])
                self.assertNotIn(p['kind'], names)
                names.add(p['kind'])
                moons.add(len(p['moons']))
                rings.add('ring' in p)
                for m in p['moons']:
                    self.assertNotIn(m['id'], names)
                    names.add(m['id'])
        self.assertEqual(kinds, set(systems.PLANETS))
        self.assertEqual(temperatures, set(systems.TEMPERATURES))
        self.assertEqual(counts, {2, 3, 4, 5})
        self.assertEqual(moons, {0, 1, 2})
        self.assertEqual(rings, {True, False})

    def test_invalid_orbits(self):
        layout = systems.generate('meridian')
        layout['planets'][0]['moons'][0]['orbit_m'] = 20
        with self.assertRaises(ValueError):
            systems.validate(layout)
        layout = systems.generate()
        layout['planets'][1]['direction'] = layout['planets'][0]['direction']
        layout['planets'][1]['distance_m'] = 45000
        with self.assertRaises(ValueError):
            systems.validate(layout)

    def test_planet_sweep(self):
        # Independent time samples complement the analytic all-phase bounds.
        for seed in (None, 'meridian', 'mist', '5821', '15', '하늘'):
            layout = systems.generate(seed)
            star = np.array(systems.position(layout['star']))
            paths = []
            for p in layout['planets']:
                radial = np.array(systems.position(p))-star
                period = p['orbit']['period_s']
                tangent = np.cross(p['orbit']['axis'], radial)
                angles = np.arange(0, 180000, 73)[:, None]*(2*math.pi/period)
                pos = star+np.cos(angles)*radial+np.sin(angles)*tangent
                np.testing.assert_allclose(np.linalg.norm(pos-star, axis=1), np.linalg.norm(radial))
                size = systems.extent(p)
                self.assertGreater(np.linalg.norm(pos, axis=1).min()-size, systems.CLEARANCE_M)
                for other, limit in paths:
                    self.assertGreater(np.linalg.norm(pos-other, axis=1).min(), size+limit)
                paths.append((pos, size))

    def test_reject_unsafe_planet_paths(self):
        layout = systems.generate()
        gas, earth = layout['planets']
        self.assertEqual(gas['orbit']['period_s'], earth['orbit']['period_s'])
        gas['orbit']['period_s'] += 1
        with self.assertRaisesRegex(ValueError, 'overlapping planetary'):
            systems.validate(layout)
        # A plane through the fleet cuts the protected zone later in the orbit.
        star = systems.position(layout['star'])
        axis = np.cross(star, systems.position(gas))
        gas['orbit']['axis'] = (axis/np.linalg.norm(axis)).tolist()
        with self.assertRaisesRegex(ValueError, 'fleet'):
            systems.validate(layout)
        for invalid in ({}, {'axis': [0, 0, 0], 'period_s': 1}, {'axis': [0, 1, 0], 'period_s': 0}):
            gas['orbit'] = invalid
            with self.assertRaisesRegex(ValueError, 'invalid planetary'):
                systems.validate(layout)


class BackdropPack(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.dest = self.root / 'project'

    def test_default_then_legacy(self):
        files = cli.backdrop_files(SOURCE)
        cli.bench_backdrop(files, self.dest)
        folder = self.dest / 'backdrop'
        self.assertTrue((folder/'celestial.gdshader').is_file())
        self.assertTrue((folder/'stellar.gdshaderinc').is_file())
        self.assertTrue((folder/'weather.gdshaderinc').is_file())
        self.assertTrue((folder/'prominence.gdshader').is_file())
        self.assertTrue((folder/'asteroid.gdshader').is_file())
        self.assertTrue((folder/'belt.gdshaderinc').is_file())
        self.assertTrue((folder/'belt_dust.gdshader').is_file())
        self.assertTrue((folder/'sky_system.gd').is_file())
        for kind in surfaces.FIELDS:
            settings = (folder/f'bodies/{kind}_field.png.import').read_text()
            self.assertIn('compress/mode=0', settings)
            self.assertIn('mipmaps/generate=true', settings)
        old = self.root / 'external'
        shutil.copytree(SOURCE, old, ignore=shutil.ignore_patterns('*_field.png'))
        (old/'sky').rename(old/'sky_nosun')
        self.assertIn('missing', cli.backdrop_files(old))
        for kind in surfaces.FIELDS:
            path = old/f'bodies/{kind}.json'
            meta = json.loads(path.read_text())
            del meta['surface'], meta['body_seed']
            path.write_text(json.dumps(meta))
        cli.bench_backdrop(cli.backdrop_files(old), self.dest)
        self.assertFalse(list((folder/'bodies').glob('*_field.png*')))
        self.assertTrue((folder/'bodies/moon_16_normal.png').exists())
        self.assertTrue((folder/'sky/front.png').exists())

    def test_conflicting_sources_stop_before_writing(self):
        for cmd in ('proto', 'bench'):
            for flag in ('--body-seed', '--system-seed'):
                r = subprocess.run([sys.executable, str(ROOT/'shipkit.py'), cmd, '--out', str(self.dest),
                                    '--backdrop', str(SOURCE), flag, 'one'], capture_output=True)
                self.assertEqual(r.returncode, 2)
                self.assertFalse(self.dest.exists())

    def test_invalid_sheet_metadata_is_rejected_and_local_files_survive_refresh(self):
        old = self.root / 'external'
        shutil.copytree(SOURCE, old)
        path = old / 'bodies' / 'star.json'
        for invalid in ({}, {'sizes': [None]}, {'sizes': [{'image': '../custom.png'}]},
                        {'sizes': [{'image': 'star.png', 'normal_map': 'other\\normal.png'}]}):
            path.write_text(json.dumps(invalid), encoding='utf8')
            self.assertIsInstance(cli.backdrop_files(old), str)
        for folder in ('bodies', 'sky'):
            target = self.dest / 'backdrop' / folder
            target.mkdir(parents=True)
            (target / 'custom.png').write_bytes(b'local')
        cli.bench_backdrop(cli.backdrop_files(SOURCE), self.dest)
        for folder in ('bodies', 'sky'):
            self.assertEqual((self.dest / 'backdrop' / folder / 'custom.png').read_bytes(), b'local')

    def test_layout_and_surface_seeds_are_independent(self):
        folder = self.dest / 'backdrop'
        files = cli.backdrop_files(SOURCE)
        cli.bench_backdrop(files, self.dest, layout=systems.generate('하늘'))
        first = (folder/'system.json').read_bytes()
        self.assertEqual(json.loads(first), systems.generate('하늘'))
        self.assertEqual((folder/'bodies/terran_field.png').read_bytes(), (SOURCE/'bodies/terran_field.png').read_bytes())
        cli.bench_backdrop(files, self.dest, {'terran_field.png': b'other'}, systems.generate('하늘'))
        self.assertEqual(first, (folder/'system.json').read_bytes())
        self.assertEqual((folder/'bodies/terran_field.png').read_bytes(), b'other')
        cli.bench_backdrop(files, self.dest)
        self.assertEqual(json.loads((folder/'system.json').read_bytes()), systems.default_layout())

    def test_only_selected_maps_pack_and_rebuild(self):
        files = cli.backdrop_files(SOURCE)
        folder = self.dest/'backdrop'/'bodies'
        for seed in ('mist', 'deneb', None):
            layout = systems.generate(seed)
            cli.bench_backdrop(files, self.dest, layout=layout)
            wanted = set(surfaces.FIELDS) | set(systems.fields(layout))
            self.assertEqual({f.name for f in folder.glob('*_field.png')}, {f'{n}_field.png' for n in wanted})
            self.assertEqual(len(list(folder.glob('*_field.png.import'))), len(wanted))
            for name in systems.fields(layout):
                self.assertIn('mipmaps/generate=true', (folder/f'{name}_field.png.import').read_text())
