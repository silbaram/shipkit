"""Offline notice selection, re-export and conflict handling."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import struct
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'shipkit'))
import credits
import glb
from pixels import delivery, scenes, ships, stack_pack
from pixels.output import staged_output
from pixels.stack_source import faction_for
from studio_files import copy_pack
from studio_results import inspect_result


class CreditTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(redirect_stderr(StringIO()))
        self.enterContext(redirect_stdout(StringIO()))

    def test_software_and_generated_content_notices(self):
        original = (ROOT / 'licenses/SpaceshipGenerator-LICENSE.txt').read_text('utf8')
        self.assertIn('2016 Michael Davies', original)
        self.assertIn('creativecommons.org/licenses/by/3.0/', original)
        self.assertIn('SIL OPEN FONT LICENSE', (ROOT / 'pixelplanets/Silkscreen-OFL.txt').read_text('utf8'))
        content = credits.text(credits.parts('model', ['shipkit']))
        self.assertIn('silbaram and Shipkit contributors', content)
        self.assertIn('Michael Davies', content)
        self.assertIn('CC BY 3.0', content)
        self.assertNotIn('Deep-Fold', content)
        self.assertNotIn(str(ROOT), content)

    def test_unmarked_import_and_old_sheets_are_not_relicensed(self):
        model = self.root / 'fighter_01.glb'
        glb.write(model, {'nodes': [{'extras': {'shipkit_faction': 'corsair'}}]}, b'')
        self.assertEqual(credits.origin(model), 'unmarked')
        text = credits.text(credits.parts('ships', [credits.origin(model)]))
        self.assertNotIn('CC BY', text)
        self.assertIn('original terms', text)
        legacy = credits.text(credits.parts('ships', [None]))
        self.assertIn('Shipkit-generated ships only', legacy)
        glb.write(model, {'nodes': [{'extras': {'shipkit': 1}}]}, b'')
        self.assertEqual(credits.origin(model), 'shipkit')

    def test_boolean_or_text_tag_is_not_a_shipkit_format_version(self):
        model = self.root / 'external.glb'
        for marker in (True, '1', 1.0, 0, None):
            with self.subTest(marker=marker):
                data = {'nodes': [{'extras': {'shipkit': marker, 'shipkit_faction': 'corsair'}}]}
                glb.write(model, data, struct.pack('<I4s', 0, b'BIN\0'))
                self.assertEqual(credits.origin(model), 'unmarked')
                self.assertEqual(ships._identity(model)[1], 'unmarked')
                self.assertEqual(faction_for(model, data), 'neutral')

    def test_studio_3d_copy_credits_the_delivered_model(self):
        model = self.root / 'fighter_01.glb'
        glb.write(model, {'nodes': []}, b'')
        blueprint = model.with_suffix('.spec.json')
        blueprint.write_bytes(b'{}')
        (self.root / 'fleet.json').write_bytes(b'[]')
        ship = SimpleNamespace(folder=self.root, model=model, blueprint=blueprint, row={'textures': []},
                               design=SimpleNamespace(seed=7, profile='game'), load=lambda: None)
        target = copy_pack(ship, self.root / 'game-copy')
        text = (target / credits.NAME).read_text('utf8')
        self.assertIn('original terms', text)
        self.assertNotIn('CC BY', text)

    def test_single_sheet_index_is_portable_and_retains_oblique_settings(self):
        path = self.root / 'one.json'
        data = dict(cell=2, directions=1, columns=1, metres_per_pixel=.25, projection='oblique',
                    squash=.68, sockets_by_frame_px=[{}], source_id='1'*64, ship_origin='shipkit',
                    image='one.png', normal_map='one_normal.png', glow_map='one_glow.png')
        path.write_text(json.dumps(data), 'utf8')
        png = b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR' + struct.pack('>II', 2, 2)
        for key in ('image', 'normal_map', 'glow_map'):
            (self.root / data[key]).write_bytes(png)
        (self.root / 'one.tscn').write_text(ships.tscn('one', data), 'utf8')
        for name in ('ship_sprite.gd', 'ship_lit.gdshader', 'PixelPlanets-LICENSE.txt'):
            (self.root / name).touch()
        (self.root / 'ships.json').write_text('{"private":"other ships"}', 'utf8')
        target = self.root / 'selected'
        delivery.copy_game_files('ships', path, target)
        result, sheet = inspect_result(target / 'ships.json')
        self.assertEqual((result.kind, sheet.projection, sheet.mpp), ('ships', 'oblique', .25))
        index = json.loads((target / 'ships.json').read_text('utf8'))
        self.assertEqual(index['squash'], .68)
        self.assertNotIn('private', index)
        self.assertEqual(index['ships'][0]['ship_origin'], 'shipkit')

    def test_mixed_stack_exports_use_the_selected_ship_without_its_original_model(self):
        cache = self.root / 'cache'
        cache.mkdir()
        for layer in ('slices', 'surface'):
            (cache / (layer + '.png')).write_bytes(b'atlas')
        manifest = cache / 'stack.json'
        data = dict(size=[2, 2, 1], columns=1, bounds=[[0, 0, 2, 2]], squash=.68, center_m=[0]*3,
                    sockets_m={}, voxels_per_metre=4, metres_per_pixel=.3, quality='low',
                    faction='neutral', source_id='0'*64)
        manifest.write_text(json.dumps(data), 'utf8')
        models = [self.root / 'kit.glb', self.root / 'custom.glb']
        binary = struct.pack('<I4s', 0, b'BIN\0')
        glb.write(models[0], {'nodes': [{'extras': {'shipkit': 1}}]}, binary)
        glb.write(models[1], {'nodes': []}, binary)
        out = self.root / 'stacks'

        def build_snapshot(model, *_):
            # The original file can change after the voxelizer reads it.
            glb.write(model, {'nodes': []}, binary)
            return manifest

        with patch('pixels.stack._build', side_effect=build_snapshot):
            stack_pack.export_stacks(models, out, .3, cache, quality='low')
        mixed = (out / credits.NAME).read_text('utf8')
        self.assertIn('original terms', mixed)
        self.assertIn('CC BY 3.0', mixed)
        for model in models:
            model.unlink()
            game = self.root / model.stem
            delivery.copy_game_files('stack', out / (model.stem + '.tscn'), game)
            notice = (game / credits.NAME).read_text('utf8')
            self.assertIn('Daniel White', notice)
            self.assertEqual('CC BY 3.0' in notice, model.stem == 'kit')
            self.assertNotIn('Deep-Fold', notice)
            delivered = json.loads((game / 'ships.json').read_text('utf8'))
            self.assertEqual([s['name'] for s in delivered['ships']], [model.stem])
            self.assertEqual(delivered['quality'], 'low')
            result, (row, _) = inspect_result(game / 'ships.json')
            self.assertEqual(result.kind, 'stack')
            self.assertEqual(row['ship_origin'], 'shipkit' if model.stem == 'kit' else 'unmarked')
            delivered['ships'][0]['ship_origin'] = 'unknown'
            (game / 'ships.json').write_text(json.dumps(delivered), 'utf8')
            with self.assertRaisesRegex(ValueError, '출처'):
                delivery.copy_game_files('stack', result.path, self.root / 'rejected')
            self.assertFalse((self.root / 'rejected').exists())

    def test_edited_pixel_license_blocks_refresh_without_changing_other_files(self):
        spec = self.root / 'source.json'
        spec.write_text(json.dumps(dict(type='Star', seed=4, pixels=64)), 'utf8')
        scenes.backdrop(spec, self.root, 'star')
        notice = self.root / 'PixelPlanets-LICENSE.txt'
        notice.write_bytes(b'my custom notice')
        scene = self.root / 'star.tscn'
        before = scene.read_bytes()
        with self.assertRaisesRegex(FileExistsError, 'PixelPlanets-LICENSE'):
            scenes.backdrop(spec, self.root, 'star', 17)
        self.assertEqual(notice.read_bytes(), b'my custom notice')
        self.assertEqual(scene.read_bytes(), before)

    def test_user_credit_survives_and_repeated_exports_do_not_proliferate(self):
        spec = self.root / 'input.json'
        spec.write_text(json.dumps(dict(type='Star', seed=1, pixels=64)), 'utf8')
        existing = self.root / 'CREDITS.txt'
        existing.write_bytes(b'my game')
        for _ in range(2):
            scenes.backdrop(spec, self.root, 'sun')
        self.assertEqual(existing.read_bytes(), b'my game')
        extra, = self.root.glob('Shipkit-*CREDITS.txt')
        self.assertIn('Deep-Fold', extra.read_text('utf8'))
        self.assertNotIn('CC BY', extra.read_text('utf8'))

    def test_non_utf8_notice_is_preserved_and_identified_as_a_conflict(self):
        notice = self.root / 'PixelPlanets-LICENSE.txt'
        notice.write_bytes(b'\xff\xfeU\x00')
        with self.assertRaisesRegex(FileExistsError, 'PixelPlanets-LICENSE.txt'):
            with staged_output(self.root) as stage:
                (stage / notice.name).write_bytes(b'license')
                (stage / 'output.png').write_bytes(b'new')
        self.assertEqual(notice.read_bytes(), b'\xff\xfeU\x00')
        self.assertFalse((self.root / 'output.png').exists())

    def test_local_file_appearing_while_staging_is_protected(self):
        with self.assertRaises(FileExistsError):
            with staged_output(self.root) as stage:
                credits.write(stage, credits.parts('render'), existing=self.root)
                (stage / 'A.png').write_bytes(b'new')
                (self.root / credits.NAME).write_bytes(b'local')
        self.assertEqual((self.root / credits.NAME).read_bytes(), b'local')
        self.assertFalse((self.root / 'A.png').exists())

    def test_custom_sky_does_not_claim_the_builtin_images(self):
        notice = credits.text(credits.parts('custom-project', ['shipkit']))
        self.assertIn('Custom backdrop', notice)
        self.assertNotIn('Deep-Fold', notice)
        self.assertNotIn('Ashima', notice)
        self.assertIn('CC BY 3.0', notice)
