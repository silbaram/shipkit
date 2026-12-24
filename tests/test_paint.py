"""Faction marking inks and per-face assignments before Blender exports COLOR_0."""
import json
from pathlib import Path
from random import Random
import sys
import unittest
from unittest.mock import patch

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'shipkit'))
import balance
import paint
import roles
import shipspec


def spec(look='sovereign'):
    return {'seed': 'cruiser-2', 'look': look, 'colors': paint.faction_colors(look, Random(0)),
            'spine': {'front': []}}


class MarkingInks(unittest.TestCase):
    def test_pearl_number_uses_palette_ink_and_keeps_gold_details(self):
        palette = json.loads((ROOT / 'design_system/tokens/palette.json').read_text('utf8'))
        ink = palette['factions']['sovereign']['markings']['ink_dark_hls']
        ship = spec()
        colors = ship['colors']
        hue, lightness, saturation = colors['trim']
        marks = paint.mark_colors(ship, colors['hull'][1])
        self.assertEqual(marks['num'], paint.hls(ink))
        self.assertEqual(marks['lin'], paint.hls(colors['trim']))
        for key in ('emb', 'unit', 'num_symbol', 'tally'):
            self.assertEqual(marks[key], paint.hls([hue, lightness * .85, saturation]), key)

    def test_dark_custom_hull_preserves_its_trim_ink(self):
        ship = spec()
        ship['colors']['hull'][1] = .2
        ship['colors']['trim'] = [.09, .72, .5]
        marks = paint.mark_colors(ship, .2)
        self.assertEqual(marks['num'], paint.hls([.09, .72 * .85, .5]))

    def test_other_factions_keep_their_own_number_rules(self):
        regular = spec('regular')
        self.assertEqual(paint.mark_colors(regular, .27)['num'], paint.hls(paint.INK['light']))
        regular['colors']['hull'][1] = .9
        self.assertEqual(paint.mark_colors(regular, .9)['num'],
                         paint.hls([regular['colors']['hull'][0], *paint.INK['dark'][1:]]))
        outlaw = spec('outlaw')
        outlaw['marks'] = {'band': True}
        self.assertEqual(paint.mark_colors(outlaw, .17)['num'], paint.hls(paint.OUTLAW_INK[2]))

    def test_corsair_numbers_keep_contrast_and_original_emblem_inks(self):
        ship = spec('outlaw')
        seen = set()
        for seed in range(32):
            ship['seed'] = seed
            marks = paint.mark_colors(ship, .17)
            original = marks['num_symbol']
            seen.add(tuple(original))
            expected = paint.INK['light'] if original == paint.hls(paint.OUTLAW_INK[1]) else None
            self.assertEqual(marks['num'], paint.hls(expected) if expected else original)
            self.assertEqual(marks['tally'], original)
        self.assertEqual(len(seen), 3)
        self.assertEqual(paint._number_ink(paint.hls(paint.INK['light']), Vector((.8, .8, .8))),
                         paint.hls(paint.INK['dark']))

    def test_number_block_separates_text_from_symbols_and_service_digits(self):
        mesh = bpy.data.meshes.new('marking_test')
        self.addCleanup(bpy.data.meshes.remove, mesh)
        mesh.from_pydata([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0), (.5, .5, 0)],
                         [], [(i, (i + 1) % 4, 4) for i in range(4)])
        mesh.attributes.new('addr', 'INT', 'FACE')
        mesh.attributes.new('decal', 'INT', 'FACE')
        # Two stacked text rows, the neighbouring emblem and a separate service label.
        for i, (address, decal) in enumerate([(0, -1), (0, -2), (0, 1), (1, -3)]):
            mesh.attributes['addr'].data[i].value = address
            mesh.attributes['decal'].data[i].value = decal
        ship = spec()
        paint.paint(mesh, ['mrk@num', 'mrk@svc'], ship)
        marks = paint.mark_colors(ship, ship['colors']['hull'][1])
        colors = mesh.color_attributes['Color'].data
        for face, kind in zip(mesh.polygons, ('num', 'num', 'emb', 'svc')):
            for i in face.loop_indices:
                self.assertEqual(tuple(colors[i].color), (*marks[kind], 1.0))


