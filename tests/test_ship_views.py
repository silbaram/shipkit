"""2.5D selection, source protection and caching without a renderer or Node."""
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'shipkit'))
from commands.cli import parser
from pixels import ships, stack, stack_pack
from pixels.delivery import copy_game_files
from pixels.sprite_sheet import SpriteSheet
from pixels.stack_source import read_model, signature, check_source
from ship_projections import PROJECTIONS
from studio_results import inspect_result

READY_CACHE = dict(voxels_per_metre=1, region_penalty=64, regions=[[[0, 0, 1, 1]]])


class ShipViews(unittest.TestCase):
    def setUp(self):
        self.work = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.model = self.work / '함선 02.glb'
        self.texture = self.work / 'paint.jpg'
        self.cache = self.work / 'cache'

    def glb(self, uri='paint.jpg', **fields):
        header = json.dumps(dict(images=[dict(uri=uri)], **fields)).encode()
        header += b' ' * (-len(header) % 4)
        raw = struct.pack('<4sIII4s', b'glTF', 2, 28+len(header), len(header), b'JSON')
        self.model.write_bytes(raw + header + struct.pack('<I4s', 0, b'BIN\0'))

    def test_invalid_pixel_scales_are_rejected_before_rendering(self):
        for value in (True, 1.5, '4.5', float('inf')):
            with self.assertRaisesRegex(ValueError, 'directions'):
                ships.validate_scale(value, .25)
        for value in (True, 'nan', 10**500):
            with self.assertRaisesRegex(ValueError, 'mpp'):
                ships.validate_scale(16, value)
        ships.validate_scale('32', '0.25')

    def test_sheet_reduction_preserves_lights_and_cancelling_normals(self):
        try:
            import numpy as np
            from PIL import Image
        except ImportError:
            self.skipTest('optional image dependencies')
        info = dict(cell=5, supersample=2, directions=1)
        for layer, value in [('color', (0, 140, 220)), ('glow', (255, 255, 255)),
                             ('normal', (0, 127, 127))]:
            image = Image.new('RGBA', (10, 10))
            image.paste((*value, 255), (4, 4, 6, 6))
            if layer == 'normal':
                image.paste((255, 128, 128, 255), (4, 4, 5, 6))
            image.save(self.work / f'{layer}_0.png')
        for outline in (False, True):
            colors, normals, lights, used = ships.shrink(self.work, info, 8, outline)
            self.assertEqual(used, 1)
            self.assertEqual(tuple(normals[0][2, 2]), (128, 128, 255, 255))
            self.assertGreater(colors[0][2, 2, 2], colors[0][2, 2, 1])
            self.assertEqual(np.count_nonzero(colors[0][:, :, 3]), 5 if outline else 1)
            np.testing.assert_array_equal(colors[0][:, :, 3], normals[0][:, :, 3])
            self.assertEqual(np.count_nonzero(lights[0][:, :, 3]), 1)
            self.assertEqual(lights[0][2, 2, 3], 255)

    def test_missing_and_escaping_textures_never_start_conversion(self):
        with patch('pixels.stack.dependency') as node:
            self.glb()
            with self.assertRaisesRegex(ValueError, 'paint.jpg'):
                stack.build(self.model, self.cache, .3)
            self.glb('../other.png')
            with self.assertRaises(ValueError):
                read_model(self.model)
            node.assert_not_called()
        self.assertFalse(self.cache.exists())

    def test_preview_dependencies_are_optional_and_inputs_invalidate_cache(self):
        self.glb()
        self.texture.write_bytes(b'first')
        with patch('pixels.stack._cached', return_value=READY_CACHE) as cached, patch('pixels.stack.dependency') as node:
            a = stack.build(self.model, self.cache, .3)
            b = stack.build(self.model, self.cache, .3)
            self.assertEqual(a, b)
            self.assertNotEqual(a, stack.build(self.model, self.cache, .4))
            self.texture.write_bytes(b'changed')
            self.assertNotEqual(a, stack.build(self.model, self.cache, .3))
            self.glb(extras={'seed': 2})
            self.assertNotEqual(b, stack.build(self.model, self.cache, .3))
            self.assertEqual(cached.call_count, 5)
            node.assert_not_called()
        with patch('pixels.stack.shutil.which', return_value=None):
            with self.assertRaisesRegex(ValueError, 'Node.js'):
                stack.build(self.model, self.cache, .3)
        self.assertFalse(self.cache.exists())

    def test_projection_defaults_and_mixed_folder_guard(self):
        model = self.work / 'fighter_02.glb'
        self.glb()
        self.model.rename(model)
        for projection, count in [('top', 16), ('oblique', 32), ('isometric', 32), ('dimetric', 32)]:
            folder = self.work / projection
            args = ['pixel', 'ships', str(model), '--out', str(folder)]
            if projection != 'top':
                args.extend(['--projection', projection])
            parsed = parser().parse_args(args)
            with patch('pixels.ships.require_images'), patch('pixels.ships._bake') as bake:
                ships.ships(parsed)
                self.assertEqual(bake.call_args.args[0].directions, count)
                other = {'top': 'oblique', 'oblique': 'top', 'isometric': 'dimetric', 'dimetric': 'isometric'}[projection]
                manifest = folder / 'ships.json'
                previous = json.dumps(dict(ships=[], projection=other))
                manifest.write_text(previous, 'utf8')
                with self.assertRaisesRegex(ValueError, '다른 폴더'):
                    ships.ships(parsed)
                self.assertEqual(manifest.read_text('utf8'), previous)
                bake.assert_called_once()

    def test_ship_runtime_conflicts_stop_before_rendering(self):
        self.glb()
        model = self.work / 'fighter.glb'
        self.model.rename(model)
        for view in ('isometric', 'dimetric'):
            for name in ('ship_iso.gd', 'ship_sprite.gd', 'ship_lit.gdshader'):
                folder = self.work / view / name
                folder.mkdir(parents=True)
                target = folder / name
                target.write_bytes(b'# custom script')
                args = parser().parse_args(['pixel', 'ships', str(model), '--out', str(folder), '--projection', view])
                with patch('pixels.ships.require_images'), patch('pixels.ships._bake') as bake:
                    with self.assertRaisesRegex(FileExistsError, name):
                        ships.ships(args)
                    bake.assert_not_called()
                self.assertEqual(list(folder.iterdir()), [target])
                self.assertEqual(target.read_bytes(), b'# custom script')

    def test_ship_runtime_reuses_identical_text_and_protects_late_edits(self):
        self.glb()
        model = self.work / 'fighter.glb'
        self.model.rename(model)
        folder = self.work / 'sprites'
        folder.mkdir()
        args = parser().parse_args(['pixel', 'ships', str(model), '--out', str(folder), '--projection', 'isometric'])
        target = folder / 'ship_iso.gd'
        template = ships.PROJECT / 'tools/godot' / target.name
        same = template.read_text('utf8').encode('utf-8-sig')
        target.write_bytes(same)
        with patch('pixels.ships.require_images'), patch('pixels.ships._bake', return_value=[]) as bake:
            ships.ships(args)
            self.assertEqual(target.read_bytes(), same)
            for existing in (True, False):
                if not existing:
                    target.unlink()

                def edit_while_baking(args, files, stage):
                    target.write_bytes(b'new local work')
                    (stage / 'fighter.png').touch()
                    return []

                bake.side_effect = edit_while_baking
                with self.assertRaisesRegex(FileExistsError, target.name):
                    ships.ships(args)
                self.assertEqual(target.read_bytes(), b'new local work')
                self.assertFalse((folder / 'fighter.png').exists())
                target.write_bytes(same)

    def test_grid_sheet_reopens_and_preserves_camera_on_game_export(self):
        for projection, slope, elevation in [('isometric', 3**-.5, 35.26438968), ('dimetric', .5, 30)]:
            preset = PROJECTIONS[projection]
            self.assertAlmostEqual(preset.squash, slope)
            self.assertAlmostEqual(preset.camera['elevation_deg'], elevation)
            self.assertEqual(preset.azimuth, 45)
            source = self.work / projection
            source.mkdir()
            path = source / 'test.json'
            frames = [{'socket_a': [1, 2]}, {'socket_a': [-1, -3]}]
            data = dict(projection=projection, cell=8, columns=2, directions=2, metres_per_pixel=.2,
                        image='test.png', normal_map='test_normal.png', glow_map='test_glow.png',
                        sockets_px=frames[0], sockets_by_frame_px=frames, center_m=[0, 0, 0],
                        squash=slope, **preset.camera)
            path.write_text(json.dumps(data), 'utf8')
            for key in ('image', 'normal_map', 'glow_map'):
                (source / data[key]).write_bytes(b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR' + struct.pack('>II', 16, 8))
            scene = source / 'test.tscn'
            scene.write_text(ships.tscn('test', data), 'utf8')
            for name in ('ship_sprite.gd', 'ship_iso.gd', 'ship_lit.gdshader', 'PixelPlanets-LICENSE.txt'):
                (source / name).touch()
            target = self.work / ('export-' + projection)
            copy_game_files('ships', path, target)
            self.assertTrue((target / 'ship_iso.gd').is_file())
            result, sheet = inspect_result(target / 'ships.json')
            self.assertEqual(result.variant, projection + ':2')
            self.assertEqual(sheet.turned_sockets(-1), {'socket_a': (-1, -3)})
            index = json.loads((target / 'ships.json').read_text('utf8'))
            for field in ('projection', 'elevation_deg', 'azimuth_deg', 'squash'):
                self.assertEqual(index[field], data[field])
            for bad in [dict(azimuth_deg=0), dict(elevation_deg=90), dict(center_m=None), dict(squash=.68),
                        dict(projection='oblique'), dict(projection='oblique', squash=.68),
                        dict(sockets_by_frame_px=[frames[0], {}]), dict(sockets_px={}), dict(projection='unknown')]:
                path.write_text(json.dumps(data | bad), 'utf8')
                with self.assertRaises(ValueError):
                    SpriteSheet.read(path)
            oblique = dict(data, projection='oblique')
            del oblique['azimuth_deg'], oblique['elevation_deg']
            path.write_text(json.dumps(oblique), 'utf8')
            with self.assertRaises(ValueError):
                SpriteSheet.read(path)
            oblique['squash'] = .68
            for metadata, scene_data in [(oblique, data), (data, oblique)]:
                path.write_text(json.dumps(metadata), 'utf8')
                scene.write_text(ships.tscn('test', scene_data), 'utf8')
                with self.assertRaisesRegex(ValueError, 'test.tscn'):
                    copy_game_files('ships', path, source / 'bad-pack')
                self.assertFalse((source / 'bad-pack').exists())

    def test_relink_follows_model_and_external_paint_not_the_filename(self):
        self.glb(nodes=[], scenes=[dict(nodes=[])])
        self.texture.write_bytes(b'paint')
        meta = {'source_id': signature(*read_model(self.model))}
        renamed = self.model.rename(self.work / 'renamed.glb')
        check_source(renamed, meta)
        self.texture.write_bytes(b'repainted')
        with self.assertRaisesRegex(ValueError, '원본'):
            check_source(renamed, meta)
        self.texture.write_bytes(b'paint')
        self.glb(extras={'seed': 2})
        self.model.replace(renamed)
        with self.assertRaisesRegex(ValueError, '원본'):
            check_source(renamed, meta)

    def test_ship_batch_will_not_replace_a_different_models_input_texture(self):
        out = self.work / 'shared paint'
        out.mkdir()
        tex = out / 'one_normal.png'
        tex.write_bytes(b'original paint')
        self.glb()
        first = self.model.rename(self.work / 'one.glb')
        self.glb('shared%20paint/one_normal.png')
        second = self.model.rename(self.work / 'two.glb')
        args = parser().parse_args(['pixel', 'ships', str(first), str(second), '--out', str(out)])
        with patch('pixels.ships.require_images'), patch('pixels.ships._bake') as bake:
            with self.assertRaisesRegex(ValueError, '원본 텍스처'):
                ships.ships(args)
            bake.assert_not_called()
        self.assertEqual(tex.read_bytes(), b'original paint')
        self.assertEqual(list(out.iterdir()), [tex])

    def test_malformed_glb_headers_report_errors_before_voxelization(self):
        self.glb()
        raw = self.model.read_bytes()
        with patch('pixels.stack.dependency') as node:
            for bad in [raw[:-1], raw[:20] + b'[]'.ljust(len(raw)-28) + raw[-8:],
                        raw[:12] + struct.pack('<I', len(raw)) + raw[16:]]:
                self.model.write_bytes(bad)
                with self.assertRaises(ValueError):
                    stack.build(self.model, self.cache, .3)
            node.assert_not_called()

    def test_preview_needs_a_finite_final_angle_even_after_a_zero_exit(self):
        args = parser().parse_args(['pixel', 'stack', str(self.model), '--view'])
        with patch('pixels.stack.build', return_value=self.cache / 'stack.json'), \
                patch('pixels.stack.godot', return_value='godot'), patch('subprocess.call', return_value=0):
            with self.assertRaisesRegex(ValueError, '종료 각도'):
                stack.stack(args)
        for bad in ('', 'nan', '-inf', '1e999', '12.5 deg'):
            with self.subTest(value=bad), self.assertRaisesRegex(ValueError, '종료 각도'):
                stack.preview_angle('SHIPKIT_ANGLE ' + bad)
        self.assertEqual(stack.preview_angle('ready\nSHIPKIT_ANGLE -1.25\nclosing\n'), 358.75)

    def test_quality_is_part_of_the_cache_key(self):
        self.glb()
        self.texture.write_bytes(b'paint')
        with patch('pixels.stack._cached', return_value=READY_CACHE):
            keys = {stack.build(self.model, self.cache, .3, q) for q in stack.QUALITY}
            self.assertEqual(len(keys), 4)
            self.assertEqual(stack.build(self.model, self.cache, .3),
                             stack.build(self.model, self.cache, .3, 'standard'))
            with self.assertRaises(ValueError):
                stack.build(self.model, self.cache, .3, 'unknown')

    def test_layer_packing_keeps_first_last_and_row_boundaries(self):
        for w, h, n in [(245, 107, 74), (256, 256, 256), (256, 1, 256), (1, 256, 256), (2, 2, 1)]:
            cols, rows = stack.layout((w, h, n))
            self.assertLessEqual(max(cols*w, rows*h), 4096)
            self.assertGreaterEqual(cols*rows, n)
            self.assertLess((rows-1)*cols, n)
            self.assertEqual(len({(i % cols, i // cols) for i in range(n)}), n)

    def test_game_stack_output_is_separate_and_never_replaces_an_existing_pack(self):
        model = self.work / 'fighter_01.glb'
        model.touch()
        target = self.work / '게임 묶음'
        target.mkdir()
        (target / 'keep.txt').write_text('keep', 'utf8')
        with patch('pixels.stack_pack.build_with_origin') as build:
            for folder in (target, self.cache / 'pack', self.cache, self.work):
                with self.assertRaises(ValueError):
                    stack_pack.export_stacks([model], folder, .3, self.cache)
            with self.assertRaisesRegex(ValueError, '중복'):
                stack_pack.export_stacks([model, model], self.work / 'duplicates', .3, self.cache)
            build.assert_not_called()
        self.assertEqual((target / 'keep.txt').read_text('utf8'), 'keep')

    def test_stack_pack_failure_does_not_publish_partial_runtime(self):
        model = self.work / 'fighter_01.glb'
        model.touch()
        out = self.work / 'fleet'
        with patch('pixels.stack_pack.build_with_origin', side_effect=ValueError('cancelled')):
            with self.assertRaisesRegex(ValueError, 'cancelled'):
                stack_pack.export_stacks([model], out, .3, self.cache)
        self.assertEqual(list(out.iterdir()), [])

    def test_cached_stack_needs_both_matching_atlases(self):
        import hashlib
        self.cache.mkdir()
        path = self.cache / 'stack.json'
        header = b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR' + struct.pack('>II', 144, 3)
        digest = hashlib.sha256(header).hexdigest()
        key = stack._cache_key(.3, 'standard', 'neutral', '0'*64)
        meta = dict(format=stack.FORMAT, size=[144, 3, 1], columns=1, key=key, ply2d=stack.VERSION,
                    quality='standard', faction='neutral', source_id='0'*64,
                    bounds=[[0, 0, 2, 3]], image_hash=digest, surface_hash=digest,
                    squash=.68, voxels_per_metre=4, metres_per_pixel=.3, center_m=[0]*3, sockets_m={})
        meta['manifest_hash'] = stack._manifest_digest(meta)
        path.write_text(json.dumps(meta), 'utf8')
        (self.cache / 'ply2d-LICENSE.txt').touch()
        (self.cache / 'slices.png').write_bytes(header)
        self.assertFalse(stack._cached(path, key))
        surface = self.cache / 'surface.png'
        surface.write_bytes(header)
        self.assertTrue(stack._cached(path, key))
        # The target 2m/px alone would allow reuse, but the original .3m/px
        # must also agree with the density inherited from an older cache.
        target = ('0'*64, 'neutral', 'standard', 2.)
        self.assertTrue(stack._cached(path, key, scale_for=target))
        for fields in (dict(voxels_per_metre=1), dict(resolution=144), dict(extent=143.999/4),
                       dict(center_m=[True, 0, 0]), dict(sockets_m={'gun': [1, False, 3]})):
            with self.subTest(inconsistent=fields):
                stack._save_info(self.cache, dict(meta, **fields))
                self.assertFalse(stack._cached(path, key, scale_for=target))
                self.assertFalse(stack._cached(path, key))
        for broken in ([], [[]], [None], [[[0, 0, 3, 3]]], [[[0, 0, 1.5, 2]]]):
            with self.subTest(regions=broken):
                stack._save_info(self.cache, dict(meta, regions=broken))
                self.assertFalse(stack._cached(path, key))
        for field, changed in [('metres_per_pixel', 1.5), ('quality', 'low'), ('faction', 'corsair'),
                               ('bounds', [[0, 0, 0, 0]]), ('center_m', [1, 0, 0]),
                               ('sockets_m', {'socket_engine_0': [1, 2, 3]}), ('voxels_per_metre', float('inf'))]:
            with self.subTest(field=field):
                path.write_text(json.dumps({**meta, field: changed}), 'utf8')
                self.assertFalse(stack._cached(path, key))
        path.write_text(json.dumps(meta), 'utf8')
        surface.write_bytes(header + b'changed')
        self.assertFalse(stack._cached(path, key))

    def test_legacy_ties_allow_exact_hits_but_never_infer_a_different_scale(self):
        info = dict(quality='standard', size=[144, 101, 48], voxels_per_metre=143.999/18.0625,
                    metres_per_pixel=.125)
        self.assertTrue(stack._same_resolution(info, .125))
        info['metres_per_pixel'] = .3
        self.assertFalse(stack._same_resolution(info, .125))
        # Below the lower clamp both potential rounded values are identical.
        self.assertTrue(stack._same_resolution(info, 18.0625/100.5))

    def test_cached_export_checks_source_and_all_oblique_frames(self):
        self.glb(nodes=[dict(name='socket_engine_0', translation=[1, 0, 0])], scenes=[dict(nodes=[0])])
        self.texture.write_bytes(b'paint')
        first = {'socket_engine_0': [1, 0]}
        meta = dict(source_id=signature(*read_model(self.model)), sockets_px=first, directions=2,
                    center_m=[0, 0, 0], metres_per_pixel=1, squash=.68,
                    sockets_by_frame_px=[first, {'socket_engine_0': [-1, 0]}])
        with patch('pixels.stack._cached', return_value=READY_CACHE) as cache:
            stack.build(self.model, self.cache, .3, references=[meta])
            with self.assertRaisesRegex(ValueError, '원본'):
                stack.build(self.model, self.cache, .3, references=[{'source_id': meta['source_id']}])
            meta['sockets_by_frame_px'][1]['socket_engine_0'][0] = 1
            with self.assertRaisesRegex(ValueError, '원본'):
                stack.build(self.model, self.cache, .3, references=[meta])
            self.texture.write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError, '원본'):
                stack.build(self.model, self.cache, .3, references=[meta])
            cache.assert_called_once()

    def test_same_resolution_reuses_verified_images_and_keeps_original_scale(self):
        from PIL import Image
        import hashlib
        self.glb()
        self.texture.write_bytes(b'paint')
        source = signature(*read_model(self.model))
        key = stack._cache_key(.3, 'standard', 'neutral', source)
        with patch('pixels.stack._cached', return_value=READY_CACHE):
            path = stack.build(self.model, self.cache, .3)
        path.parent.mkdir(parents=True)
        for name in ('slices.png', 'surface.png'):
            Image.new('RGBA', (144, 1), 'white').save(path.with_name(name))
        digest = hashlib.sha256(path.with_name('slices.png').read_bytes()).hexdigest()
        path.with_name('ply2d-LICENSE.txt').write_text('license')
        info = dict(format=stack.FORMAT, size=[144, 1, 1], columns=1, key=key, ply2d=stack.VERSION,
                    quality='standard', faction='neutral', source_id=source, extent=18.0625, resolution=144,
                    bounds=[[0, 0, 144, 1]], image_hash=digest, surface_hash=digest, squash=.68,
                    voxels_per_metre=143.999/18.0625, metres_per_pixel=.3, center_m=[0]*3, sockets_m={})
        stack._save_info(path.parent, info)
        before = path.read_bytes()
        with patch('pixels.stack.dependency', side_effect=ValueError('needs Node')) as node:
            scaled = stack.build(self.model, self.cache, .15)
            self.assertNotEqual(path, scaled)
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(stack._cached(scaled, scaled.parent.name)['metres_per_pixel'], .15)
            self.assertEqual(json.loads(scaled.read_text())['region_penalty'], 64)
            regenerated = self.work / 'regenerated'
            regenerated.mkdir()
            fresh = {k: v for k, v in info.items() if k != 'manifest_hash'}
            fresh.update(key=scaled.parent.name, metres_per_pixel=.15)
            stack._update_regions(path.with_name('slices.png'), fresh, .15)
            stack._save_info(regenerated, fresh)
            self.assertEqual(scaled.read_bytes(), (regenerated / 'stack.json').read_bytes())
            # A smaller on-screen hull reuses the atlas, with fewer subdivisions.
            small = stack.build(self.model, self.cache, .4)
            self.assertEqual(json.loads(small.read_text())['region_penalty'], 440)
            self.assertEqual(small.with_name('slices.png').read_bytes(), scaled.with_name('slices.png').read_bytes())
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(stack.build(self.model, self.cache, .15), scaled)
            node.assert_not_called()
            # 144.5 rounds up in the JS converter.
            with self.assertRaisesRegex(ValueError, 'needs Node'):
                stack.build(self.model, self.cache, .125)
            old = self.work / 'legacy'
            info.pop('extent')
            info.pop('resolution')
            stack._copy_scale(path.parent, old / key, info, .3)
            original = old / key / 'stack.json'
            raw = original.read_bytes()
            first = stack.build(self.model, old, .15)
            data = json.loads(first.read_text('utf8'))
            self.assertEqual(data['metres_per_pixel'], .15)
            self.assertEqual(data['regions'], [[[0, 0, 144, 1]]])
            self.assertEqual(original.read_bytes(), raw)
            with patch('pixels.stack.draw_regions', side_effect=ImportError):
                self.assertEqual(stack.build(self.model, old, .3), original.resolve())
            upgraded = stack.build(self.model, old, .3)
            self.assertIn('regions', json.loads(upgraded.read_text('utf8')))
            self.assertEqual(original.read_bytes(), raw)
            self.assertEqual(stack.build(self.model, old, .15).name, 'stack.json')
            for p in (path, scaled, small):
                p.with_name('surface.png').write_bytes(b'damaged')
            with self.assertRaisesRegex(ValueError, 'needs Node'):
                stack.build(self.model, self.cache, .5)

    def test_lower_face_needs_coverage_on_both_half_steps(self):
        from PIL import Image
        from pixels.stack_geometry import draw_regions
        # The upper face at x=63 is missing. The lower face at x=62 can
        # show through it and the hole two texels away in the next layer.
        atlas = Image.new('RGBA', (256, 128), 'white')
        atlas.putpixel((63, 64), (0, 0, 0, 0))
        atlas.putpixel((128+64, 64), (0, 0, 0, 0))
        path = self.work / 'holes.png'
        atlas.save(path)
        for penalty in (64, 440):
            lower, _ = draw_regions(path, dict(size=[128, 128, 2], columns=2, squash=.68), penalty)
            self.assertTrue(any(l <= 62 < r and t <= 64 < b for l, t, r, b in lower))

    def test_regions_only_skip_texels_covered_from_every_heading(self):
        from PIL import Image
        from pixels.stack_geometry import draw_regions
        atlas = Image.new('RGBA', (256, 128), 'white')
        atlas.putpixel((192, 64), (0, 0, 0, 0))
        path = self.work / 'slices.png'
        atlas.save(path)
        lower, upper = draw_regions(path, dict(size=[128, 128, 2], columns=2, squash=.68), 64)
        self.assertEqual(upper, [[0, 0, 128, 128]])
        self.assertLess(sum((r-l)*(b-t) for l, t, r, b in lower), 128**2)
        for y in range(128):
            for x in range(128):
                count = sum(l <= x < r and t <= y < b for l, t, r, b in lower)
                self.assertLessEqual(count, 1)
                if min(x, y, 127-x, 127-y) < 1 or max(abs(x-64), abs(y-64)) <= 1:
                    self.assertEqual(count, 1)
