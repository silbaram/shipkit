"""The ultra profile's close-up detail (geometry/ultra.py): it dresses the ship and never changes it."""
from pathlib import Path
import random
import sys
import unittest

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'shipkit'))
import balance
import catalog
import closeup
import paint
import shipspec
from geometry import mesh, ultra
from profiles import PROFILES, ROLES

KEYS = ('bevel_segments', 'bevel_limit', 'bevel_profile', 'detail')
finish = lambda name: {k: PROFILES[name][k] for k in KEYS if k in PROFILES[name]}


class UltraTests(unittest.TestCase):
    def test_a_spec_names_its_profile(self):
        for name in PROFILES:
            self.assertEqual(catalog.spec_profile(finish(name)), name)

    def test_marking_wholly_inside_a_plate_is_found(self):
        """A number whose middle is the gap between two digits: no outline crosses the plate's and its centre is bare."""
        d = ultra.Dresser.__new__(ultra.Dresser); d.L = 10.0
        digit = lambda x: [(x, -.1, 0.0), (x + .1, -.1, 0.0), (x + .1, .1, 0.0), (x, .1, 0.0)]
        marks = [digit(-.2), digit(.1)]; pts = [v for m in marks for v in m]
        d.marks = ultra.BVHTree.FromPolygons(pts, [[0, 1, 2, 3], [4, 5, 6, 7]], epsilon=0.0); d.stamped = np.array(pts)
        frame = lambda x: ultra.Frame(Vector((x, 0, 0)), Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)))
        plate = ultra.plain([(-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5)])
        self.assertTrue(d.marked(frame(0), plate))
        self.assertFalse(d.marked(frame(2), plate))

    def test_round_build_keeps_the_ship(self):
        """Rounder barrels, bells and lamps: the same sockets, and the setting is gone after the build."""
        spec = balance.build_role('fighter', 0, extra=finish('ultra'))[0]
        where = lambda r: [(k, tuple(round(c, 3) for c in p)) for k, p, *_ in r['sockets']]
        plain = shipspec.build(spec); points, sockets = len(plain[0].data.vertices), where(plain[2])
        rounder = shipspec.build({**spec, 'round': 4})
        self.assertGreater(len(rounder[0].data.vertices), points)
        self.assertEqual(where(rounder[2]), sockets)
        self.assertEqual(mesh.ROUND, 1)

    def test_only_the_big_classes_wear_plates(self):
        """The class decides, in every faction; a spec of no known class goes by its own length."""
        for look in ('regular', 'outlaw', 'sovereign'):
            plated = {r for r in ROLES if closeup.armoured({'role': r, 'look': look, 'size': 1})}
            self.assertEqual(plated, {'carrier', 'freighter', 'battleship'}, look)
        self.assertTrue(closeup.armoured({'role': 'my_own', 'size': 90}))
        self.assertFalse(closeup.armoured({'role': 'my_own', 'size': 9}))

    def dressed(self, role, k):
        """The class's ship k with its close-up pieces, as closeup.prepare makes them but without its textures and
        shading -> (the Dresser, the props it set: names and outlines on the hull)."""
        spec, ob, s, res = balance.build_role(role, k, extra=finish('ultra'))[:4]; armour = closeup.armoured(spec); com = res['com'].copy()
        f = spec['size'] / ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).dimensions.x; mid = Vector((com.x, 0, com.z)) if s.get('symmetry_y') else com
        decal = ob.data.attributes.get('decal'); marks = [[(ob.data.vertices[v].co + com - mid) * f for v in p.vertices] for p in ob.data.polygons if decal.data[p.index].value]
        ob, rs, rr = shipspec.build({**spec, 'round': closeup.ROUND[not armour]}); me = ob.data
        me.transform(Matrix.Translation(rr['com'] - mid)); ultra.flatten(me, f, spec['size'])
        d = ultra.Dresser(me, rr['names'], rr['nozzles'], rs, f, mid, marks, armour); d.layout(); props = []
        for name in ('vent', 'hatch', 'equip', 'thrusters'):
            def note(fr, poly, *a, name=name, build=getattr(d, name)): props.append((name, fr, poly)); return build(fr, poly, *a)
            setattr(d, name, note)
        base = ultra.Soup.of(ultra.bake(ob, closeup.BEVEL[not armour]), f); d.dress(base.pick(np.array(d.decal)[base.src] == 0)); return d, props

    def test_small_ships_keep_a_clean_hull_with_props(self):
        """No plate covers a smaller ship's hull; its few props stand clear of the markings, on both sides."""
        for k in range(3):                                                  # one of each faction
            d, props = self.dressed('frigate', k)
            self.assertFalse([i for i in d.plated if d.me.polygons[i].material_index == ultra.M.hull and paint._part(d.part[i]) not in ultra.GUNS], k)
            self.assertGreaterEqual(len(props), 4, k); self.assertLess(len(props), 40, k)
            self.assertFalse([n for n, fr, poly in props if d.marked(fr, poly)], k)
            self.assertTrue(any(fr.o.y > .1 for _, fr, _ in props) and any(fr.o.y < -.1 for _, fr, _ in props), k)

    def test_a_triangle_is_cut_without_shards(self):
        """Cuts both ways left a trail of small triangles along the long edge (4 a face); across its length it leaves the tip."""
        d = ultra.Dresser.__new__(ultra.Dresser); d.gap = .02; d.least = .07; shards = 0
        for seed in range(60):
            got = d.cells(ultra.plain([(0, 0), (12, 0), (0, 4)]), 1.5, random.Random(seed), slant=.5)
            self.assertGreater(len(got), 5); self.assertGreater(sum(q.area() for q in got), 21); shards += sum(len(q.pts) == 3 for q in got)
        self.assertLess(shards / 60, 2)


if __name__ == '__main__':
    unittest.main()
