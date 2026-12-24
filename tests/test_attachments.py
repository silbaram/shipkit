"""Geometry contracts at the ship's load-bearing joints, before export."""
import math
from pathlib import Path
import sys
import unittest

import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'shipkit'))
import balance
import shipspec
import spaceship_generator as sg
from export import face_groups
from geometry.blueprint import part
from geometry.cargo import add_cargo
from geometry.mesh import Tagger
from geometry.superstructure import add_canopy, add_nacelle, add_wing


class AttachmentTests(unittest.TestCase):
    def test_destroyer_ring_exhausts_stay_closer_to_the_central_nozzles_in_plan_view(self):
        self.addCleanup(shipspec.reset_scene)
        offsets = {}
        for seed, expected in ((8, 'nacelle_halo'), (27, 'nacelle_louver')):
            design, ship, _, _, _ = balance.build_role('destroyer', seed)
            self.assertEqual(design['seed'], f'destroyer-{seed}')
            self.assertIn(expected, [p['use'] for p in design['parts'] if p['at'] == 'wingtip'])
            mesh = ship.data
            xs = [v.co.x for v in mesh.vertices]
            engines = face_groups(mesh, lambda p: p.material_index == sg.Material.exhaust_burn, stacked=True)
            self.assertEqual(len(engines), 4 if seed == 8 else 11)
            # A FAR ship is about 40 pixels long. Compare the stagger of
            # the visible exhausts, independent of the mesh's origin.
            outer = max(engines, key=lambda e: abs(e[0].y))[0]
            inner = min(engines, key=lambda e: abs(e[0].y))[0]
            offsets[expected] = (inner.x - outer.x) / (max(xs) - min(xs))
        self.assertLess(abs(offsets['nacelle_halo']), .05)
        self.assertGreater(offsets['nacelle_louver'], .12)

    def block(self):
        bm = bmesh.new()
        self.addCleanup(bm.free)
        bmesh.ops.create_cube(bm, size=1)
        return bm

    def test_long_visor_overhang_starts_above_the_deck(self):
        bm = self.block()
        spec = part('canopy_visor_long')
        add_canopy(bm, next(f for f in bm.faces if f.normal.z > .99), spec)
        bm.normal_update()
        deck = [f for f in bm.faces if all(abs(v.co.z - .5) < 1e-6 for v in f.verts)]
        self.assertEqual(len(deck), 4)
        self.assertTrue(all(f.normal.z > .99 and all(loop.is_convex for loop in f.loops) for f in deck))
        sill = [v.co.x for v in bm.verts if abs(v.co.z - .54) < 1e-6]
        self.assertAlmostEqual(max(sill) - min(sill), spec['foot'][0], places=5)
        self.assertAlmostEqual((max(sill) + min(sill)) / 2, spec['shift_x'], places=5)

    def test_anvil_chamfer_crosses_both_short_shoulders(self):
        ob, _, data = shipspec.build(dict(hull='hull_anvil', seed='battleship-1', size=120,
                                          chamfer=.216, pod_rate=0, marks={}))
        # A single continuous strip crosses each transition on the upper flank.
        for x in (1.425, -1.525):
            with self.subTest(station=x):
                strips = [f for f in ob.data.polygons if abs((f.center + data['com']).x - x) < .001
                          and f.normal.y > .4 and f.normal.z > .5]
                self.assertEqual([len(f.vertices) for f in strips], [4])

    def test_canted_arms_have_solid_ends_and_an_open_middle(self):
        for name in ('arm_canted_short', 'arm_canted', 'arm_canted_long'):
            with self.subTest(name=name):
                bm = self.block()
                spec = part(name)
                tip = add_wing(bm, next(f for f in bm.faces if f.normal.y > .99), spec, False)
                end = tip.calc_center_bounds()
                self.assertAlmostEqual(end.y, .52 + spec['span'], places=5)
                self.assertAlmostEqual(end.x, (end.y - .5) * math.tan(math.radians(spec['cant_deg'])), places=5)
                tree = BVHTree.FromBMesh(bm)
                for t, solid in ((.12, True), (.5, False), (.89, True)):
                    p = Vector((0, .52, 0)).lerp(end, t)
                    hit = tree.ray_cast((p.x, p.y, 1), (0, 0, -1))[0]
                    self.assertEqual(hit is not None, solid, t)

    def test_swept_cruiser_pylon_seats_all_four_corners_inside_the_ring_pod(self):
        self.assert_pylon_contact(.1736, .22)

    def test_thick_frigate_wing_fits_the_flat_of_a_smaller_ring(self):
        self.assert_pylon_contact(.2812, .16)

    def assert_pylon_contact(self, height, radius):
        bm = self.block()
        Tagger(bm)  # Engine faces inherit the attachment's address.
        wing = next(f for f in bm.faces if f.normal.y > .99)
        for v in wing.verts:
            v.co.x *= .72
            v.co.z *= height
            v.co.y = 1.51335 - .21875 * v.co.x
        bm.normal_update()
        spec = dict(part('nacelle_halo'), at='wingtip', pylon=.1, radius=radius, length=1.4)
        root = next(iter(wing.verts))
        front = add_nacelle(bm, wing, spec, 'cruiser-2', 'wingtip')
        axis = front.calc_center_bounds()
        # The wing and pod are separate mesh islands. Find the outer cap
        # by connectivity so the test also catches an entirely floating pod.
        stack = [root]
        joined = {root}
        while stack:
            v = stack.pop()
            for e in v.link_edges:
                other = e.other_vert(v)
                if other not in joined:
                    joined.add(other)
                    stack.append(other)
        cap = max((f for f in bm.faces if f.verts[0] in joined), key=lambda f: f.calc_center_bounds().y)
        self.assertEqual(len(cap.verts), 4)
        for v in cap.verts:
            p = v.co
            self.assertLess(abs(p.x - (axis.x - .54 * spec['length'])), spec['length'] / 2)
            self.assertLess(abs(p.z - axis.z), spec['radius'] * math.tan(math.pi / 8))
            self.assertAlmostEqual(p.y, axis.y - .9 * spec['radius'], places=5)

    def test_cowl_saddle_preserves_rack_depth_and_intersects_vessel(self):
        bm = self.block()
        tags = Tagger(bm)
        spec = part('cargo_cowl')
        seat = add_cargo(bm, next(f for f in bm.faces if f.normal.y > .99), spec, tags, 'base')
        y = seat.calc_center_bounds().y
        self.assertAlmostEqual(y, .5 + spec['cover'][1] * spec['rack'], places=5)
        self.assertLess(max(v.co.x for v in seat.verts), spec['cover'][0] / 2)
        vessel = [v.co.y for v in bm.verts if abs(v.co.x) < .3]
        self.assertLess(min(vessel), y)
        self.assertGreater(max(vessel), y)

    def test_recentring_does_not_renumber_a_bank_of_nozzles(self):
        mesh = bpy.data.meshes.new('exhausts')
        self.addCleanup(bpy.data.meshes.remove, mesh)
        # The outer pair sits slightly aft of the inner pair after bevel.
        # The next bank must still sort after all four.
        centres = [(0, -3), (0, 3), (.00025, -1), (.00025, 1), (.5, -4)]
        verts = [(x, y + dy, z) for x, y in centres for dy, z in ((-.1, 0), (.1, 0), (0, .1))]
        mesh.from_pydata(verts, [], [(i, i + 1, i + 2) for i in range(0, len(verts), 3)])
        for shift in (0, .0004):
            for v in mesh.vertices:
                v.co.x += shift
            mesh.update()
            groups = face_groups(mesh, lambda p: True)
            self.assertEqual([round(c.y) for c, _, _ in groups], [-3, -1, 1, 3, -4])

    def test_stacked_nozzles_keep_their_numbers_when_bevel_reorders_faces(self):
        mesh = bpy.data.meshes.new('quad')
        self.addCleanup(bpy.data.meshes.remove, mesh)
        centres = [(1, 1), (-1, 1), (-1, -1), (1, -1)]
        verts = [(0, y + dy, z + dz) for y, z in centres for dy, dz in ((-.1, 0), (.1, 0), (0, .1))]
        mesh.from_pydata(verts, [], [(i, i + 1, i + 2) for i in range(0, 12, 3)])
        groups = face_groups(mesh, lambda p: True, stacked=True)
        self.assertEqual([(round(c.y), round(c.z)) for c, _, _ in groups],
                         [(-1, -1), (-1, 1), (1, -1), (1, 1)])


if __name__ == '__main__':
    unittest.main()
