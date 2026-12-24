"""Regression tests for the optional PixelPlanets tools, without a renderer."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'shipkit'))
from commands import cli
import file_publish
from pixels import engine, normals, orbits, render, spec, systems
from pixels.output import staged_output
from godot_pack.project import project_output

EXAMPLES = engine.PROJECT / 'examples'


class PixelTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(redirect_stdout(StringIO()))
        self.sol = self.root / '항성계'
        self.earth = EXAMPLES / 'system/earth.json'

    def run_pixel(self, *argv):
        return cli.main(['pixel', *map(str, argv)])

    def test_extended_seed_is_explicit_in_live_scenes_and_legacy_specs_keep_their_mapping(self):
        data = dict(type='Islands', seed=1021, pixels=64)
        self.assertTrue(any('1000' in warning for warning in spec.validate(data)[1]))
        self.assertTrue(spec.validate(dict(data, extended_seed=1))[0])
        data['extended_seed'] = True
        self.assertEqual(spec.validate(data), ([], []))
        path = self.root / 'world.json'
        path.write_text(json.dumps(data), 'utf8')
        self.assertEqual(self.run_pixel('backdrop', path, self.sol, 'terra'), 0)
        text = (self.sol / 'terra.tscn').read_text('utf8')
        self.assertIn('extended_seed = true', text)
        self.assertIn('planet_seed = 1021', text)

    def test_lightweight_authoring(self):
        code = """
