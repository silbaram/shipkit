"""Deck clearances, panel proportions and faction-specific hull details."""
from pathlib import Path
import sys
import unittest

import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'shipkit'))
import shipspec
from geometry.armour import keel_panels, launcher_panels
from geometry.hull import service_panels
from spaceship_generator import Material


class ArmourTests(unittest.TestCase):
    def block(self, length, width, height):
        bm = bmesh.new()
        self.addCleanup(bm.free)
        bmesh.ops.create_cube(bm, size=1)
        bmesh.ops.scale(bm, verts=bm.verts, vec=(length, width, height))
        return bm

    def assert_skin(self, bm):
        bm.normal_update()
        self.assertTrue(all(e.is_manifold for e in bm.edges))
        self.assertTrue(all(f.calc_area() > 1e-7 for f in bm.faces))
        self.assertTrue(all(v.co.z <= .50001 and v.co.z >= -.50001 for v in bm.verts))

    def test_keel_is_flush_with_a_tapered_centre_and_lower_cheeks(self):
        bm = self.block(2.4, 1, 1)
        keel_panels(bm, next(f for f in bm.faces if f.normal.z < -.99))
        self.assert_skin(bm)
        tree = BVHTree.FromBMesh(bm)
        def height(x, y):
            return tree.ray_cast((x, y, -1), (0, 0, 1))[0].z
        self.assertAlmostEqual(height(0, 0), -.5, places=5)
        self.assertGreater(height(0, .34), height(0, 0))
        self.assertAlmostEqual(height(0, .34), height(0, -.34), places=5)
        self.assertGreater(height(.88, .19), height(-.35, .19))
        self.assertGreater(height(-.82, 0), height(0, 0))

    def test_launcher_keeps_its_original_seat_and_edges_on_a_sloped_deck(self):
        bm = self.block(1.5, 1, 1)
        top = next(f for f in bm.faces if f.normal.z > .99)
        for v in top.verts:
            v.co.z -= .04 * v.co.x
            v.co.y *= 1 - .12 * v.co.x
        bm.normal_update()
        perimeter = {v: v.co.copy() for v in top.verts}
        mount = [Vector((x, y, .5)) for x in (-.22, .22) for y in (-.13, .13)]
        self.assertTrue(launcher_panels(bm, top, mount))
        self.assertTrue(all(v.co == p for v, p in perimeter.items()))
        self.assertTrue(all(v.co.z + .04 * v.co.x <= .50001 for v in bm.verts))
        tree = BVHTree.FromBMesh(bm)
        for p in mount + [Vector((0, 0, .5))]:
            z = tree.ray_cast((p.x, p.y, 1), (0, 0, -1))[0].z
            self.assertAlmostEqual(z, .5 - .04 * p.x, places=5)

    def test_oversized_launcher_leaves_no_partial_recess(self):
        bm = self.block(1, 1, 1)
        f = next(f for f in bm.faces if f.normal.z > .99)
        for x, y in ((.42, .12), (.12, .42)):
            self.assertFalse(launcher_panels(bm, f, [Vector((x, y, .5))]))
            self.assertEqual((len(bm.faces), len(bm.verts)), (6, 8))

    def test_launcher_frame_only_on_free_space_around_a_fixed_bank(self):
        spec = dict(hull='hull_wide', nose='nose_chisel', seed='frigate-0', look='regular',
                    role='frigate', size=15.5, chamfer=.19, marks={}, pod_rate=0)
        def surround(part, **settings):
            _, _, data = shipspec.build(dict(spec, parts=[dict(use=part, at='base')], **settings))
            return 'launcher_surround' in data['detail'].values()
        self.assertTrue(surround('vls_cells'))
        self.assertFalse(surround('vls_cells', detail=False))
        self.assertFalse(surround('turret_rail'))

    def test_armour_joint_slants_and_the_access_cover_switches_ends(self):
        for look in ('regular', 'outlaw'):
            with self.subTest(look=look):
                bm = self.block(2.6, 1, 1)
                service_panels(bm, next(f for f in bm.faces if f.normal.y > .99), 'armour', look)
                self.assert_skin(bm)
                plates = [f for f in bm.faces if f.normal.y > .9999 and f.material_index == Material.hull
                          and f.calc_center_bounds().y < .49999]
                self.assertEqual(len(plates), 2)
                small, large = sorted(plates, key=lambda f: f.calc_area())
                self.assertLess(small.calc_center_bounds().y, large.calc_center_bounds().y)
                self.assertEqual(small.calc_center_bounds().x < 0, look == 'regular')
                self.assertTrue(any(abs(e.verts[0].co.z - e.verts[1].co.z) > .35 and
                                    abs(e.verts[0].co.x - e.verts[1].co.x) > .08 for e in large.edges))

    def test_vanguard_vent_has_two_pairs_and_a_flush_central_rib(self):
        for look, expected in (('regular', 4), ('outlaw', 3), ('sovereign', 2)):
            with self.subTest(look=look):
                bm = self.block(1.3, 1, 1)
                service_panels(bm, next(f for f in bm.faces if f.normal.z > .99), 'vent', look)
                self.assert_skin(bm)
                slots = [f for f in bm.faces if f.normal.z > .999 and f.material_index == Material.hull_dark]
                self.assertEqual(len(slots), expected)
                if look == 'regular':
                    self.assertEqual(sum(g.calc_center_bounds().x < 0 for g in slots), 2)
                    self.assertAlmostEqual(BVHTree.FromBMesh(bm).ray_cast((0, 0, 1), (0, 0, -1))[0].z, .5)

    def test_midship_armour_respects_equipment_and_detail_switch(self):
        spec = dict(hull='hull_knife', nose='nose_wedge', seed='destroyer-0', look='regular',
                    role='destroyer', size=20, chamfer=.25, marks={}, pod_rate=0, style={'bottom': [['none', 1]]})
        def details(**overrides):
            _, _, data = shipspec.build({**spec, **overrides})
            return data['detail'].values()
        self.assertIn('keel', details())
        self.assertNotIn('keel', details(detail=False))
        self.assertNotIn('keel', details(parts=[{'use': 'ventral_keel', 'at': 'base'}]))
        self.assertNotIn('keel', details(look='sovereign'))
        self.assertNotIn('keel', details(style={'bottom': [['disc', 1]]}))

    def test_stern_machinery_stays_inside_the_belly_frame(self):
        ob, _, data = shipspec.build(dict(hull='hull_knife', nose='nose_wedge', seed='destroyer-0',
                                          role='destroyer', look='regular', size=20.9, chamfer=.249,
                                          bevel_limit='ANGLE', bevel_profile=.5, marks={}, pod_rate=0,
                                          style={'bottom': [['plates', 1]]}))
        self.assertEqual(data['detail']['R0.bottom.1'], 'plates')
        for width in (5, 7.72, 10, 15, 20):
            with self.subTest(width=width):
                ob.modifiers['Bevel'].width = width
                mesh = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
                mesh.calc_loop_triangles()
                tags = mesh.attributes['addr'].data
                bottom = [t for t in mesh.loop_triangles
                          if data['names'][tags[t.polygon_index].value] == 'R0'
                          and (t.center + data['com']).z < -.13]
                self.assertTrue(bottom)
                self.assertFalse(any(t.normal.z > .1 for t in bottom))

    def test_high_profile_bevel_does_not_fold_the_keel_frame(self):
        ob, _, data = shipspec.build(dict(hull='hull_knife', nose='nose_wedge', seed='destroyer-0',
                                          role='destroyer', look='regular', size=20.9, chamfer=.249,
                                          bevel_limit='ANGLE', marks={}, pod_rate=0,
                                          style={'bottom': [['none', 1]]}))
        self.assertIn('keel', data['detail'].values())
        for width in (5, 7.72, 20):
            with self.subTest(width=width):
                ob.modifiers['Bevel'].width = width
                mesh = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
                mesh.calc_loop_triangles()
                bottom = [tri for tri in mesh.loop_triangles
                          if abs((tri.center + data['com']).x) < .6 and (tri.center + data['com']).z < -.13]
                self.assertTrue(bottom)
                self.assertFalse(any(tri.normal.z > .1 for tri in bottom))


if __name__ == '__main__':
    unittest.main()
