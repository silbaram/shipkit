"""The ultra profile's close-up detail (geometry/ultra.py): it dresses the ship and never changes it."""
from pathlib import Path
import sys
import unittest

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'shipkit'))
import balance
import catalog
import shipspec
from geometry import mesh, ultra
from profiles import PROFILES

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


if __name__ == '__main__':
    unittest.main()