class SideNumbers(unittest.TestCase):
    def test_faction_marks_fit_tapered_or_crowded_panels(self):
        self.addCleanup(shipspec.reset_scene)
        for role, seed, look, mark in [('destroyer', 2, 'regular', 'emb'),
                                       ('carrier', 3, 'sovereign', 'lin'),
                                       ('carrier', 7, 'sovereign', 'lin'),
                                       ('carrier', 9, 'sovereign', 'lin')]:
            with self.subTest(role=role, seed=seed):
                _, _, _, built, _ = balance.build_role(role, seed, extra={'look': look})
                self.assertIn(mark, built['marks_built'])
        # Rebuild the narrower cruiser from before the recipe change.
        recipe = roles.recipe('cruiser')
        del recipe['shape_ranges'], recipe['proportion_ranges']
        del recipe['looks']['outlaw']['proportion_ranges']
        with patch.object(roles, 'recipe', return_value=recipe):
            _, _, _, built, _ = balance.build_role('cruiser', 8, extra={'look': 'outlaw'})
            self.assertIn('sla', built['marks_built'])

    def test_numbers_clear_the_nacelles_on_both_sides_without_moving_the_hull(self):
        self.addCleanup(shipspec.reset_scene)
        cases = [(role, 2) for role in ('corvette', 'cruiser', 'battleship', 'fighter')]
        # Shifted ring nacelle, louver pods, and a gun on a forward-canted support.
        cases.extend([('battleship', 26), ('battleship', 3), ('corvette', 21),
                      ('destroyer', 8), ('destroyer', 11)])
        for role, seed in cases:
            with self.subTest(role=role, seed=seed):
                design, ship, settings, built, _ = balance.build_role(role, seed)
                self.assertEqual(settings['look'], 'sovereign' if seed % 3 == 2 else 'regular')
                mesh = ship.data
                protected = settings['look'] == 'sovereign' and role in ('corvette', 'battleship', 'destroyer')
                distance = 1.12 * max(ship.dimensions)
                vertices = [v.co.copy() for v in mesh.vertices]
                tree = BVHTree.FromPolygons(vertices, [tuple(p.vertices) for p in mesh.polygons])
                tags = mesh.attributes['addr'].data
                digits = set()
                sides = set()
                for face in mesh.polygons:
                    if built['names'][tags[face.index].value] != 'mrk@num': continue
                    digits.update(face.vertices)
                    side = 1 if face.normal.y > 0 else -1
                    sides.add(side)
                    view = Vector((0, side, 0))
                    for i in face.vertices:
                        point = face.center.lerp(vertices[i], .95) + view * 1e-5
                        self.assertIsNone(tree.ray_cast(point, view)[0], (role, side, i))
                        if protected:
                            # Perspective is significant on the near side of a wide engine pod.
                            camera = view * distance
                            for ray in (camera - point, Vector((-.22, side, 0)), Vector((.22, side, 0))):
                                self.assertIsNone(tree.ray_cast(point, ray)[0], (role, side, i, ray))
                self.assertEqual(sides, {-1, 1})
                if settings['look'] == 'regular':
                    # The whole stencil is assigned a visible panel during placement.
                    continue
                with patch('geometry.markings._side_number', return_value=None):
                    original, _, base = shipspec.build(dict(design, materials=False))
                self.assertEqual(tuple(built['com']), tuple(base['com']))
                self.assertEqual(len(vertices), len(original.data.vertices))
                moved = {v.index for v in original.data.vertices if tuple(v.co) != tuple(vertices[v.index])}
                # The cruiser still needs the sliding fallback. The other examples
                # reserve an exposed face before the panel detail is applied.
                self.assertEqual(moved, digits if role == 'cruiser' else set())
