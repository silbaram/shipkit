"""The ultra profile's close-up detail (geometry/ultra.py): it dresses the ship and never changes it."""
import json
from pathlib import Path
import random
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'shipkit'))
import balance
import catalog
import closeup
import export
import paint
import quality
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

    def test_nozzles_come_in_one_order(self):
        """The cells of an engine block come in memory order; the petals and flame holders follow the list."""
        spec = balance.build_role('freighter', 0, extra=finish('ultra'))[0]; add = shipspec.engines.add_nozzle; lists = []
        for turned in (False, True):
            def late(bm, face, bell, style):
                add(bm, face, bell, style)
                if turned: shipspec.engines.BUILT.reverse()
            with patch.object(shipspec.engines, 'add_nozzle', late):
                lists.append([tuple(round(x, 5) for x in z['c']) for z in shipspec.build(spec)[2]['nozzles']])
        self.assertGreater(len(set(lists[0])), 1); self.assertEqual(*lists)

    def test_round_build_keeps_the_paint(self):
        """Repair patches and panel tones go by a face's place: they must not jump where the hi ship takes over."""
        def paints(ob, res):
            me = ob.data; tags = me.attributes['addr'].data; col = me.color_attributes['Color'].data
            return {(res['names'][tags[p.index].value], tuple(round(c, 4) for c in p.center), len(p.vertices)): tuple(round(c, 5) for c in col[p.loop_start].color)
                    for p in me.polygons if p.material_index in (paint.M.hull, paint.M.hull_dark) and p.area > .01}
        spec, ob, _, res = balance.build_role('miner', 1, extra=finish('ultra'))[:4]
        plain = paints(ob, res); com = res['com'].copy(); ob, _, res = shipspec.build(closeup.round_spec(spec, com)); close = paints(ob, res)
        both = plain.keys() & close.keys()
        self.assertGreater(len(both), .6 * len(plain)); self.assertEqual({k for k in both if plain[k] != close[k]}, set())

    def test_close_up_wears_as_the_hi_ship(self):
        """--wear: the bevelled hi ship decides where paint is gone, and the round build takes the same places."""
        spec, ob, s, res = balance.build_role('frigate', 1, extra={**finish('ultra'), 'wear': True})[:4]
        wear = closeup._wear(ob, s, res['names']); com = res['com'].copy()
        worn = {k for k, faces in wear[1].items() for _, change in faces if any(d.length > .02 for d in change)}
        ob, _, res = shipspec.build(closeup.round_spec(spec, com)); me = ob.data; before = closeup._face_colors(me)
        closeup._lend(me, res['names'], wear); tags = me.attributes['addr'].data; own = set(); area = total = 0
        for p, a, b in zip(me.polygons, before, closeup._face_colors(me)):
            if p.material_index not in (paint.M.hull, paint.M.hull_dark): continue
            total += p.area
            if any((x - y).length > .02 for x, y in zip(a, b)): own.add((res['names'][tags[p.index].value], p.material_index)); area += p.area
        self.assertTrue(own); self.assertLessEqual(own, worn); self.assertLess(area, .04 * total)      # its own wear would cover 11%

    def test_fittings_stay_clear_of_the_next_turret(self):
        """Two turrets side by side: plates that reach into a neighbour's travel are found, plain housings pass."""
        def box(size, at):
            x, y, z = (np.array(size) / 2); co = np.array([(a * x, b * y, c * z) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]) + at
            loop = np.array([0, 1, 3, 2, 4, 6, 7, 5, 0, 4, 5, 1, 2, 3, 7, 6, 0, 2, 6, 4, 1, 5, 7, 3]); n = 6
            return ultra.Soup(co, np.full(n, 4), loop, np.zeros(n, int), np.zeros(n, int), np.zeros((24, 3)), np.zeros((24, 2)))
        at = [Vector((0, 0, 0)), Vector((1.5, 0, 0))]
        mounts = {j: ({'yaw': p, 'pitch': p, 'up': 1}, False) for j, p in enumerate(at)}; limits = [{'traverse': [-180, 180]}] * 2
        pieces = lambda size: {j: ([box((size, size, .4), p)], [box((.2, .2, .2), p)]) for j, p in enumerate(at)}
        self.assertEqual(closeup._touching(pieces(1.0), mounts, limits, Vector(), 1.0), set())
        self.assertEqual(closeup._touching(pieces(1.1), mounts, limits, Vector(), 1.0), {0, 1})

    def test_marking_across_a_seam_stays_in_the_level(self):
        """The bottom of a narrow seam between two plates is not the plating a marking floats over."""
        def ob(name, quads, mat):
            me = bpy.data.meshes.new(name); me.from_pydata([v for q in quads for v in q], [], [range(4 * i, 4 * i + 4) for i in range(len(quads))]); me.update()
            for i in range(paint.LIGHTS + 1): me.materials.append(None)
            me.polygons.foreach_set('material_index', [mat] * len(quads)); me.uv_layers.new(name='UVMap')
            o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
        flat = lambda x0, x1, z, y=2: [(x0, -y, z), (x1, -y, z), (x1, y, z), (x0, y, z)]
        shipspec.reset_scene()
        lod0 = ob('ship', [flat(-.5, .5, .002, .5)] + [flat(9 + i, 9.5 + i, 0) for i in range(8)], paint.LIGHTS)      # a 1 m emblem, lamps
        level = ob('level', [flat(-2, -.02, 0), flat(-.02, .02, -.1), flat(.02, 2, 0)], 0)
        kept = export.mark_lods(lod0.data, [[0]], [level], [.05], 355, .002, plated=1)
        self.assertEqual(kept[0][:2], [1, 2]); self.assertLessEqual(kept[0][2], export.MARK_LOD[2] * .05)

    def test_textures_follow_their_generator(self):
        """Drawn once, again when make_textures.py changes, and never taken for finished when the drawing stopped."""
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / 'make_textures.py'; source.write_text('one'); drawn = []
            def main(px, out): drawn.append(px); (Path(out) / 'hull_base.png').write_text(source.read_text())
            def stops(px, out): (Path(out) / 'hull_base.png').write_text('half'); raise KeyboardInterrupt
            module = types.SimpleNamespace(main=main)
            with patch.object(paint, 'TEX', folder), patch.dict(sys.modules, make_textures=module), patch('builtins.print'):
                out = Path(closeup.textures()); closeup.textures()
                self.assertEqual((len(drawn), (out / 'hull_base.png').read_text()), (1, 'one'))
                source.write_text('two'); module.main = stops
                with self.assertRaises(KeyboardInterrupt): closeup.textures()
                self.assertEqual(sorted(p.name for p in out.iterdir()), ['done', 'hull_base.png'])
                self.assertEqual((out / 'hull_base.png').read_text(), 'one'); module.main = main
                closeup.textures(); closeup.textures()
                self.assertEqual((len(drawn), (out / 'hull_base.png').read_text()), (2, 'two'))

    def test_quality_accepts_an_ultra_ship(self):
        """The audit finds the assembled ship in a dressed GLB and no turrets that touch (the kit's own textures: faster)."""
        factions = json.loads((quality.ROOT / 'design_system/tokens/silhouettes.json').read_text('utf8'))['factions'].values()
        with tempfile.TemporaryDirectory() as folder, patch.object(closeup, 'textures', lambda: paint.TEX):
            export.export_fleet(folder, 'ultra', 3, ['cruiser'], only=['cruiser_02'])
            data = quality.audit(Path(folder), {f['shipkit_look']: f['required_part_prefixes'] for f in factions}, set())[0]
        self.assertEqual([s['issues'] for s in data['ships'].values()], [[]])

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
