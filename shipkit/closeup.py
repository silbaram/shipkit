"""The ultra profile's close-up levels. The ship itself is the hi profile's, made by export.export_fleet as ever:
its levels, sockets, turrets, collision and far mesh stay. Two richer levels go in front of it (geometry/ultra.py):
LOD0 with every plate, vent and pipe, LOD1 with the same plates without bevels and small parts, then the hi ship and
its own levels. Turret heads and guns get the same two."""
import contextlib
import hashlib
from itertools import combinations
import os
import sys
import tempfile

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

import arcs
import catalog
import motion
import paint
import shipspec as S
import spaceship_generator as sg
from geometry import mesh as topology, ultra

M = sg.Material
PLATED_M = 28              # a class whose smallest ship is this long wears armour plates; smaller ones keep a clean hull
ROUND = 4, 3               # times the sides of round parts (barrels, bells, lamps) in the close-up levels: plated, clean
BEVEL = 3, 2               # segments of the first level's bevels, likewise
PX = 4096                  # their textures: the kit's drawing at its full size, 1 mm a pixel
GLASS = .32                # opacity of a fighter's canopy, with a cockpit behind it
AO_RAYS = 24


def textures():
    """The kit's hull textures at PX, next to the committed ones -> their folder. Drawn on first use and again when
    make_textures.py changes (about a minute): 'done' holds its hash. Another build may be reading the folder, so
    finished files are moved in whole; 'done' goes first and comes back last."""
    folder = os.path.join(paint.TEX, str(PX)); done = os.path.join(folder, 'done')
    with open(os.path.join(paint.TEX, 'make_textures.py'), 'rb') as fh: want = hashlib.sha256(fh.read()).hexdigest()

    def finished():
        try:
            with open(done, encoding='utf8') as fh: return fh.read().strip() == want
        except FileNotFoundError: return False

    if not finished():
        if paint.TEX not in sys.path: sys.path.append(paint.TEX)
        import make_textures
        print(f'[ultra] drawing the {PX} px textures once into {folder}', flush=True)
        os.makedirs(folder, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=folder, prefix='draw-') as new:
            make_textures.main(PX, new); files = sorted(os.listdir(new)); stamp = os.path.join(new, 'done')
            if finished(): return folder                         # another build was quicker
            with open(stamp, 'w', encoding='utf8') as fh: fh.write(want + '\n')
            with contextlib.suppress(FileNotFoundError): os.remove(done)
            for name in files: os.replace(os.path.join(new, name), os.path.join(folder, name))
            os.replace(stamp, done)
    return folder


def armoured(sp):
    """Is this ship one of the big classes, which get armour plates all over (geometry/ultra.py)? The class decides, not
    the ship, so all its ships look alike: carrier, freighter and battleship."""
    try: size = catalog.recipe_for(sp['role'], sp.get('look'))['size'][0]
    except (KeyError, SystemExit): size = sp['size']                                   # a spec of no known class
    return size >= PLATED_M


def round_spec(sp, com):
    """The spec of a ship's round build, which its close-up levels stand on. It is built about the ship's own centre
    (com): its own lies a little off, and paint patches and tones go by a face's place."""
    return {**sp, 'round': ROUND[not armoured(sp)], 'origin': tuple(com)}


def _corners(me, faces):
    return [[tuple(me.vertices[v].co) for v in me.polygons[i].vertices] for i in faces]


def _face_colors(me):
    c = me.color_attributes['Color'].data; return [[Vector(c[i].color[:3]) for i in p.loop_indices] for p in me.polygons]


def _wear(ob, s, names):
    """The hi ship's wear (--wear), as export.export_fleet lays it on the bevelled ship: paint.weather picks plates and
    edges by number and fold, so the round build would draw its own and swap it for this one at the hi level.
    -> what _lend needs: the points, and per part and material its faces with the change at their corners."""
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bm = bmesh.new(); bm.from_mesh(me); topology.canonical_order(bm); bm.to_mesh(me); bm.free(); topology.orient_edges(me)
    plain = _face_colors(me); paint.weather(me, names, s); worn = _face_colors(me); tags = me.attributes['addr'].data; parts = {}
    co = [v.co.copy() for v in me.vertices]
    for p, a, b in zip(me.polygons, plain, worn):
        parts.setdefault((names[tags[p.index].value], p.material_index), []).append((tuple(p.vertices), [y - x for x, y in zip(a, b)]))
    bpy.data.meshes.remove(me)
    return co, {k: v for k, v in parts.items() if any(d.length > 1e-6 for _, ds in v for d in ds)}