import shipkit, sys
from commands.cli import main
from pixels.jobs import PixelJob
assert main(['pixel', 'catalog', 'Islands']) == 0
assert main(['pixel', 'validate', 'pixelplanets/examples/system/sun.json']) == 0
assert not {'PIL', 'numpy', 'bpy', 'tkinter'} & sys.modules.keys()
"""
        subprocess.run([sys.executable, '-X', 'utf8', '-S', '-c', code], cwd=ROOT,
                       stdout=subprocess.PIPE, check=True)

    def test_only_renderers_need_godot_and_only_normals_and_ships_need_images(self):
        with patch('pixels.engine.godot', side_effect=ValueError('GODOT')) as godot, \
                patch('pixels.render.require_images', side_effect=ValueError('images')) as images:
            self.run_pixel('backdrop', EXAMPLES / 'battle/planet.json', self.root, 'live')
            godot.assert_not_called()
            images.assert_not_called()
            with self.assertRaisesRegex(ValueError, 'GODOT'):
                render.write_sheets(spec.read(self.earth), self.root / 'test.png')
            images.assert_not_called()
            with self.assertRaisesRegex(ValueError, 'images'):
                render.write_sheets(dict(spec.read(self.earth), normal_map=True), self.root / 'test.png')
            images.assert_called_once()
            model = self.root / 'ship.glb'
            model.touch()
            with patch('pixels.ships.require_images', side_effect=ValueError('images')) as required, \
                    patch('sys.stderr', StringIO()), self.assertRaises(SystemExit):
                self.run_pixel('ships', model, '--out', self.root / 'fleet')
            required.assert_called_once()
            godot.assert_called_once()

    def test_catalogue_matches_scenes_and_examples(self):
        self.assertEqual(len(spec.CATALOG), 12)
        for script in ('render_spec.gd', 'tools/godot/planet_live.gd', 'GUI/GUI.gd'):
            scene = (engine.PROJECT / script).read_text('utf8')
            for name in spec.CATALOG:
                entry = re.search(r'"' + re.escape(name) + r'": .*?"(?:res://)?(Planets/.*?\.tscn)"', scene)
                self.assertIsNotNone(entry, (script, name))
                self.assertTrue((engine.PROJECT / entry[1]).is_file())
        for folder in (EXAMPLES, ROOT / 'backdrop/examples/pixel_planets'):
            for path in folder.rglob('*.json'):
                if path.name == 'prompts.json' or 'shipkit-1' in path.parts:
                    continue
                with self.subTest(spec=path):
                    spec.read(path)

    def test_malformed_specs_and_limits(self):
        for data in (None, {}, {'type': []}, {'type': 'Star', 'normal_map': True},
                     {'type': 'Asteroid', 'extra': {'Asteroid': 1}},
                     {'type': 'Islands', 'colors': 1}, {'type': 'Islands', 'seed': False},
                     {'type': 'Terran Wet', 'pixels': [64, 64]},
                     {'type': 'Terran Dry', 'export': {'frames': 0}},
                     {'type': 'Galaxy', 'rotation': float('nan')},
                     {'type': 'Gas giant 2', 'pixels': 2048, 'export': {'columns': 3}}):
            with self.subTest(data=data), self.assertRaises(ValueError):
                spec.check(data)
        spec.check({'type': 'Islands', 'pixels': 4096}, live=True)
        with self.assertRaises(ValueError):
            spec.check({'type': 'Islands', 'pixels': [96]}, live=True)

    def test_output_boundaries(self):
        with self.assertRaises(ValueError):
            project_output(engine.PROJECT, 'proto')
        with self.assertRaises(ValueError):
            engine.output_folder(engine.PROJECT / 'Planets')
        for name in ['..', '..\\side', 'x/y', 'x"y', '']:
            with self.assertRaises(ValueError):
                engine.asset_name(name)
        source = self.root / 'earth.json'
        source.write_bytes(self.earth.read_bytes())
        with self.assertRaises(ValueError):
            render.render(source, source.with_suffix('.png'))
        self.assertEqual(source.read_bytes(), self.earth.read_bytes())
        editor_input = self.root / 'planet.spec.json'
        editor_input.write_bytes(self.earth.read_bytes())
        with patch('pixels.engine._run') as run, self.assertRaises(ValueError):
            engine.editor(self.root, editor_input)
        run.assert_not_called()
        for path in ('planet.spec.png', 'ships.png', 'system.png'):
            with self.assertRaises(ValueError):
                render.render(self.earth, self.root / path)
        self.assertEqual(editor_input.read_bytes(), self.earth.read_bytes())

    def test_live_scene_contains_renderer(self):
        self.run_pixel('backdrop', EXAMPLES / 'battle/planet.json', self.root, 'Planet', '--turn', '90')
        self.assertIn('turn_seconds = 90', (self.root / 'Planet.tscn').read_text('utf8'))
        self.assertTrue((self.root / 'planet_live.gd').is_file())
        self.assertEqual(len(list((self.root / 'Planets').rglob('*.gdshader'))), 17)
        self.assertTrue((self.root / 'PixelPlanets-LICENSE.txt').is_file())
        with patch('sys.stderr', StringIO()), patch('pixels.render.run_script') as draw, \
                self.assertRaises(SystemExit):
            self.run_pixel('bundle', self.earth, self.root, 'Planet')
        draw.assert_not_called()
        self.assertIn('planet_live.gd', (self.root / 'Planet.tscn').read_text('utf8'))

    def test_live_turn_from_studio_and_cli_override(self):
        source = self.root / 'paused.json'
        source.write_text(json.dumps(dict(type='Star', pixels=1024, turn_seconds=0)), 'utf8')
        self.run_pixel('backdrop', source, self.root, 'Paused')
        self.assertIn('turn_seconds = 0.0', (self.root / 'Paused.tscn').read_text('utf8'))
        self.run_pixel('backdrop', source, self.root, 'Reverse', '--turn', '-30')
        self.assertIn('turn_seconds = -30.0', (self.root / 'Reverse.tscn').read_text('utf8'))
        for invalid in (None, False, '0', float('inf')):
            with self.assertRaisesRegex(ValueError, 'turn_seconds'):
                spec.check(dict(type='Star', turn_seconds=invalid), live=True)

    def test_editor_enables_studio_actions_only_for_studio_jobs(self):
        with patch.object(engine, '_run'), patch.object(engine, 'godot', return_value='godot'), \
                patch('subprocess.call', return_value=0) as start:
            for value in ('0', '1'):
                with patch.dict('os.environ', SHIPKIT_STUDIO=value):
                    engine.editor(self.root, self.earth)
                args = start.call_args.args[0]
                self.assertEqual('--studio' in args, value == '1')
                self.assertEqual(Path(args[args.index('--') + 2]).name, 'input.json')

    @staticmethod
    def fake_render(script, source, target):
        assert script == 'render_spec.gd'
        target.write_bytes(str(spec.read(source)['pixels']).encode())

    def test_multisize_sheet_and_stale_output(self):
        with patch('pixels.render.run_script', side_effect=self.fake_render):
            self.run_pixel('bundle', self.earth, self.root)
        meta = json.loads((self.root / 'earth.json').read_text('utf8'))
        self.assertEqual([s['cell'] for s in meta['sizes']], [48, 96])
        self.assertEqual((meta['seed'], meta['rows'], meta['fps']), (321, 2, 8))
        with patch('pixels.render.run_script'), self.assertRaisesRegex(ValueError, 'missing'):
            render.render(self.earth, self.root / 'earth.png')
        self.assertEqual((self.root / 'earth_48.png').read_bytes(), b'48')

    def test_standalone_render_preserves_bundle_layout(self):
        source = self.root / 'other.spec.json'
        source.write_text('{"type":"Islands","pixels":48}', 'utf8')
        with patch('pixels.render.run_script', side_effect=self.fake_render) as draw:
            self.run_pixel('bundle', self.earth, self.root)
            # Same layout can be refreshed without changing the scene.
            render.render(self.earth, self.root / 'earth.png')
            before = {p: p.read_bytes() for p in self.root.iterdir()}
            draw.reset_mock()
            with self.assertRaisesRegex(ValueError, 'pixel bundle'):
                render.render(source, self.root / 'earth.png')
            draw.assert_not_called()
            self.assertEqual(before, {p: p.read_bytes() for p in self.root.iterdir()})
            self.run_pixel('bundle', source, self.root, 'earth')
            self.assertIn('path="earth.png"', (self.root / 'earth.tscn').read_text('utf8'))

    def test_planet_sheet_collision_with_individual_layer_and_reverse(self):
        source = self.root / 'other.spec.json'
        source.write_text('{"type":"Islands","pixels":32}', 'utf8')
        self.enterContext(patch('pixels.render.run_script', side_effect=self.fake_render))
        planet = self.root / 'earth.png'
        layer = self.root / 'earth_48.png'
        render.render(self.earth, planet)
        with self.assertRaisesRegex(ValueError, 'earth.json'):
            render.render(source, layer)
        self.assertEqual(layer.read_bytes(), b'48')
        self.assertFalse(layer.with_suffix('.json').exists())
        other = self.root / 'other'
        render.render(source, other / layer.name)
        with self.assertRaisesRegex(ValueError, 'earth_48.json'):
            render.render(self.earth, other / planet.name)
        self.assertEqual((other / layer.name).read_bytes(), b'32')
        self.assertFalse((other / 'earth_96.png').exists())

    def test_ship_normal_and_glow_are_not_replaced_by_a_planet(self):
        meta = dict(image='pilot.png', normal_map='pilot_normal.png', glow_map='pilot_glow.png')
        (self.root / 'pilot.json').write_text(json.dumps(meta), 'utf8')
        source = self.root / 'planet.spec.json'
        source.write_text('{"type":"Islands","pixels":32}', 'utf8')
        with patch('pixels.render.run_script', side_effect=self.fake_render):
            for name in ('pilot_normal.png', 'pilot_glow.png'):
                target = self.root / name
                target.write_bytes(b'keep')
                with self.assertRaisesRegex(ValueError, 'pilot.json'):
                    render.render(source, target)
                self.assertEqual(target.read_bytes(), b'keep')

    def test_ring_mask_matches_each_sheet_and_animation(self):
        data = dict(spec.read(EXAMPLES / 'system/ringed.json'), normal_map=True)
        source = self.root / 'test.spec.json'
        source.write_text(json.dumps(data), encoding='utf8')
        masks = []

        def draw(script, path, target):
            one = spec.read(path)
            if one.get('layers') == {'GasLayers': False}:
                self.assertEqual(one['export'], data['export'])
                self.assertFalse(target.exists())
                masks.append(target)
            self.fake_render(script, path, target)

        def normal(one, sheet, target, mask):
            self.assertEqual(mask.read_bytes(), sheet.read_bytes())
            target.write_bytes(mask.read_bytes())

        with patch('pixels.render.run_script', side_effect=draw), patch('pixels.render.require_images'), \
                patch('pixels.render.write_normal_map', side_effect=normal):
            self.run_pixel('bundle', source, self.root, 'ring')
        self.assertEqual(len(set(masks)), 2)
        for px in data['pixels']:
            self.assertEqual((self.root / f'ring_{px}_normal.png').read_bytes(), str(px).encode())
        self.assertFalse((self.root / 'ring.png').exists())

    def test_asteroid_distances_match_nearest_edge(self):
        try:
            import numpy as np
        except ImportError:
            self.skipTest('optional NumPy')
        rng = np.random.default_rng(23)
        for height, width in [(1, 9), (8, 1), (31, 11), (16, 27)]:
            y, x = np.indices((height, width))
            for fraction in (0, .01, .2, 1):
                edge = rng.random((height, width)) < fraction
                edge[0, 0] = True
                ey, ex = np.nonzero(edge)
                expected = ((y[..., None] - ey)**2 + (x[..., None] - ex)**2).min(axis=2)
                np.testing.assert_array_equal(normals._edge_distances(edge), expected)

    def test_animated_ring_only_flattens_the_covered_pixels_in_each_frame(self):
        try:
            import numpy as np
            from PIL import Image
        except ImportError:
            self.skipTest('optional NumPy and Pillow')
        sheet, mask, normal = (self.root / name for name in ('sheet.png', 'mask.png', 'normal.png'))
        data = {'type': 'Gas giant 2', 'pixels': 16, 'export': {'frames': 2, 'columns': 2}}
        Image.new('RGBA', (96, 48), 'white').save(sheet)
        ring = Image.new('RGBA', (96, 48))
        ring.putpixel((20, 24), (255, 255, 255, 255))
        ring.save(mask)
        normals.write_normal_map(data, sheet, normal, mask)
        pixels = np.asarray(Image.open(normal))
        self.assertEqual(list(pixels[24, 20]), [128, 128, 255, 255])
        self.assertFalse(np.array_equal(pixels[24, 20], pixels[24, 68]))

    def test_export_rolls_back_if_last_file_is_locked(self):
        before = {'a.png': b'old', 'b.png': b'old', 'z.json': b'old'}
        for name, value in before.items():
            (self.root / name).write_bytes(value)
        move = file_publish._move_new

        def fail_last(path, target):
            if path.name == 'z.json' and path.parent.name.startswith('.pixel-'):
                raise PermissionError('locked')
            return move(path, target)

        with patch.object(file_publish, '_move_new', fail_last), self.assertRaises(PermissionError):
            with staged_output(self.root, remove=[Path('a.png')]) as stage:
                for name in ('b.png', 'new.png', 'z.json'):
                    (stage / name).write_bytes(b'new')
        self.assertEqual({p.name: p.read_bytes() for p in self.root.iterdir()}, before)

    def test_ship_batch_failure_preserves_previous_fleet(self):
        out = self.root / 'fleet'
        out.mkdir()
        (out / 'a.png').write_bytes(b'old')
        (out / 'ships.json').write_bytes(b'{"ships":[]}')
        models = [self.root / name for name in ('a.glb', 'b.glb')]
        import struct
        for path in models:
            path.write_bytes(struct.pack('<4sIII4s', b'glTF', 2, 32, 4, b'JSON')
                             + b'{}  ' + struct.pack('<I4s', 0, b'BIN\0'))

        def bake(script, model, tmp, *args, **kwargs):
            if model == models[1].resolve():
                raise ValueError('second GLB failed')
            (Path(tmp) / 'info.json').write_bytes(b'{"sockets_m":{},"cell":12,"reach_m":1,"size_m":[1,2]}')

        self.enterContext(patch('pixels.ships.require_images'))
        self.enterContext(patch('pixels.ships.run_script', side_effect=bake))
        self.enterContext(patch('pixels.ships.shrink', return_value=([], [], [], 16)))
        sheet = self.enterContext(patch('pixels.ships.sheet'))
        sheet.return_value.save.side_effect = lambda path: Path(path).write_bytes(b'new')
        with patch('sys.stderr', StringIO()) as err, self.assertRaises(SystemExit):
            self.run_pixel('ships', *models, '--out', out)
        self.assertIn('second GLB failed', err.getvalue())
        self.assertEqual((out / 'a.png').read_bytes(), b'old')
        self.assertEqual((out / 'ships.json').read_bytes(), b'{"ships":[]}')
        self.assertEqual(len(list(out.iterdir())), 2)

    def test_system_rebake_removes_only_retired_files_and_rejects_edited_sources(self):
        self.enterContext(patch('pixels.render.run_script', side_effect=self.fake_render))
        self.run_pixel('system', 'new', self.sol, EXAMPLES / 'system/sun.json')
        source = self.root / 'body.json'
        source.write_bytes(b'{"type":"Islands","normal_map":false,"pixels":[64,96]}')
        add = ['system', 'add', self.sol, source, 'body', '--orbit', 250]
        self.run_pixel(*add)
        target = self.sol / 'body'
        custom = target / 'custom.txt'
        custom.write_bytes(b'keep')
        source.write_bytes(b'{"type":"Islands","normal_map":false,"pixels":128}')
        self.run_pixel(*add)
        self.assertEqual(list(target.glob('*.png')), [target / 'body.png'])
        before = (self.sol / 'system.json').read_bytes()
        remove = ['system', 'remove', self.sol, 'body']
        with patch('pixels.systems._sys_write_scene', side_effect=OSError('locked')), \
                patch('sys.stderr', StringIO()), self.assertRaises(SystemExit):
            self.run_pixel(*remove)
        self.assertEqual((self.sol / 'system.json').read_bytes(), before)
        self.assertEqual((target / 'body.png').read_bytes(), b'128')
        self.run_pixel(*remove)
        self.run_pixel(*add)
        saved = target / 'body.spec.json'
        saved.write_bytes(b'{"type":"Asteroid"}')
        for args in (add, remove):
            with patch('sys.stderr', StringIO()), self.assertRaises(SystemExit):
                self.run_pixel(*args)
        self.assertEqual(saved.read_bytes(), b'{"type":"Asteroid"}')
        self.assertEqual(custom.read_bytes(), b'keep')
        edited = b'{"type":"Asteroid", "normal_map":false, "pixels":32}'
        saved.write_bytes(edited)
        self.run_pixel('system', 'add', self.sol, saved, 'body', '--orbit', 310)
        self.assertEqual(saved.read_bytes(), edited)
        self.assertEqual((target / 'body.png').read_bytes(), b'32')

    def test_system_editing_keeps_moons_and_user_files_safe(self):
        self.enterContext(patch('pixels.render.run_script', side_effect=self.fake_render))
        self.run_pixel('system', 'new', self.sol, EXAMPLES / 'system/sun.json')
        source = self.root / 'body.json'
        source.write_text('{"type":"Islands","normal_map":false}', encoding='utf8')
        add = ['system', 'add', self.sol, source]
        self.run_pixel(*add, 'earth', '--orbit', 250)
        self.run_pixel(*add, 'moon', '--orbit', 120, '--around', 'earth')
        self.run_pixel(*add, 'moon', '--orbit', 125, '--period', 6)
        self.assertEqual(systems._load(self.sol)['bodies'][1]['around'], 'earth')
        before = (self.sol / 'system.json').read_bytes()
        with redirect_stdout(StringIO()), patch('sys.stderr', StringIO()):
            for args in ((*add, 'earth', '--orbit', 240, '--around', 'moon'),
                         ('system', 'remove', self.sol, 'earth'),
                         (*add, '../oops', '--orbit', 120), (*add, 'Earth', '--orbit', 300)):
                with self.assertRaises(SystemExit):
                    self.run_pixel(*args)
        self.assertEqual(before, (self.sol / 'system.json').read_bytes())
        custom = self.sol / 'moon' / 'custom.txt'
        custom.write_bytes(b'keep')
        self.run_pixel('system', 'remove', self.sol, 'moon')
        self.assertEqual(custom.read_bytes(), b'keep')
        self.assertNotIn('Orbit_moon', (self.sol / 'system.tscn').read_text('utf8'))
        self.assertIn('../planet_sprite.gd', (self.sol / 'earth/earth.tscn').read_text('utf8'))

    def test_foreign_and_unsafe_systems_are_rejected(self):
        path = self.root / 'system.json'
        for item in ({'format': 3, 'star': {}},
                     {'centre': {'name': '../x', 'spec': {'type': 'Star'}}, 'bodies': []}):
            path.write_text(json.dumps(item), encoding='utf8')
            with self.assertRaises(ValueError):
                systems._load(self.root)

    def test_reopening_a_broken_orbit_never_rewrites_the_project(self):
        data = orbits.create('sun', {'type': 'Star'})
        data = orbits.put(data, 'earth', {'type': 'Terran Wet'}, 200)
        data = orbits.put(data, 'moon', {'type': 'Asteroid'}, 45, around='earth')
        path = self.root / 'system.json'
        for parent in ('missing', 'earth', 'moon'):
            with self.subTest(parent=parent):
                data['bodies'][0]['around'] = parent
                original = json.dumps(data)
                path.write_text(original, encoding='utf8')
                with self.assertRaisesRegex(ValueError, 'cyclic orbit or missing parent'):
                    systems.load(self.root)
                self.assertEqual(path.read_text('utf8'), original)

    def test_orbit_edits_and_moon_positions_follow_godot(self):
        data = orbits.create('sun', {'type': 'Star', 'pixels': 64})
        rock = {'type': 'Asteroid', 'pixels': [16, 32]}
        data = orbits.put(data, 'moon', rock, 100, period=-4)
        data = orbits.put(data, 'earth', rock, 200, period=0, phase=90, diameter=64)
        data = orbits.put(data, 'moon', rock, 48, around='earth')
        self.assertEqual([b['name'] for b in orbits.ordered(data)], ['sun', 'earth', 'moon'])
        self.assertFalse(list(orbits.overlaps(data)))
        before = orbits.positions(data, 1)
        self.assertAlmostEqual(before['moon'][0], 0)
        self.assertAlmostEqual(before['moon'][1], 152)
        updated = orbits.put(data, 'earth', rock, 250)
        self.assertAlmostEqual(orbits.positions(updated, 1)['moon'][1], 202)
        self.assertEqual(orbits.positions(data, 1), before)
        self.assertNotIn('normal_map', rock)
        self.assertTrue(list(orbits.overlaps(orbits.put(data, 'moon', rock, 28))))
        self.assertTrue(list(orbits.overlaps(orbits.put(data, 'sibling', rock, 215))))
        self.assertNotIn('moon', orbits.positions(orbits.remove(data, 'moon'), 0))
        for name, parent in [('earth', 'moon'), ('moon', 'moon'), ('Moon', 'earth'), ('sun', 'sun')]:
            with self.assertRaises(ValueError):
                orbits.put(data, name, rock, 100, around=parent)
        with self.assertRaises(ValueError):
            orbits.remove(data, 'earth')
        with self.assertRaises(ValueError):
            orbits.create('earth', rock)

    def test_cli_render_preserves_newer_system_and_occupied_output(self):
        with patch('pixels.render.run_script', side_effect=self.fake_render):
            self.run_pixel('system', 'new', self.sol, EXAMPLES / 'system/sun.json')
        source = self.root / 'body.json'
        source.write_text('{"type":"Islands","normal_map":false}', 'utf8')
        record = self.sol / 'system.json'
        newer = orbits.put(systems.load(self.sol), 'other', spec.read(source), 100)
        occupied = self.sol / 'earth/earth.png'

        def concurrent_save(*args):
            self.fake_render(*args)
            record.write_text(json.dumps(newer), 'utf8')

        def concurrent_file(*args):
            self.fake_render(*args)
            occupied.parent.mkdir()
            occupied.write_bytes(b'user image')

        for draw in (concurrent_save, concurrent_file):
            with patch('pixels.render.run_script', side_effect=draw), patch('sys.stderr', StringIO()), \
                    self.assertRaises(SystemExit):
                self.run_pixel('system', 'add', self.sol, source, 'earth', '--orbit', 200)
            self.assertEqual(systems.load(self.sol), newer)
            self.assertFalse((self.sol / 'earth/earth.tscn').exists())
        self.assertEqual(occupied.read_bytes(), b'user image')

    def test_studio_save_reuses_sheets_and_detects_external_changes(self):
        from studio_system import SystemJob
        with patch('pixels.render.run_script', side_effect=self.fake_render):
            self.run_pixel('system', 'new', self.sol, EXAMPLES / 'system/sun.json')
            source = self.root / 'body.json'
            source.write_text('{"type":"Asteroid","normal_map":false}', 'utf8')
            self.run_pixel('system', 'add', self.sol, source, 'earth', '--orbit', 200)
        before = systems.load(self.sol)
        earth = before['bodies'][0]
        proposed = orbits.put(before, 'earth', earth['spec'], 275, period=0)
        with patch('subprocess.Popen') as process:
            self.assertIsNone(SystemJob.start(self.sol, before, proposed, 'earth'))
            process.assert_not_called()
        self.assertEqual(systems.load(self.sol), proposed)
        with self.assertRaisesRegex(ValueError, '외부'):
            SystemJob.start(self.sol, before, orbits.remove(before, 'earth'), 'earth')
        self.assertEqual(systems.load(self.sol), proposed)
        self.assertIn('radius = 275.0', (self.sol / 'system.tscn').read_text('utf8'))
        edited = self.sol / 'earth/earth.spec.json'
        edited.write_text('{"type":"Islands"}', 'utf8')
        with self.assertRaisesRegex(ValueError, 'edited spec'):
            SystemJob.start(self.sol, proposed, before, 'earth')
        self.assertEqual(edited.read_text('utf8'), '{"type":"Islands"}')

    def test_ship_validation_precedes_render(self):
        model = self.root / 'test.glb'
        model.touch()
        with patch('pixels.ships.run_script') as run, patch('sys.stderr', StringIO()):
            for inputs in ([model, model], [model, '--directions', '0'], [model, '--supersample', '-1']):
                with self.assertRaises(SystemExit):
                    self.run_pixel('ships', *inputs, '--out', self.root / 'fleet')
            run.assert_not_called()
        self.assertFalse((self.root / 'fleet').exists())


if __name__ == '__main__':
    unittest.main()
