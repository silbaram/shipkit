"""Nozzle sections and engine sockets, in the generator's +X-forward frame."""
from pathlib import Path
import sys
import unittest

import bpy
import bmesh
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'shipkit'))
import shipspec  # bind the generator's seeded streams
from export import face_groups
from geometry.engines import add_engine, add_nozzle
from geometry.mesh import Tagger
from geometry.streams import use
import paint
from spaceship_generator import Material


class NozzleTests(unittest.TestCase):
    def plate(self, width=2, height=2):
        bm = bmesh.new()
        self.addCleanup(bm.free)
        bmesh.ops.create_cube(bm, size=1)
        bmesh.ops.scale(bm, verts=bm.verts, vec=(1, width, height))
        Tagger(bm)
        bm.normal_update()
        return bm, next(f for f in bm.faces if f.normal.x < -.99)

    def emitters(self, bm):
        mesh = bpy.data.meshes.new('NozzleTest')
        try:
            bm.to_mesh(mesh)
            return face_groups(mesh, lambda p: p.material_index == Material.exhaust_burn, stacked=True)
        finally:
            bpy.data.meshes.remove(mesh)

    def test_socket_numbers_follow_banks_when_the_hull_origin_moves(self):
        # The aft pair straddles an absolute X rounding boundary in one profile.
        # Its leftmost nozzle must still come first, before the next bank.
        for shift in (0.0, .0003):
            with self.subTest(shift=shift):
                bm = bmesh.new()
                self.addCleanup(bm.free)
                for x, y in ((.0004, 1), (.002, -2), (.0006, -1)):
                    verts = [bm.verts.new((x + shift, y + dy, z))
                             for dy, z in [(-.1, -.1), (-.1, .1), (.1, .1), (.1, -.1)]]
                    bm.faces.new(verts).material_index = Material.exhaust_burn
                self.assertEqual([round(c.y) for c, _, _ in self.emitters(bm)], [-1, 1, -2])

    def test_one_centred_emitter_behind_each_lip(self):
        for style in ('square', 'ring', 'halo', 'bell'):
            for bell in (.8, 1.2):
                for width, height in ((2, 2), (4, 2), (2, 4)):
                    with self.subTest(style=style, bell=bell, size=(width, height)):
                        bm, plate = self.plate(width, height)
                        faces = add_nozzle(bm, plate, bell, style)
                        self.assertTrue(all(f.calc_area() > 1e-6 for f in faces))
                        self.assertTrue(all(e.is_contiguous or e.is_boundary for e in bm.edges))
                        glow = [f for f in faces if f.material_index == Material.exhaust_burn]
                        self.assertTrue(all(f.normal.x < 0 for f in glow))
                        rim = min(v.co.x for f in faces for v in f.verts)
                        self.assertLess(rim, min(v.co.x for f in glow for v in f.verts))
                        (centre, top, bottom), = self.emitters(bm)
                        self.assertAlmostEqual(centre.y, 0, places=5)
                        self.assertAlmostEqual(centre.z, 0, places=5)
                        self.assertAlmostEqual(top, -bottom, places=5)
                        self.assertLess(rim, centre.x)
                        self.assertLess(centre.x, plate.calc_center_bounds().x)

    def test_stern_view_separates_the_three_sections(self):
        # Cast from aft through the centre and successive radii. Both
        # reachability and the order of the surfaces matter here.
        for style in ('square', 'ring', 'halo'):
            with self.subTest(style=style):
                bm, plate = self.plate()
                add_nozzle(bm, plate, 1, style)
                bm.faces.ensure_lookup_table()
                tree = BVHTree.FromBMesh(bm)
                def hit(radius):
                    point, normal, index, _ = tree.ray_cast((-2, .86 * radius, .012), (1, 0, 0))
                    self.assertLess(normal.x, 0)
                    return bm.faces[index].material_index, point.x
                core, depth = hit(.01)
                if style == 'halo':
                    self.assertEqual(core, Material.hull_dark)
                    self.assertEqual(hit(.64)[0], Material.exhaust_burn)
                    self.assertEqual(hit(.88)[0], Material.hull_dark)
                    trim, lip = hit(.955)
                    self.assertEqual(trim, paint.TRIM)
                else:
                    self.assertEqual(core, Material.exhaust_burn)
                    liner, step = hit(.55)
                    self.assertEqual(liner, Material.hull_dark)
                    shell, lip = hit(.80)
                    self.assertEqual(shell, Material.hull)
                    self.assertLess(lip, step)
                    self.assertLess(step, depth)
                self.assertLess(lip, depth)

    def test_corsair_clamps_repeat_in_four_opposed_pairs(self):
        bm, plate = self.plate()
        faces = add_nozzle(bm, plate, 1, 'ring')
        lip = [f for f in faces if f.normal.x < -.999 and f.material_index != Material.exhaust_burn
               and f.calc_center_bounds().x < -.99]
        self.assertEqual(len(lip), 12)
        self.assertEqual([f.material_index for f in lip], [Material.hull, Material.hull, Material.hull_dark] * 4)

    def test_quad_ducts_and_bunched_cans_keep_separate_sockets(self):
        for style, count in (('square', [2, 2]), ('ring', 4)):
            with self.subTest(style=style):
                bm, plate = self.plate()
                use('quad', 'engines')
                add_engine(bm, plate, count, style)
                sockets = self.emitters(bm)
                self.assertEqual(len(sockets), 4)
                for (pos, top, bottom), y, z in zip(sockets, (-.5, -.5, .5, .5), (-.5, .5, -.5, .5)):
                    self.assertAlmostEqual(pos.y, y, places=5)
                    self.assertAlmostEqual(pos.z, z, places=5)
                    self.assertGreater(top * bottom, 0)


if __name__ == '__main__':
    unittest.main()