def _lend(me, names, wear):
    """Lay the hi ship's wear on its round build: every corner takes the change of the nearest corner of the face
    under it (the same part and material; the flat faces are the same ones, only without their bevels)."""
    co, parts = wear; colors = me.color_attributes['Color'].data; tags = me.attributes['addr'].data; trees = {}
    for p in me.polygons:
        key = names[tags[p.index].value], p.material_index
        if key not in parts: continue
        faces = parts[key]
        if key not in trees: trees[key] = BVHTree.FromPolygons(co, [vs for vs, _ in faces], epsilon=0.0)
        hit = trees[key].find_nearest(p.center)[2]
        if hit is None: continue
        vs, change = faces[hit]
        for li in p.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co; d = change[min(range(len(vs)), key=lambda k: (co[vs[k]] - v).length_squared)]
            if d.length > 1e-6: colors[li].color = (*(min(max(a + b, 0.0), 1.0) for a, b in zip(colors[li].color[:3], d)), 1.0)


def _touching(pieces, mounts, limits, com, f):
    """The turrets whose heads or barrels touch another turret's somewhere in their travel. The hi ship's never do
    (clearance.py sets the limits of the travel), but armour and hatches on a housing reach a few centimetres further."""
    if len(pieces) < 2: return set()
    moving = {}; c = np.array([com.x, com.z, -com.y]); axes = lambda x: x.tris()[..., [0, 2, 1]] * [1, 1, -1]
    for j, (head, gun) in pieces.items():
        t, mirrored = mounts[j]; yaw, pitch, up = motion.pivots(t, mirrored); yaw, pitch = (yaw - c) * f, (pitch - c) * f
        moving[j] = motion.Turret(limits[j] if limits else {}, yaw, (axes(head[0]) - yaw) @ up, (axes(gun[0]) - pitch) @ up, (pitch - yaw) @ up, up)
    return {j for pair in combinations(moving, 2) if motion.collision(moving[pair[0]], moving[pair[1]]) for j in pair}


