"""Weapon geometry and firing envelopes in the generator's +X-forward frame."""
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
import roles
import weapons
from geometry.blueprint import part
from geometry.outfitting import add_prow
from profiles import PROFILES
from spaceship_generator import Material


class WeaponGeometryTests(unittest.TestCase):
    def mesh(self):
        bm = bmesh.new()
        self.addCleanup(bm.free)
        return bm

    def make(self, kind, up=1, level=0, **options):
        bm = self.mesh()
        layer = bm.faces.layers.int.new('turret')
        kit = weapons.Kit(bm)
        if kind in weapons.PIVOTS:
            kit.turret = 0
            weapons.TYPES[kind](kit, Vector(), 1, up, options, level)
        else:
            weapons.TYPES[kind](kit, Vector(), 1, up, options)
        kit.finish(layer=layer)
        bm.normal_update()
        bm.faces.ensure_lookup_table()
        self.assertTrue(all(f.calc_area() > 1e-7 for f in bm.faces))
        return bm, layer

    def test_muzzle_does_not_depend_on_its_first_corner(self):
        """Blender starts a cap at a corner picked by memory order: the same seed must still sink the same muzzle."""
        for at in (Vector((.8937, -.0266, .3818)), Vector((1.2884, .0612, -.4643)), Vector((1.9004, .9443, .2089))):
            ring = [at + Vector((0, math.cos(a), math.sin(a))) * .0237 for a in (math.pi * i / 9 for i in range(18))]
            made = set()
            for first in range(18):
                bm = self.mesh()
                verts = [bm.verts.new(p) for p in ring]
                bm.faces.new(verts[first:] + verts[:first])
                weapons.Kit(bm)._recess(verts, Vector((1, 0, 0)), .0067, .0112, None, Material.hull_dark, None)
                made.add(tuple(sorted(tuple(v.co) for v in bm.verts)))
            self.assertEqual(len(made), 1)

    def test_wide_end_of_bearing_always_faces_deck(self):
        for kind in weapons.PIVOTS:
            for sign in (-1, 1):
                with self.subTest(weapon=kind, up=sign):
                    bm, tag = self.make(kind, sign)
                    ring = {v for f in bm.faces if f[tag] == -2 for v in f.verts}
                    wide = max(v.co.xy.length for v in ring if sign * v.co.z < .1)
                    narrow = max(v.co.xy.length for v in ring if sign * v.co.z > .2)
                    self.assertGreater(wide, narrow)

    def test_gun_tips_keep_reach_and_recess_moves_with_pitch(self):
        for kind, look, y, z, reach, depth, mat in (
                ('cannon', 'outlaw', .21, .55, 2.06, .045, Material.hull_dark),
                ('laser', 'sovereign', 0, .50, 3.1, .04, Material.glow_disc)):
            for up in (-1, 1):
                with self.subTest(weapon=kind, up=up):
                    bm, tag = self.make(kind, up, look=look)
                    hit, n, index, _ = BVHTree.FromBMesh(bm).ray_cast((4, y, up * z), (-1, 0, 0))
                    self.assertAlmostEqual(hit.x, reach - depth, places=5)
                    self.assertGreater(n.x, .99)
                    self.assertEqual(bm.faces[index][tag], 2)
                    self.assertEqual(bm.faces[index].material_index, mat)
                    self.assertAlmostEqual(max(v.co.x for v in bm.verts), reach, places=5)

    def test_six_rotary_tips_clear_the_clamp_before_the_joined_lods(self):
        for level in range(4):
            with self.subTest(level=level):
                bm, _ = self.make('rotary', level=level)
                self.assertLessEqual(max(v.co.x for v in bm.verts), weapons.muzzle_reach('rotary', {}) + 1e-6)
                if level >= 2:
                    self.assertFalse(any(e.is_boundary for e in bm.edges))
                    continue
                tree = BVHTree.FromBMesh(bm)
                tips = [v.co for v in bm.verts if v.is_boundary and abs(v.co.x - 2.12) < 1e-5]
                for i in range(6):
                    angle = math.tau * i / 6
                    origin = (3, .14 * math.cos(angle), .55 + .14 * math.sin(angle))
                    ring = [p for p in tips if math.dist((p.y, p.z), origin[1:]) < .051]
                    self.assertEqual(len(ring), weapons.SIDES['sleeve'][level])
                    hit = tree.ray_cast(origin, (-1, 0, 0))[0]
                    self.assertLess(hit.x, .62 + 1.5)

    def test_vls_lids_stay_below_the_vertical_ejection_socket(self):
        for up in (-1, 1):
            bm = self.mesh()
            kit = weapons.Kit(bm)
            socket = weapons._vls(kit, Vector(), 1, up, {})
            kit.finish()
            bm.normal_update()
            tree = BVHTree.FromBMesh(bm)
            for x in (-.55, 0, .55):
                for y in (-.275, .275):
                    def height(dx):
                        return up * tree.ray_cast((x + dx, y, up), (0, 0, -up))[0].z
                    self.assertLess(height(0), height(.21))
                    self.assertLess(height(.21), up * socket.z)
            self.assertAlmostEqual(up * socket.z, .4)

    def test_rocket_tubes_have_a_back_wall_ahead_of_the_launcher_box(self):
        bm, _ = self.make('rocket', tubes=(3, 3))
        tree = BVHTree.FromBMesh(bm)
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                hit, _, index, _ = tree.ray_cast((2, i * .3, .67 + j * .3), (-1, 0, 0))
                self.assertGreater(hit.x, .65)
                self.assertLess(hit.x, .72)
                self.assertEqual(bm.faces[index].material_index, Material.hull_dark)

    def test_prism_channel_visible_between_jaws_from_the_bow(self):
        for name in ('prow_lance_short', 'prow_lance', 'prow_lance_long'):
            with self.subTest(prow=name):
                bm = self.mesh()
                bmesh.ops.create_cube(bm, size=1)
                sockets = []
                spec = part(name)
                add_prow(bm, next(f for f in bm.faces if f.normal.x > .99), spec, sockets)
                bm.normal_update()
                bm.faces.ensure_lookup_table()
                (_, pos, axis, kind, mount, up), = sockets
                self.assertEqual((kind, mount, up), ('prism_beam', 'fixed', 1))
                self.assertAlmostEqual(pos.x, .5 + 1.1 * spec['length'] * spec.get('floor_len', .86), places=5)
                h = min(.16, spec['channel'] * .25)
                tree = BVHTree.FromBMesh(bm)
                hit, _, i, _ = tree.ray_cast(pos - Vector((0, 0, .5 * h)), -axis)
                self.assertLess(hit.x, pos.x)
                self.assertEqual(bm.faces[i].material_index, Material.glow_disc)

    def test_weapon_detail_preserves_budget_and_neighbor_clearance(self):
        # Clearance is tight between the rotary rim and a bridge, and between
        # a drum and another turret. Six lasers approach the triangle limit.
        for role, index, expected_seed, angles in (
                ('destroyer', 4, 'destroyer-4', [315, 255, 8, 345, 220, 360, 305, 8, 265]),
                ('destroyer', 8, 'destroyer-8', [315, 255, 250, 255, 345, 230]),
                ('cruiser', 7, 'cruiser-7r1', [360, 255, 260, 360, 360, 255, 285, 285, 8])):
            with self.subTest(seed=expected_seed):
                _, seed, settings = list(roles.builds(role, 15, None, False, None))[index]
                spec, _, _, result, state = balance.build_role(role, seed, extra=settings)
                self.assertEqual(spec['seed'], expected_seed)
                self.assertFalse(state['heavy'])
                self.assertFalse(state['blocked'])
                self.assertEqual([a['free_deg'] for a in result['arcs']], angles)

    def test_hammerhead_rotary_keeps_its_firing_limits(self):
        for profile, degrees, start in [('game', 280, 80), ('hi', 290, 70)]:
            with self.subTest(profile=profile):
                spec = roles.ship_from_role('corvette', 1, 'outlaw')
                self.assertEqual(spec['seed'], 'corvette-1')
                spec.update({k: v for k, v in PROFILES[profile].items() if k.startswith('bevel_')})
                _, _, _, result, _, blocked, _, _ = balance.evaluate(spec, True, {}, None)
                rotary, = [a for a in result['arcs'] if a['type'] == 'rotary']
                self.assertFalse(blocked)
                self.assertEqual(rotary['free_deg'], degrees)
                self.assertEqual(rotary['arc'], [[160, 395], [start, 90], [115, 130], [145, 145]])
                self.assertFalse(result['contacts'])


if __name__ == '__main__':
    unittest.main()
