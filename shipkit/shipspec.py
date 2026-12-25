"""ShipSpec mesh assembly.
A spec (JSON) drives SpaceshipGenerator's own functions. Every random draw comes
from a stream keyed by a stable address (spine side + segment + face direction),
so editing one segment only re-rolls what hangs off that segment."""
import math
import bpy
import bmesh
from mathutils import Matrix, Vector
import spaceship_generator as sg
import paint
import weapons
# Keep assemble, part, components, measure and stream available to existing ShipSpec callers.
from geometry import engines
from geometry import mesh as topology
from geometry.blueprint import LOOKS, assemble, complete, part, pick
from geometry.armour import keel_panels, launcher_panels
from geometry.cargo import HOLDS, add_cargo, add_hold, add_hopper
from geometry.engines import add_engine
from geometry.hull import (
    DETAIL, FINISHED, ORDER, SERVICE, add_panel,
    add_plates, chamfer, cowl_seams, ensure_windows, on_edges,
    service_panels,
)
from geometry.lights import add_band, add_lights, add_sight
from geometry.markings import add_labels, add_marks, place_side_numbers, plan_marks
from geometry.mesh import (
    Tagger, canonical_order, centre_of_surface, components, cut_centre,
    direction, is_hull_part, measure, orient_edges, recanon,
    reset_scene, transform,
)
from geometry.mining import add_cutter, add_drill
from geometry.outfitting import ASYM, add_bay, add_boom, add_prow, one_sided
from geometry.streams import bind, stream, use
from geometry.superstructure import (
    add_belt, add_bridge, add_canopy, add_deck, add_hangar,
    add_nacelle, add_sensor, add_wing,
)


bind(sg)


def build(spec):
    """Assemble one ship. Spec 'round' (the ultra profile): this many times the sides on tubes, nozzles and lamps; 'origin':
    build about this point instead of the ship's own centre (the paint is drawn by place, so equal faces look equal)."""
    topology.ROUND = spec.get('round', 1)
    try: return _build(spec)
    finally: topology.ROUND = 1