def prepare(built):
    """Take a ship balance accepted (spec, object, resolved spec, result, info), build its round version, dress it, and
    build the ship again -> (the same ship, its close-up levels as arrays)."""
    import export
    sp, ob, s, res, info = built; f = sp['size'] / ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).dimensions.x
    com = res['com'].copy(); mid = Vector((com.x, 0, com.z)) if s.get('symmetry_y') else com      # work round the centre plane
    keep = {k: res[k] for k in ('arcs', 'tris') if k in res}; decal = ob.data.attributes.get('decal')
    shift = com - mid; marks = [[(Vector(v) + shift) * f for v in m] for m in _corners(ob.data, [i for i, d in enumerate(decal.data) if d.value])] if decal else []
    where = lambda x: [(k, tuple(round(c, 3) for c in p)) for k, p, *_ in x['sockets']]; sockets = where(res)

    wear = _wear(ob, s, res['names']) if s.get('wear') else None
    armour = armoured(sp); ob, rs, rr = S.build(round_spec(sp, com)); me = ob.data
    if where(rr) != sockets: raise SystemExit(f"{sp['seed']}: the round build of the ship has other sockets: no ultra version")
    names = rr['names']
    if wear: _lend(me, names, wear)
    me.transform(Matrix.Translation(com - mid))
    ultra.flatten(me, f, sp['size'])
    d = ultra.Dresser(me, names, rr['nozzles'], rs, f, mid, marks, armour); d.layout()
    levels = []
    for m in (ultra.bake(ob, BEVEL[not armour]), me.copy()):                   # LOD0 stands on the bevelled ship, LOD1 on the plain one
        export.uvbox.box_uv(m, scale=f / export.TILE_M); export.round_uv(m, names, f / export.TILE_M)
        tags = m.attributes['turret'].data
        for t in sorted({x.value for x in tags} - {0}):         # turret bearings, housings and barrels: no panel seams
            export.uvbox.plain_panel(m, export.FAR_UV, faces=[p for p in m.polygons if tags[p.index].value == t])
        export.lamp_uv(m, names, mid, rs.get('beacon', 'red'))
        base = ultra.Soup.of(m, f); shown = np.array(d.decal)[base.src] == 0; levels.append(base.pick(shown))
    sheet = d.dress(levels[0]); plated = np.zeros(len(me.polygons), bool); plated[sorted(d.plated)] = True
    glow = (M.exhaust_burn, M.glow_disc, paint.LIGHTS)
    bare = []                                                   # the turrets without their fittings
    for i, base in enumerate(levels):
        guns = base.pick(base.tag > 0); guns.co[:, 1] -= shift.y * f; bare.append(guns)
        floor = plated[base.src] & ~np.isin(base.mat, glow); base.col[floor[base.owner()]] *= .45     # what shows in the gaps
        full = base + sheet.soup(light=i == 1); full.co[:, 1] -= shift.y * f; levels[i] = full
    com_y = com.y * f; pieces = {}; cut = [np.zeros(len(x.count), bool) for x in levels]
    by_sock = {t['socket']: (n, t) for n, t in enumerate(rr['turrets'])}; mounts = {}

    def piece(j, x, k):
        """Turret j's faces in a level: 0 its head, 1 its gun."""
        t, mirrored = mounts[j]; y = t['yaw'].y; side = 0 if abs(y) < 1e-3 else (-1 if mirrored else 1) * (1 if y > 0 else -1)
        return (x.tag == 2 * by_sock[t['socket']][0] + 1 + k) & ((x.centres()[:, 1] + com_y) * side > 0 if side else True)

    for j, (si, mirrored) in enumerate(arcs.weapon_sources(rr, rs.get('symmetry_y'))):
        if si not in by_sock: continue
        mounts[j] = by_sock[si][1], mirrored; pieces[j] = ([], [])
        for i, x in enumerate(levels):
            for k in (0, 1): mask = piece(j, x, k); cut[i] |= mask; pieces[j][k].append(x.pick(mask))
    dressed = set(pieces)
    while touching := _touching(pieces, mounts, keep.get('arcs'), com, f) & dressed:
        for j in sorted(touching): pieces[j] = tuple([x.pick(piece(j, x, k)) for x in bare] for k in (0, 1))
        dressed -= touching
    hull = [x.pick(~c) for x, c in zip(levels, cut)]; reach = export.AO_RADIUS * sp['size']
    for i, x in enumerate(hull):
        rays = AO_RAYS if i == 0 else 16
        near = {j: x.pick(np.linalg.norm(x.centres() - p[0][i].co.mean(0), axis=1) < 2 * reach + np.ptp(p[0][i].co, axis=0).max()) for j, p in pieces.items()}
        x.occlude(reach, rays=rays)
        for j, (head, gun) in pieces.items():
            head[i].occlude(reach, [near[j], gun[i]], rays); gun[i].occlude(reach, [near[j], head[i]], rays)

    paint.MAPS = textures()                                     # the ship once more, as it was, with the larger textures
    try: ob, s, res = S.build(sp)
    finally: paint.MAPS = None
    res.update(keep)
    return (sp, ob, s, res, info), {'hull': hull, 'turrets': pieces}


def _object(name, me, parent):
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.parent = parent; return o


def _errors(o, e):
    """The levels' errors as the object's extras (export.make_lods)."""
    import export
    o['lod_error_m'] = e; o['MSFT_screencoverage'] = [round(export.screen_coverage(o.dimensions.length / 2, x), 6) for x in e] + [0.0]


def _front(o, two, levels, err, mats, skip=lambda x: x):
    """Put the two close-up levels before an object's mesh and its levels, each with fewer triangles than the one
    before (a small barrel's light version can be simpler than the hi one, which then goes) -> (LOD objects, errors)."""
    import export
    hi = o.data; name = o.name; a, b = skip(two[0]), skip(two[1]); full = ultra.Soup.of(hi); out = []; e = 0.0
    e1, e2 = a.gap(b), a.gap(full); o.data = two[0].mesh(name, mats); fewest = export.tri_n(o)
    row = [(_object(f'{name}_close1', two[1].mesh(name, mats), o), e1), (_object(f'{name}_close2', hi, o), e2)] + [(lo, e2 + x) for lo, x in zip(levels, err)]
    for lo, x in row:
        n = export.tri_n(lo)
        if n >= fewest: me = lo.data; bpy.data.objects.remove(lo); bpy.data.meshes.remove(me); continue
        e = round(max(x, e + 1e-3), 4); fewest = n; out.append((lo, e))
    for k in range(len(out) - 1, -1, -1): out[k][0].name = out[k][0].data.name = f'{name}_LOD{k + 1}'
    return [lo for lo, _ in out], [x for _, x in out]


