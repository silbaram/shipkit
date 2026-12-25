"""Material, UV and paint checks for the three faction finishes."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'shipkit'))
import paint
import uvbox
from textures import make_decals


class ShipFinish(unittest.TestCase):
    def mesh(self, vertices, faces):
        mesh = bpy.data.meshes.new('finish_test')
        self.addCleanup(bpy.data.meshes.remove, mesh)
        mesh.from_pydata(vertices, [], faces)
        mesh.update()
        return mesh

    def test_faction_machinery_and_canopies_match_palette(self):
        palette = json.loads((ROOT / 'design_system/tokens/palette.json').read_text('utf8'))
        for faction in palette['factions'].values():
            look = faction['shipkit_look']
            pbr = faction['pbr']
            with self.subTest(look=look), patch.object(paint, '_material', side_effect=lambda *args, **kw: kw):
                mats = paint.materials({'glow': (.1, .5)}, look)
                dark = mats[paint.M.hull_dark]
                self.assertEqual(dark['metal'], pbr['hull_dark']['metallic'])
                self.assertTrue(dark['mr'])
                low, high = pbr['hull_dark']['roughness_range']
                self.assertTrue(low <= dark['rough'] * .58 <= high)
                canopy = mats[paint.CANOPY]
                self.assertEqual(canopy['metal'], pbr['canopy']['metallic'])
                self.assertEqual(canopy['rough'], pbr['canopy']['roughness'])
                lights = mats[paint.LIGHTS]
                self.assertEqual(lights['rough'], faction['markings'].get('decal_roughness', .45))
                self.assertEqual(lights['strength'], paint.LAMP_GLOW)
                self.assertTrue(lights['blend'])

    def test_emblems_have_a_dark_border_and_clear_gutter(self):
        x, y = make_decals.grid(256, 256, -1.08, 1.08, -1.08, 1.08)
        for i in range(4):
            with self.subTest(emblem=i):
                mask = make_decals.sovereign(i, x, y)
                original = make_decals.down(mask)
                alpha, rgb = make_decals.outlined_gold(mask)
                border = (alpha == 1) & (original == 0)
                self.assertTrue(np.all(alpha >= original))
                self.assertTrue(border.any())
                self.assertLess(rgb[border].max(), .5)
                self.assertGreater(rgb[original == 1].min(), .7)
                self.assertFalse(alpha[[0, -1], :].any() or alpha[:, [0, -1]].any())

    def pixels(self, name):
        """A committed texture as rows from the bottom up, like UVs."""
        image = bpy.data.images.load(str(ROOT / 'shipkit/textures' / name))
        self.addCleanup(bpy.data.images.remove, image)
        out = np.empty(len(image.pixels), np.float32)
        image.pixels.foreach_get(out)
        return out.reshape(image.size[1], image.size[0], 4)

    def test_no_marking_reads_a_lamp_or_another_full_cell(self):
        """A marking is mapped to its cell's edge: filtering and mips read what lies beyond, round the atlas too."""
        atlas, glow = self.pixels('decals.png'), self.pixels('decals_emit.png')[..., :3]
        cells = {k: np.rint(np.array(v) * len(atlas)).astype(int) for k, v in paint.DECALS['cells'].items()}
        full = [k for k, (x0, y0, x1, y1) in cells.items()
                if k.startswith('hazard') or atlas[y0:y1, x0:x1, 3].min() == 1]
        self.assertEqual(sorted(full), ['hazard', 'hazard_worn', 'lamp.amber', 'lamp.green', 'lamp.red', 'lamp.white', 'solid'])
        for name in full:
            x0, y0, x1, y1 = cells[name]
            for other, (a0, b0, a1, b1) in cells.items():
                if other == name or (name.startswith('lamp.') and other.startswith('lamp.')):
                    continue
                apart = [min((lo2 - hi1) % len(atlas), (lo1 - hi2) % len(atlas)) if (lo2 >= hi1 or lo1 >= hi2) else 0
                         for lo1, hi1, lo2, hi2 in ((x0, x1, a0, a1), (y0, y1, b0, b1))]
                self.assertGreaterEqual(max(apart), make_decals.GAP, (name, other))
        step = len(atlas) // len(glow)
        for name, (x0, y0, x1, y1) in cells.items():
            if name.startswith('lamp.'):
                u, v = paint.LAMP_UV[name[5:]]
                want = np.array(paint.LAMP_RGB[name[5:]])
                for image in (atlas[..., :3], glow):
                    np.testing.assert_allclose(image[int(v * len(image)), int(u * len(image))], want, atol=.01)
                glow[y0 // step:y1 // step, x0 // step:x1 // step] = 0
        self.assertEqual(glow.max(), 0)                       # nothing but the lamps glows

    def test_plain_panel_preserves_uv_orientation_and_proportions(self):
        mesh = self.mesh([(-10, 2, 0), (-7, 2, 0), (-10, 3, 0), (-10, 2, -1)],
                         [(0, 1, 2), (0, 3, 1)])
        uvbox.box_uv(mesh)
        uv = mesh.uv_layers.active.data
        before = np.array([item.uv[:] for item in uv])
        center = json.loads((ROOT / 'shipkit/textures/hull.json').read_text())['far_uv']
        uvbox.plain_panel(mesh, center)
        after = np.array([item.uv[:] for item in uv])
        self.assertLessEqual(np.abs(after - center).max(), .015001)
        factor = np.ptp(after, axis=0).max() / np.ptp(before, axis=0).max()
        self.assertGreater(factor, 0)
        np.testing.assert_allclose(after - after[0], (before - before[0]) * factor, atol=1e-7)

    def test_ring_projection_leaves_the_adjacent_deck_alone(self):
        mesh = self.mesh([(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)],
                         [(0, 1, 2), (0, 3, 1)])
        uvbox.box_uv(mesh)
        uv = mesh.uv_layers.active.data
        deck, ring = mesh.polygons
        previous = [uv[i].uv[:] for i in deck.loop_indices]
        uvbox.plain_panel(mesh, (.4, .45), faces=iter([ring]))
        self.assertEqual(previous, [uv[i].uv[:] for i in deck.loop_indices])
        self.assertEqual(len({uv[i].uv[:] for i in ring.loop_indices}), 3)
        for i in ring.loop_indices:
            self.assertAlmostEqual(uv[i].uv.x, .4, delta=.015001)
            self.assertAlmostEqual(uv[i].uv.y, .45, delta=.015001)

    def test_wear_only_rubs_exposed_folds_and_protects_bands(self):
        for z, band in ((-1, False), (1, False), (-1, True)):
            with self.subTest(z=z, band=band):
                # A long hull makes both plates small enough for local edge wear.
                mesh = self.mesh([(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, z), (30, 0, 0)],
                                 [(0, 1, 2), (1, 0, 3)])
                mesh.attributes.new('addr', 'INT', 'FACE')
                mesh.attributes.new('band', 'INT', 'FACE')
                mesh.attributes['band'].data[0].value = int(band)
                colors = mesh.color_attributes.new('Color', 'FLOAT_COLOR', 'CORNER').data
                for c in colors:
                    c.color = (.1, .1, .1, 1)
                with patch.object(paint, '_pick', return_value=0):
                    paint.weather(mesh, ['F0'], {'seed': 'fold', 'look': 'regular'})
                for face in mesh.polygons:
                    changed = {mesh.loops[j].vertex_index for j in face.loop_indices if colors[j].color[0] > .11}
                    expected = {0, 1} if z < 0 and not (band and face.index == 0) else set()
                    self.assertEqual(changed, expected)


if __name__ == '__main__':
    unittest.main()