def _build(spec):
    s = complete(spec); sd = s['seed']; lk = {**LOOKS[s.get('look')], **{k: s[k] for k in ('rough', 'machinery') if k in s}}   # a recipe may calm its look
    reset_scene()                      # also drops the startup scene's default cube
    sockets = []                       # ('weapon', position, forward, type, mount, up[, launcher]), in build coordinates
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    sv = Vector(s['proportions']); bmesh.ops.scale(bm, vec=sv, verts=bm.verts)
    T = Tagger(bm); bm.faces.layers.int.new('turret')     # turning guns' heads and barrels (see weapons.py)
    if (s.get('marks') or {}).get('accent') == 'band': bm.faces.layers.int.new('band')   # here: a new layer voids held faces
    bm.faces.layers.int.new('decal')                     # markings: atlas cell, or a text line (add_marks)
    turrets = []
    ends = {('front' if f.normal.x > 0 else 'rear'): f for f in bm.faces if abs(f.normal.x) > .5}
    shoulders = set()
    for side, face in ends.items():
        for i, seg in enumerate(s['spine'][side]):
            name = f'{side[0].upper()}{i}'; L = seg['len']
            if seg.get('continuous_chamfer'):
                shoulders.add(name)
            def step(face=face, seg=seg, L=L):
                if seg.get('ribs'):
                    n, rs = seg['ribs']; return sg.ribbed_extrude_face(bm, face, L, n, rs)
                face = sg.extrude_face(bm, face, L)
                if seg.get('extra'): face = sg.extrude_face(bm, face, L * .25)
                if seg.get('scale'):          # [width, height]; sg.scale_face works in the face's own frame, where
                    sy, sz = seg['scale']     # the height landed on the normal and was lost
                    transform(bm, face.verts, face.calc_center_bounds(), sy=sy, sz=sz)
                if seg.get('offset_z'):
                    bmesh.ops.translate(bm, vec=Vector((0, 0, seg['offset_z'] * sv.z * L)), verts=face.verts)
                if seg.get('rot_y'):
                    bmesh.ops.rotate(bm, verts=face.verts, cent=face.calc_center_bounds(), matrix=Matrix.Rotation(math.radians(seg['rot_y']), 3, 'Y'))
                return face
            face = T.run(name, step)
    bare, thin = chamfer(bm, T, s['chamfer'], shoulders) if s['chamfer'] else (set(), set())
    if s.get('look') == 'sovereign' and bare: bare |= cowl_seams(bm, bare)
    cut = bare | thin
    zs = [v.co.z for v in bm.verts]; ys = [v.co.y for v in bm.verts]
    H = max(zs) - min(zs)                          # the bare hull's height: guns are sized by it, not by what was built first
    U = (H + max(ys) - min(ys)) / 2                # hull size (mean of height and width): superstructures and belts
    engines.BUILT.clear()
    resolved = {'pods': [], 'detail': {}, 'sockets': sockets, 'turrets': turrets, 'marks': [], 'marks_built': []}
    # wings / fins on named spine segments (before pods and detail, so they get detail too)
    anchors = {}
    occupied = set()
    mounted = {}     # turret part name -> x of the face it stands on
    launch_decks = {}
    asym = {'boom': [], 'parts': set(), 'lamps': []}              # corsair one-sided parts: boom socket and turret indices
    # belts, cargo racks and hangar bays last: they take the side faces that arms and nacelles grow from
    # Track the face addresses emitted by each request, including empty ranges for skipped mounts.
    # Two different parts can share both an anchor and a kind.
    installed = resolved['installations'] = {}
    for wi, w in sorted(enumerate(s.get('wings', [])), key=lambda item: item[1].get('kind') in ('belt', 'cargo', 'hangar')):
        start = len(T.names)
        if s.get('family'): w = {'joints': True, **w}
        up = w.get('kind') in ('fin', 'sensor') or w.get('face') in ('top', 'bottom') and w.get('kind') == 'cargo'
        addr = T.addresses(list(bm.faces))
        want = [(a, f) for f, a in addr.items() if a.startswith(w['at'] + '.') and f.is_valid and f not in bare and
                ((f.normal.x > .9) if w.get('kind') in ('drill', 'prow', 'sight') else           # a drill, a split prow, a sight: the bow's front face
                 ((f.normal.z < -.9) if w.get('face') == 'bottom' else (f.normal.z > .9)) if (up or w.get('kind') in ('bridge', 'turret', 'canopy', 'deck'))
                 else (f.normal.y > .9 or (not s['symmetry_y'] and f.normal.y < -.9)))]
        if w['at'] in anchors: want = [(w['at'], anchors[w['at']])]
        elif not up and w.get('kind') not in ('bridge', 'turret', 'canopy', 'deck', 'drill', 'prow', 'sight'):
            want = [(a, f) for a, f in want if f not in occupied]          # a side face kept for a corsair boom or bay
        if w.get('kind') in ('bridge', 'turret', 'canopy', 'deck', 'drill', 'prow', 'sight', 'sensor') + ASYM and want: want = [max(want, key=lambda t: t[1].calc_area())]   # one per segment, on its biggest face
        if w.get('kind') == 'cargo' and up: want = [max(want, key=lambda t: t[1].calc_area())] if want else []
        if w.get('kind') in ('belt', 'cargo', 'hangar') and not up:            # one plate per side, on its biggest face
            want = [max(g, key=lambda t: t[1].calc_area()) for g in ([t for t in want if t[1].normal.y > 0], [t for t in want if t[1].normal.y < 0]) if g]
        for a, f in sorted(want, key=lambda t: t[0]):
            if w.get('kind') == 'sensor':
                T.run('sensor@' + a, lambda f=f: add_sensor(bm, f, w, H)); occupied.add(f); continue
            if w.get('kind') == 'bridge':
                T.run('brg@' + a, lambda f=f: add_bridge(bm, f, w, U)); continue
            if w.get('kind') == 'belt':
                T.run('blt@' + a, lambda f=f: add_belt(bm, f, w, U)); continue
            if w.get('kind') == 'cargo' and w.get('shape') == 'hopper':  # an ore bin on a top face
                add_hopper(bm, f, w, T, a, sd); continue
            if w.get('kind') == 'drill':
                add_drill(bm, f, w, T, a); occupied.add(f); continue
            if w.get('kind') == 'prow':
                T.run('prw@' + a, lambda f=f: add_prow(bm, f, w, sockets)); continue
            if w.get('kind') == 'sight':
                T.run('lgt@sight', lambda f=f: add_sight(bm, f, w, U)); occupied.add(f); continue
            if w.get('kind') in ASYM:                                       # corsairs: one side only (see add_boom)
                seg = a.split('.')[0]; occupied.update(g for g in bm.faces if T.names[g[T.layer]] == seg and g.normal.y > .5)
                if w['kind'] == 'boom':
                    t0 = len(turrets); socks = add_boom(bm, f, w, T, a, U, H, sockets, turrets, asym['lamps'])
                    asym['boom'].append((socks, list(range(t0, len(turrets)))))
                else: add_bay(bm, f, w, T, a, U, asym['lamps'])
                asym['parts'].add(w['kind']); continue
            if w.get('kind') == 'cutter':                                  # on an arm's tip (its anchor)
                add_cutter(bm, f, w, T, a); continue
            if w.get('kind') == 'cargo' and w.get('shape') in HOLDS:     # round the whole segment: its walls carry nothing else
                seg = a.split('.')[0]; occupied.update(g for g in bm.faces if T.names[g[T.layer]] == seg)
                add_hold(bm, f, w, T, a); continue
            if w.get('kind') == 'cargo':
                add_cargo(bm, f, w, T, a); continue
            if w.get('kind') == 'hangar':
                T.run('hgr@' + a, lambda f=f: add_hangar(bm, f, {**w, 'look': s.get('look')}, U)); continue
            if w.get('kind') == 'deck':
                T.run('dck@' + a, lambda f=f: add_deck(bm, f, {**w, 'look': s.get('look')}, U)); continue
            if w.get('kind') == 'canopy':
                T.run('cpt@' + a, lambda f=f: add_canopy(bm, f, w)); continue
            if w.get('kind') == 'turret':
                # a pedestal clears taller hull or a gun ahead, never a superstructure or a gun behind (that stacked
                # guns ever higher towards a tapering bow). Behind = mounted behind, the whole part: the barrels of a
                # gun behind reach forward over this face and put the guns here on tall columns.
                cx = f.calc_center_bounds().x
                towers = {v for g in bm.faces for n in [T.names[g[T.layer]]]
                          if n.startswith('brg@') or (n.startswith('tur@') and mounted.get(n, cx) < cx) for v in g.verts}
                mounted['tur@' + a] = cx
                mount = T.run('tur@' + a, lambda f=f: weapons.mount(
                    bm, f, {**w, 'look': s.get('look')}, w.get('face') != 'bottom',
                    sockets, turrets, H, towers))
                if w.get('launcher') == 'vls' and s.get('look') == 'regular':
                    # Adding the hull's deform layer later invalidates BMVert handles.
                    launch_decks[f] = [v.co.copy() for v in mount]
                occupied.add(f)
                continue
            if w.get('kind') == 'tipgun':
                T.run('gun@' + a, lambda f=f: weapons.tip_mount(bm, f, {**w, 'look': s.get('look')}, sockets)); occupied.add(f); continue
            if w.get('kind') == 'nacelle':
                T.run('nac@' + a, lambda f=f, a=a: add_nacelle(bm, f, {'nozzle': lk['nozzle'], **w, 'machinery': lk['machinery']}, sd, 'nac@' + a)); continue
            tip = T.run('wing@' + a, lambda f=f: add_wing(bm, f, w, up))
            if w.get('name') and tip is not None and tip.is_valid: anchors[w['name']] = tip
        installed[wi] = range(start, len(T.names))
    # pods: explicit list, or keyed coin flips at the given rate
    addr = T.addresses(list(bm.faces))
    explicit = {p['at']: p for p in s.get('pods', [])}
    nose0 = len(s['spine']['front']) - max(1, s.get('nose_segments', 1))   # a bump on a thin nose sticks out like a crossbar
    for f, a in sorted(addr.items(), key=lambda t: t[1]):
        if not f.is_valid or sg.get_aspect_ratio(f) > 4: continue
        if a.startswith(f"R{len(s['spine']['rear']) - 1}.rear.") and a not in explicit: continue   # keep the engine cap clear
        seg = a.split('.')[0]                                     # keep the nose clean (no nose part: its last segment)
        if seg[0] == 'F' and seg[1:].isdigit() and int(seg[1:]) >= nose0 and a not in explicit: continue
        if (a.startswith(('wing@',) + FINISHED) or f in occupied) and a not in explicit: continue   # parts are finished pieces
        if (direction(f) == 'other' or f in cut) and a not in explicit: continue     # no bumps on chamfers and slopes
        r = use(sd, 'pod.' + a)
        if a in explicit: p = explicit[a]
        elif 'pods' not in s and r.random() > 1 - s['pod_rate']:
            p = {'at': a, 'length': round(r.uniform(.1, .4), 3), 'count': r.randrange(1, 5)}
            p['shrink'] = [round(1 / r.uniform(1.1, 1.5), 3) if r.random() > .25 else 1 for _ in range(p['count'])]
        else: continue
        def grow(f=f, p=p):
            for k in range(p['count']):
                f = sg.extrude_face(bm, f, p['length'])
                sh = p.get('shrink', [1] * p['count'])[k]
                if sh != 1: sg.scale_face(bm, f, sh, sh, sh)
        T.run('pod@' + a, grow); resolved['pods'].append(p)
    plan, number_moves = plan_marks(bm, T, s, occupied, cut, resolved)   # reserve the panels before detailing
    # hull vertex group: what the game profile bevels (spine, pods, bridge), leaving detail and thin parts sharp
    dl = bm.verts.layers.deform.verify()
    def is_hull(n): return n == 'base' or (n[0] in 'FR' and n[1:].isdigit()) or n.startswith(('pod@', 'brg@', 'cpt@', 'blt@', 'hgr@', 'dck@', 'prw@'))
    for f in bm.faces:
        if is_hull(T.names[f[T.layer]]) and f.material_index != sg.Material.glow_disc:   # not a deck's marker lights
            for v in f.verts: v[dl][0] = 1.0
    hull_edges = [(e.verts[0].co.copy(), e.verts[1].co.copy()) for e in bm.edges
                  if all(0 in v[dl] for v in e.verts)]   # the hull's own edges, before detail is added
    # detail: one keyed stream per face address
    addr = T.addresses(list(bm.faces))
    cats = {c: [] for c in ORDER}
    rear = sorted([(a, f) for f, a in addr.items() if direction(f) == 'rear' and sg.get_aspect_ratio(f) <= 3])
    forced = set()
    cols = {}
    cap = f"R{len(s['spine']['rear']) - 1}.rear."
    if s.get('engines') is not None:            # explicit placement: n nozzles in a row on the rear end cap
        on_cap = sorted([(a, f) for f, a in addr.items() if direction(f) == 'rear' and a.startswith(cap)], key=lambda t: -t[1].calc_area())
        if on_cap and s['engines'] > 0:
            forced = {on_cap[0][0]}; cols[on_cap[0][0]] = s['engines']
    elif rear:                                  # at least one engine: the rear end cap
        on_cap = [a for a, _ in rear if a.startswith(cap)]
        if on_cap: forced = {on_cap[0]}
    panels = []; tip = f"F{len(s['spine']['front']) - 1}."
    thin_at = 3 / (1 - 2 * s['chamfer'])         # the chamfer narrows the hull's faces: still detail the ones that were wide enough
    armed = {w['at'] for w in s.get('wings', []) if w.get('kind') == 'turret'}
    candidates = {}
    for f, a in (sorted(addr.items(), key=lambda t: t[1]) if s.get('detail', True) else []):
        d = direction(f)
        if a.startswith('wing@'):                 # wings and fins get skin panels, not greebles
            if d in ('top', 'bottom', 'side') and s.get('wing_panels', True) and f not in occupied: panels.append(f)
            continue
        if d == 'other' or (sg.get_aspect_ratio(f) > thin_at and a not in forced): continue
        if a.startswith(FINISHED) or f in occupied or (f in cut and a not in forced) or f.material_index in (sg.Material.exhaust_burn, sg.Material.hull_dark): continue
        r = use(sd, 'detail.' + a)
        table = s['style'].get(d, [['none', 1]])
        if d == 'rear' and s.get('engines') is not None:
            table = [[c, p] for c, p in table if c != 'engine'] or [['none', 1]]
            tot = sum(p for _, p in table); table = [[c, p / tot] for c, p in table]
        cat = 'engine' if a in forced else pick(r, table)
        if a.split('@')[-1].startswith('F') and cat == 'sphere': cat = 'grid'                 # no balls on the nose: they swallow its shape
        if a.startswith(tip) and cat in ('sphere', 'cylinder', 'disc', 'antenna'):
            cat = 'lights' if d == 'front' else 'none'                          # keep the tip clean so the silhouette reads
        if cat == 'antenna' and f.normal.dot(f.calc_center_bounds()) <= 0: cat = 'grid' if d == 'front' else 'none'
        if cat == 'grid': cat = lk['grid']                                      # the look: navy plating for box rows,
        elif cat == 'none' and lk['rough'] and d in ('top', 'side', 'bottom') and not a.startswith(tip) and r.random() < lk['rough']:
            cat = lk['grid']                                                    # corsairs: more of them
        if cat in lk['swap']:                                                   # the look's own detail (no spikes)
            cat = 'lights' if cat == 'antenna' and d == 'front' and lk['swap'][cat] == 'none' else lk['swap'][cat]
        if cat == 'lights': f.material_index = sg.Material.hull_lights; resolved['detail'][a] = cat; continue
        seg = a.split('.')[0]
        if (s.get('role') and s['role'] != 'fighter' and is_hull_part(seg) and not a.startswith(tip)
                and d in ('side', 'top', 'bottom') and len(f.verts) == 4 and f.material_index == sg.Material.hull
                and abs(f.normal.x) < .12 and min(e.calc_length() for e in f.edges) > .14
                and (not s['symmetry_y'] or f.normal.y > -.5) and cat in ('none', 'grid', 'plates')):
            if (d == 'bottom' and seg == 'base' and cat == 'none' and s.get('look') == 'regular'
                    and s['role'] in ('frigate', 'destroyer', 'cruiser', 'battleship')
                    and abs(f.calc_center_bounds().y) < 1e-5):
                purpose = 'keel'
            elif d == 'side' and seg in armed: purpose = 'armour'
            elif seg in (cap.split('.')[0], 'R' + str(len(s['spine']['rear']) - 2)): purpose = 'vent'
            elif d != 'bottom' and seg in ('base', 'F0', 'R0'): purpose = 'hatch'
            else: purpose = None
            if purpose:
                score = f.calc_area() * (1 if d == 'bottom' else 2)
                candidates.setdefault(purpose, []).append((score, a, f, cat))
        if cat == 'none': continue
        if cat == 'antenna' and d == 'front': f.material_index = sg.Material.hull_lights
        cats[cat].append((a, f)); resolved['detail'][a] = cat
    hatches = set()
    if s.get('detail', True):
        for f, mount in launch_decks.items():
            if launcher_panels(bm, f, mount):
                resolved['detail'][addr[f]] = 'launcher_surround'
    for purpose, options in candidates.items():
        _, a, f, old = max(options)
        if old != 'none': cats[old].remove((a, f))
        cats[purpose].append((a, f)); resolved['detail'][a] = purpose
    for c in ORDER:
        for a, f in cats[c]:
            use(sd, 'shape.' + a)
            if c == 'engine': add_engine(bm, f, cols.get(a), lk['nozzle'])
            elif c == 'keel': keel_panels(bm, f)
            elif c in SERVICE:
                service_panels(bm, f, c, s.get('look'))
                if c == 'hatch': hatches.add(f)
            elif c == 'plates': add_plates(bm, f, lk['machinery'])
            else: DETAIL[c](bm, f)
    for f in panels: use(sd, 'panel'); add_panel(bm, f)
    # bands round the bow: cut through the plating as built (cut before the detail, every piece got its own detail:
    # 3-4x the hull's triangles); the cut's points off the hull's edges lose their weight just below
    if (s.get('marks') or {}).get('accent') == 'band': add_band(bm, T, s)
    for v in bm.verts:                         # detail grown from hull faces copied their weight: keep it only on the hull's edges
        if 0 in v[dl] and not on_edges(v.co, hull_edges): del v[dl][0]
    if not s.get('windows', True):             # small craft (fighters): no rows of cabin windows, the canopy is theirs
        for f in bm.faces:
            if f.material_index == sg.Material.hull_lights: f.material_index = sg.Material.hull
    add_marks(bm, T, s, plan, resolved)          # before the lamps: a lamp doesn't stand on a number
    resolved['lights'] = []
    if s.get('lights', True): add_lights(bm, T, s, resolved, asym['lamps'])
    add_labels(bm, T, s, resolved, hatches)      # after them: labels find flat spots round the lamps
    if s['symmetry_y']:
        cut_centre(bm)
        bmesh.ops.symmetrize(bm, input=bm.verts[:] + bm.edges[:] + bm.faces[:], direction='Y')
        for v in bm.verts:                       # centre points exactly on it (the mirror's weld leaves +-1e-14 or -0.0)
            if abs(v.co.y) < 1e-9: v.co.y = 0.0
        if asym['parts']: one_sided(bm, T, asym, sockets, turrets)
        bm = recanon(bm)
        # a part on the centre line (a tail fin) leaves zero-area slivers on the mirror plane: a rounded bevel turns them into NaN
        bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges[:])
    # no loose points or edges (the mirror can leave a decal's cut edge on the centre line twice): every piece cut out
    # of the mesh (turret heads, the hull without its markings) would carry them, and they would count as LOD errors
    loose = [e for e in bm.edges if not e.link_faces]
    if loose: bmesh.ops.delete(bm, geom=loose, context='EDGES')
    loose = [v for v in bm.verts if not v.link_faces]
    if loose: bmesh.ops.delete(bm, geom=loose, context='VERTS')
    # In build coordinates, one of each mirrored pair, by place: the engine block's cells come in memory order.
    resolved['nozzles'] = sorted(engines.BUILT, key=lambda z: tuple(round(x, 5) for x in z['c']))
    resolved['names'] = list(T.names)           # face 'addr' attribute -> part name, for balance checks
    if s.get('role') and s.get('windows', True): ensure_windows(bm, T.names)
    canonical_order(bm)                          # same seed, same order: the centre of mass and the paint read it
    me = bpy.data.meshes.new('Mesh'); bm.to_mesh(me); bm.free(); orient_edges(me)
    ob = bpy.data.objects.new('Spaceship', me); bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    com = centre_of_surface(me)                 # the origin at the centre of mass (surface), y = 0 on a mirrored ship
    if s['symmetry_y'] and not asym['parts']: com.y = 0.0   # exactly: a shift by the sum's last bits would break the mirror
    if s.get('origin'): com = Vector(s['origin'])
    resolved['asym'] = sorted(asym['parts'])    # a corsair's one-sided parts: the ship is not mirrored (export: LODs)
    # A decal adjustment must not change the origin or the rounding of vertices passed to Decimate.
    place_side_numbers(me, T.names, number_moves)
    me.transform(Matrix.Translation(-com)); me.update()
    resolved['com'] = com
    bv = ob.modifiers.new('Bevel', 'BEVEL'); bv.width = s['bevel']; bv.offset_type = 'PERCENT'
    bv.segments = s.get('bevel_segments', 2); bv.profile = s.get('bevel_profile', .25); bv.limit_method = s.get('bevel_limit', 'NONE'); bv.angle_limit = 0.52
    ob.vertex_groups.new(name='hull')
    if bv.limit_method == 'VGROUP': bv.vertex_group = 'hull'
    if not s.get('materials', True): return ob, s, resolved
    for m in paint.materials(s['colors'], s.get('look')): me.materials.append(m)
    resolved['paint'] = paint.paint(me, T.names, s)   # accent zones used
    return ob, s, resolved