def apply(ob, base, rich, turrets, tlods, lods, err, far, groups, offset):
    """Put the close-up levels in front of a finished hi ship. base: it without its markings; turrets: fleet.json rows;
    far: (object, error, levels, their errors); groups: its markings as face lists; offset: how far they stand off it.
    -> dict: lods, err, tlods, far errors, marks (the lights of LOD0 as a mesh, face lists into it), offset."""
    import export
    hi_ship = ob.data; mats = list(hi_ship.materials); L = max(ob.dimensions); order = [i for g in groups for i in g]
    glass = (rich['hull'][1].src == ultra.COCKPIT).any()
    decals = ultra.Soup.of(hi_ship).pick(np.isin(np.arange(len(hi_ship.polygons)), order)) if order else None
    ob.data = base.data.copy(); ob.data.name = ob.name            # the hi level: the ship without markings
    outside = lambda x: x.pick(x.src >= -1)                      # errors: what is seen of the ship, not the depth of its openings
    lods, err = _front(ob, rich['hull'], lods, err, mats, outside); hi = lods[1].data
    if glass:                                                   # a canopy to look through, down to the hi level
        inner = rich['hull'][1].pick(rich['hull'][1].src == ultra.COCKPIT).mesh('cockpit', mats, normals=False)
        bm = bmesh.new(); bm.from_mesh(hi); bm.from_mesh(inner); bm.to_mesh(hi); bm.free(); bpy.data.meshes.remove(inner)
        sh = next(n for n in mats[paint.CANOPY].node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); sh.inputs['Alpha'].default_value = GLASS
        for lo in lods[2:]:                                     # further off dark glass will do
            col = lo.data.color_attributes['Color'].data
            for p in lo.data.polygons:
                if p.material_index != paint.CANOPY: continue
                p.material_index = M.hull_dark
                for i in p.loop_indices: col[i].color = (*export.CANOPY_FAR, 1)
    new = {}
    for t in turrets:
        t['tris'] = 0; j = t.pop('at')
        for k, key in enumerate(('node', 'gun')):
            o = bpy.data.objects[t[key]]; inv = np.array(o.matrix_world.inverted()); two = rich['turrets'][j][k]
            for x in two: x.co = x.co @ inv[:3, :3].T + inv[:3, 3]
            new[o.name] = _front(o, two, *tlods[o.name], mats); t['tris'] += export.tri_n(o)
    bpy.context.view_layer.update()
    for name, (_, e) in new.items(): _errors(bpy.data.objects[name], e)
    _errors(ob, err)
    fo, fe, fl, fle = far; fe, fle = round(fe + err[1], 4), [round(x + err[1], 4) for x in fle]
    if fl: _errors(fo, fle)
    marks = None; off = 0.0
    if order:                                                   # the markings laid on the plates
        hull = rich['hull'][0]; tree = hull.tree(); off = min(max(export.decal_lift(err[0] * export.PX_PER_RAD), export.DECAL_OFF[0]), export.DECAL_OFF[1] * L)
        rank = {i: k for k, i in enumerate(sorted(order))}; mine = [sorted(rank[i] for i in g) for g in groups]
        N, A = decals.normals(); polys = decals.polys(); cap = .01 * L; mid = decals.centres()
        for g in mine:
            n = Vector((N[g] * A[g][:, None]).sum(0)).normalized(); pts = list(dict.fromkeys(int(v) for i in g for v in polys[i])); top = 0.0
            for p in [Vector(decals.co[v]) for v in pts] + [Vector(mid[i]) for i in g]:
                q = p - n * offset; hit = tree.ray_cast(q + n * cap, -n, cap)[0]
                if hit is not None: top = max(top, (hit - q).dot(n))
            decals.co[pts] += np.array(n) * (top + off - offset)
        lamps = hull.pick(hull.mat == paint.LIGHTS); n = len(lamps.count)
        marks = (lamps + decals).mesh('marks', mats, normals=False), [[n + i for i in g] for g in mine]
        full = rich['hull'][0] + decals; old = ob.data; ob.data = full.mesh(ob.name, mats); bpy.data.meshes.remove(old); ob.data.name = ob.name
    if hi_ship.users == 0: bpy.data.meshes.remove(hi_ship)
    return {'lods': lods, 'err': err, 'tlods': new, 'far': (fe, fle), 'marks': marks, 'offset': off}
