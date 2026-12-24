"""Run with the kit's bpy Python: python -m unittest discover -s tests."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'shipkit'))
import numpy as np
import quality
import assembly
import balance
import catalog
import motion
import roles
import shipspec
import quality_metrics as metrics
import check_profiles


class Comparison(unittest.TestCase):
    def setUp(self):
        self.ships = {k: dict(role='frigate', faction='vanguard', seed='frigate-0', hull='x', nose='y',
                              parts=[dict(use='turret', at='F0')]) for k in 'abc'}
        self.masks = {k: dict(top=np.ones((2, 2)), side=np.ones((2, 2))) for k in self.ships}
        self.ids = {k: k for k in self.ships}

    def sample(self):
        return metrics.snapshot(self.ships, self.masks, self.ids)

    def test_nearest_rank(self):
        self.assertEqual(metrics.distribution(range(1, 21)), [10.5, 19, 20])

    def test_candidate_history_and_roster(self):
        old, _ = self.sample()
        del old['candidates']['a b']
        old['roster']['a'][-1] += 'r1'
        self.masks['c']['side'][0, 0] = 0
        now, rows = self.sample()
        self.assertEqual(json.loads(metrics.encode(now)), now)
        metrics.compare(now, rows, old)
        self.assertCountEqual([r['status'] for r in rows], ['new', 'resolved', 'resolved'])
        metrics.compare(now, rows, now)
        self.assertIn('kept', [r['status'] for r in rows])
        hi, _ = metrics.snapshot(self.ships, self.masks, self.ids, 'hi')
        with self.assertRaisesRegex(ValueError, 'profile'):
            metrics.compare(hi, rows, old)
        old['roster']['b'][1] = 'corsair'
        with self.assertRaisesRegex(ValueError, 'roster mismatch'):
            metrics.compare(now, rows, old)

    def test_true_duplicate_takes_precedence_over_family(self):
        for k in self.ships:
            self.ships[k].update(family='escort', family_seed=0, variant=k)
        sample, rows = self.sample()
        self.assertFalse(sample['stats'])
        self.assertEqual([r['category'] for r in rows], ['family'] * 3)
        self.ids['a'] = 'b'
        sample, rows = self.sample()
        self.assertEqual([r['category'] for r in rows].count('duplicate'), 1)
        self.assertFalse(sample['candidates'])

    def test_geometry_is_order_independent(self):
        tris = np.arange(18, dtype='f4').reshape(2, 3, 3)
        a = motion.geometry_id(tris.copy())
        self.assertEqual(motion.geometry_id(tris[::-1, ::-1]), a)
        tris[0, 1, 1] += .01
        self.assertNotEqual(motion.geometry_id(tris), a)


class Recipes(unittest.TestCase):
    def test_corvette_supports_vary_independently_of_loadout(self):
        for look, dimension in [('regular', 'cant_deg'), ('sovereign', 'lift')]:
            with self.subTest(look=look):
                spec = roles.ship_from_role('corvette', 0, look)
                self.assertEqual(spec, roles.ship_from_role('corvette', 0, look))
                other = roles.ship_from_role('corvette', 1, look)
                for key in ('span', 'sweep', dimension):
                    self.assertNotEqual(spec['shape'][key], other['shape'][key])
                recipe = roles.recipe('corvette')
                del recipe['looks'][look]['shape_ranges']
                with patch.object(roles, 'recipe', return_value=recipe):
                    previous = roles.ship_from_role('corvette', 0, look)
                self.assertEqual(previous, {k: v for k, v in spec.items() if k != 'shape'})
        self.assertNotIn('shape', roles.ship_from_role('corvette', 0, 'outlaw'))

    def test_arm_offsets_follow_the_mount_and_respect_explicit_settings(self):
        parts = [dict(use='arm_canted', at='R0'), dict(use='arm_cantilever', at='R0')]
        original = shipspec.assemble(dict(parts=parts))['wings']
        spec = dict(parts=parts, shape=dict(span=1.25, sweep=.2, cant_deg=-4, lift=.08))
        twin, plain = shipspec.assemble(spec)['wings']
        self.assertEqual(twin['cant_deg'], original[0]['cant_deg'] - 4)
        self.assertNotIn('cant_deg', plain)
        self.assertAlmostEqual(plain['sweep'], original[1]['sweep'] + .2)
        self.assertEqual(plain['lift'], .08)
        self.assertEqual(plain['span'], original[1]['span'] * 1.25)
        parts[0]['cant_deg'] = 17
        parts[1]['lift'] = 0
        twin, plain = shipspec.assemble(spec)['wings']
        self.assertEqual((twin['cant_deg'], plain['lift']), (17, 0))

    def test_battleship_shifts_only_directly_mounted_pods(self):
        for look in ('regular', 'sovereign'):
            with self.subTest(look=look):
                spec = roles.ship_from_role('battleship', 0, look)
                shift = spec['shape']['engine_shift']
                self.assertNotEqual(shift, roles.ship_from_role('battleship', 1, look)['shape']['engine_shift'])
                recipe = roles.recipe('battleship')
                del recipe['looks'][look]['shape_ranges']
                with patch.object(roles, 'recipe', return_value=recipe):
                    previous = roles.ship_from_role('battleship', 0, look)
                self.assertEqual(previous, {k: v for k, v in spec.items() if k != 'shape'})
                before = shipspec.assemble(previous)
                for part in before['wings']:
                    if part.get('kind') == 'nacelle':
                        part['shift_x'] += shift
                self.assertEqual(shipspec.assemble(spec), dict(before, shape=spec['shape']))
        self.assertNotIn('shape', roles.ship_from_role('battleship', 0, 'outlaw'))
        parts = [dict(use='nacelle_louver', at='wingtip'), dict(use='nacelle_halo', at='R0', shift_x=0)]
        self.assertEqual(shipspec.assemble(dict(parts=parts, shape=dict(engine_shift=.22)))['wings'],
                         shipspec.assemble(dict(parts=parts))['wings'])

    def test_missions_share_platform_but_change_equipment_in_every_family(self):
        for role in catalog.ROLES:
            for look in roles.LOOKS:
                with self.subTest(role=role, look=look):
                    variants = roles.family_for(role, look, 'all')['variants']
                    platforms = []
                    for seed in (0, 1):
                        ships = [roles.ship_from_role(role, seed, look, v, seed) for v in variants]
                        fields = ('hull', 'nose', 'size', 'engines', 'proportions', 'chamfer')
                        platform = [ships[0].get(k) for k in fields]
                        platforms.append(platform)
                        for ship in ships:
                            self.assertNotIn('shape', ship)
                            self.assertEqual([ship.get(k) for k in fields], platform)
                        equipment = {json.dumps(s['parts'], sort_keys=True) for s in ships}
                        self.assertEqual(len(equipment), len(ships))
                    self.assertNotEqual(*platforms)

    def test_shape_draws_leave_equipment_and_families_alone(self):
        for role, mission in [('frigate', 'early'), ('miner', 'bore')]:
            for look in roles.LOOKS:
                with self.subTest(role=role, look=look):
                    spec = roles.ship_from_role(role, 8, look)
                    self.assertEqual(spec, roles.ship_from_role(role, 8, look))
                    self.assertNotEqual(spec['shape'], roles.ship_from_role(role, 9, look)['shape'])
                    self.assertNotIn('shape', roles.ship_from_role(role, 8, look, mission, 8))
                    recipe = roles.recipe(role)
                    del recipe['shape_ranges']['front']
                    with patch.object(roles, 'recipe', return_value=recipe):
                        without = roles.ship_from_role(role, 8, look)
                        del spec['shape']['front']
                        self.assertEqual(spec, without)
                        del recipe['shape_ranges']
                        del spec['shape']
                        self.assertEqual(spec, roles.ship_from_role(role, 8, look))

    def test_faction_shape_overrides_and_partial_ranges(self):
        rc = dict(slots=[], shape_ranges=dict(front=[.9, 1.1], rear=[.85, 1.15]),
                  looks=dict(regular=dict(shape_ranges=dict(front=[.8, 1.2], span=[.7, 1.3])),
                             outlaw=dict(shape_ranges={})))
        self.assertEqual(catalog.recipe_for('fighter', 'regular', rc)['shape_ranges'],
                         dict(front=[.8, 1.2], rear=[.85, 1.15], span=[.7, 1.3]))
        self.assertEqual(catalog.recipe_for('fighter', 'outlaw', rc)['shape_ranges'], {})
        self.assertEqual(rc['shape_ranges'], dict(front=[.9, 1.1], rear=[.85, 1.15]))

    def test_fleet_shape_changes_keep_draws_and_mission_platforms(self):
        for role in ('fighter', 'destroyer', 'cruiser', 'battleship'):
            for look in roles.LOOKS:
                with self.subTest(role=role, look=look):
                    recipe = roles.recipe(role)
                    faction = recipe['looks'][look]
                    mission = next(iter(faction['family']['variants']))
                    variant = roles.ship_from_role(role, 8, look, mission, 8)
                    spec = roles.ship_from_role(role, 8, look)
                    self.assertEqual(spec, roles.ship_from_role(role, 8, look))
                    if role == 'battleship':
                        faction.pop('proportion_ranges', None)
                    else:
                        if (role, look) == ('destroyer', 'outlaw'):
                            self.assertNotIn('shape', spec)
                        else:
                            self.assertIn('rear', spec['shape'])
                        del recipe['shape_ranges']
                        faction.pop('shape_ranges', None)
                        faction.pop('proportion_ranges', None)
                        recipe.pop('proportion_ranges', None)
                        spec.pop('shape', None)
                    spec.pop('proportions', None)
                    with patch.object(roles, 'recipe', return_value=recipe):
                        self.assertEqual(spec, roles.ship_from_role(role, 8, look))
                        self.assertEqual(variant, roles.ship_from_role(role, 8, look, mission, 8))

    def test_shape_fits_before_explicit_settings_and_survives_drill_swap(self):
        spec = roles.ship_from_role('miner', 0, 'regular')
        def head(sp):
            return next(p for p in shipspec.assemble(sp)['wings'] if p.get('kind') == 'drill')
        for part in ('drill_head', 'drill_long'):
            edited = catalog.with_part(spec, part)
            self.assertEqual(head(edited)['length'], shipspec.part(part)['length'] * spec['shape']['drill'])
            next(p for p in edited['parts'] if p['use'] == part)['length'] = 1.7
            self.assertEqual(head(edited)['length'], 1.7)
        original = shipspec.assemble(dict(spec, shape={}))
        shaped = shipspec.assemble(spec)
        for side in ('front', 'rear'):
            self.assertEqual([s['len'] for s in shaped['spine'][side]],
                             [s['len'] * spec['shape'][side] for s in original['spine'][side]])
        self.assertEqual(original, shipspec.assemble(dict(spec, shape={})))

    def test_arm_span_and_stern_mount_have_separate_controls(self):
        spec = dict(shape=dict(span=1.3, engine_gap=.12), parts=[
            dict(use='arm_sponson', at='R1'), dict(use='nacelle_louver', at='wingtip'),
            dict(use='nacelle_louver', at='R2', pylon=.04)])
        arm, tip, stern = shipspec.assemble(spec)['wings']
        self.assertAlmostEqual(arm['span'], shipspec.part('arm_sponson')['span'] * 1.3)
        self.assertNotIn('engine_gap', tip)
        self.assertEqual((stern['pylon'], stern['engine_gap']), (.04, .12))

    def test_strike_pylon_moves_only_the_outboard_muzzle(self):
        spec = roles.ship_from_role('fighter', 0, 'sovereign', 'strike', 0)
        def muzzles():
            _, _, res = shipspec.build(dict(spec, materials=False))
            return [p for k, p, *_ in res['sockets'] if k == 'weapon']
        lowered = muzzles()
        next(p for p in spec['parts'] if p['at'] == 'wingtip').pop('drop')
        level = muzzles()
        self.assertEqual(len(level), 3)  # the second wing is mirrored at export
        self.assertEqual(sum(bool(p.y) for p in level), 1)
        for a, b in zip(lowered, level, strict=True):
            if b.y:
                self.assertLess(a.z, b.z)
                self.assertGreater(a.x, b.x)
                self.assertAlmostEqual(a.y, b.y)
            else:
                self.assertEqual(a, b)

    def test_hold_layout_preserves_explicit_settings_and_older_specs(self):
        part = dict(use='cargo_spindle', at='F0', gap=.1)
        self.assertEqual(shipspec.assemble(dict(parts=[part]))['wings'][0]['cover'],
                         shipspec.part('cargo_spindle')['cover'])
        layout = {'cargo_spindle@F0': dict(cover=.7, gap=.08)}
        cargo = shipspec.assemble(dict(parts=[part], hold_layout=layout))['wings'][0]
        self.assertEqual((cargo['cover'], cargo['gap']), (.7, .1))

    def test_cargo_dimensions_are_local_to_each_station(self):
        spec = roles.ship_from_role('freighter', 11, 'sovereign')
        ranges = roles.recipe_for('freighter', 'sovereign')['hold_ranges']
        layout = spec['hold_layout']
        self.assertNotEqual(layout['cargo_spindle@F0'], layout['cargo_spindle@R0'])
        spec['parts'].reverse()
        self.assertEqual(layout, roles.hold_layout(spec, ranges))
        self.assertNotEqual(layout, roles.hold_layout(dict(spec, seed='freighter-12'), ranges))
        for mission in ('haul', 'fuel'):
            self.assertNotIn('hold_layout', roles.ship_from_role('freighter', 11, 'sovereign', mission, 11))

    def test_mission_changes_equipment_and_seed_changes_platform(self):
        for look in roles.LOOKS:
            for role, names in [('fighter', ['interceptor', 'strike']), ('corvette', ['escort', 'patrol']),
                                ('carrier', ['launch', 'service'])]:
                with self.subTest(role=role, look=look):
                    self.assertEqual(list(roles.family_for(role, look, 'all')['variants']), names)
                    a, b = [roles.ship_from_role(role, 0, look, v, 0) for v in names]
                    for key in ('family', 'nose', 'hull', 'engines', 'size', 'marks', 'proportions'):
                        self.assertEqual(a.get(key), b.get(key))
                    self.assertNotEqual(a['parts'], b['parts'])
                    c = roles.ship_from_role(role, 1, look, names[0], 1)
                    self.assertNotEqual(a['proportions'], c['proportions'])


class Mechanical(unittest.TestCase):
    def test_refine_inside_unwrapped_stops(self):
        angles = motion.bearings([[-15, 210]], 5, refine=True)
        self.assertIn(-177.5, angles)
        self.assertIn(-150, angles)
        self.assertNotIn(-90, angles)
        self.assertEqual(len(angles), len(set(angles)))

    def test_contact_only_between_yaw_and_pitch_samples(self):
        # Tiny muzzle in the XY plane. A horizontal plate crosses it at half
        # a yaw step and half a pitch step, including on an inverted mount.
        muzzle = np.array([[[.995, -.006, 0], [1.005, -.006, 0], [1, .006, 0]]])
        plate = np.array([[[-.01, 0, -.01], [.01, 0, -.01], [0, 0, .01]]])
        yaw, pitch = np.radians([2.5, 7.5])
        for sign in (1, -1):
            tip = np.array([np.cos(yaw)*np.cos(pitch), sign*np.sin(pitch), -np.sin(yaw)*np.cos(pitch)])
            moving = motion.Turret({'traverse': [0, 10]}, [0]*3, plate, muzzle, [0]*3, np.diag([1, sign, sign]))
            fixed = motion.Turret({'traverse': [0, 0]}, tip, plate, muzzle, [0, 2, 0], np.eye(3))
            self.assertIsNone(motion.collision(moving, fixed, refine=False))
            self.assertEqual(motion.collision(moving, fixed), (('gun', 2.5, 7.5), ('head', 0, 0)))
            clear = motion.Turret({'traverse': [0, 0]}, tip + [0, 0, .02], plate, muzzle, [0, 2, 0], np.eye(3))
            self.assertIsNone(motion.collision(moving, clear))

    def test_mount_path_and_false_positive_box(self):
        # Tip contacts wing, wing penetrates hull. The last triangle is inside the
        # hull's AABB but outside its triangular face.
        points = [(0, 0, 0), (2, 0, 0), (0, 2, 0), (.3, .3, -1), (.3, .3, 1), (.6, .6, 1),
                  (1, 1, 2), (1, 1, 3), (1.5, 1.5, 0), (2, 1.5, 0), (1.5, 2, 0)]
        groups = dict(tip=[(4, 6, 7)], wing=[(3, 4, 5)], hull=[(0, 1, 2)], loose=[(8, 9, 10)])
        self.assertEqual(list(assembly.detached(points, groups, 1e-5)), ['loose'])

    def test_mutually_reachable_barrels(self):
        _, ob, settings, res, _ = balance.build_role('frigate', 1)
        self.assertFalse(motion.joint_hits(ob.data, res, settings['symmetry_y']))
        self.assertTrue(any('weapon ' in hit[2] for hit in res['contacts']))
        for arc in res['arcs']: arc.pop('traverse', None)
        self.assertTrue(motion.joint_hits(ob.data, res, settings['symmetry_y']))

    def test_signature_requires_assembled_faces(self):
        sp, ob, s, res, _ = balance.build_role('frigate', 0)
        sig = {s['look']: {'frigate': ['bridge_flush']}}
        actual = {a.value for a in ob.data.attributes['addr'].data}
        self.assertFalse(assembly.feature_issues(sp, res, sig[s['look']]['frigate'], actual))
        i = next(i for i, p in enumerate(sp['parts']) if p['use'].startswith('bridge_flush'))
        actual.difference_update(res['installations'][i])
        self.assertIn('bridge_flush@', assembly.feature_issues(sp, res, sig[s['look']]['frigate'], actual)[0][1])


class Reproduction(unittest.TestCase):
    def test_profile_check_allows_visibility_changes_but_requires_limits_and_clearance(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for profile, bevel, limit in [('game', 1, 'VGROUP'), ('hi', 2, 'ANGLE')]:
                pack = root / profile
                pack.mkdir()
                (pack / 'frigate_01.glb').touch()
                spec = dict(seed='frigate-0', bevel_segments=bevel, bevel_limit=limit)
                if profile == 'hi': spec['bevel_profile'] = .5
                (pack / 'frigate_01.spec.json').write_text(json.dumps(spec))
                weapon = dict(socket='socket_0', mount='turret', type='laser', traverse=[-90, 90],
                              free_deg=180 if profile == 'game' else 175)
                row = dict(file='frigate_01.glb', role='frigate', seed='frigate-0', look='regular',
                           length_m=14, sockets={'weapon': 1}, parts=[], weapons=[weapon])
                manifest = pack / 'fleet.json'
                manifest.write_text(json.dumps([row]))
            self.assertEqual(check_profiles.compare(root), (1, [('frigate_01.glb', 'socket_0', 180, 175)]))
            weapon['traverse'] = [-75, 90]
            manifest.write_text(json.dumps([row]))
            with self.assertRaisesRegex(ValueError, 'traverse'):
                check_profiles.compare(root)
            weapon['free_deg'] = 85
            manifest.write_text(json.dumps([row]))
            with self.assertRaisesRegex(ValueError, 'arc 85'):
                check_profiles.compare(root)

    def test_single_variant_or_whole_family(self):
        spec = dict(seed='frigate-0r2', family_seed=0, variant='recon', look='regular', bevel_segments=1,
                    bevel_limit='VGROUP', wear=True)
        row = dict(role='frigate', file='frigate_06.glb', textures_embedded=True)
        args = quality.command(row, spec)
        self.assertIn('all', args)
        self.assertIn('--wear', args)
        self.assertIn('--embed-textures', args)
        row['file'] = 'frigate_01.glb'
        self.assertIn('recon', quality.command(row, spec))

    def test_ignore_only_elapsed_time(self):
        with tempfile.TemporaryDirectory() as folder:
            pack, single = [Path(folder, name) for name in ('pack', 'single')]
            row = dict(file='a.glb', textures=['textures/t.png'], seconds=1, seed='a')
            for root in (pack, single):
                (root / 'textures').mkdir(parents=True)
                for f in ('a.glb', 'a.spec.json', 'textures/t.png'):
                    (root / f).write_bytes(b'x')
            (single / 'fleet.json').write_text(json.dumps([dict(row, seconds=2)]))
            self.assertFalse(quality.differences(pack, row, single))
            (single / 'textures/t.png').write_bytes(b'y')
            (single / 'fleet.json').write_text(json.dumps([dict(row, seed='b')]))
            self.assertEqual(quality.differences(pack, row, single), ['textures/t.png', 'fleet.json/seed'])


if __name__ == '__main__':
    unittest.main()
