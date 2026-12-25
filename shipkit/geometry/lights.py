"""Lamps, aiming sights and window bands."""
import math
import bpy  # Blender registers bmesh and mathutils on import
import bmesh
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import spaceship_generator as sg
import paint
import weapons
from .mesh import is_hull_part, sides


# ---- lamps -----------------------------------------------------------------------------
LAMP = (.012, .08, .35)              # lens size: share of the ship's length, at least / at most this many metres
LAMP_TOP = .94                       # lens top: this many lens sizes off the surface
LAMP_ON = ('spine', 'pod', 'wing', 'nac', 'blt', 'brg', 'hgr', 'dck', 'cgo', 'hpr', 'prw')   # parts a lamp may stand on (not guns)

def _lamp(bm, p, n, e):
    """One lamp standing on a surface at p, facing n: a low eight-sided gunmetal base (.5 e high, a little narrower at
    the top) and a dome lens on it (radius .44 e, material paint.LIGHTS; export shades both smooth). ~46 triangles;
    its own island, nothing hidden under it. The lens top is LAMP_TOP e out."""
    z = n.normalized(); r = Vector((1, 0, 0)) if abs(z.x) < .9 else Vector((0, 0, 1))
    x = (r - z * r.dot(z)).normalized(); y = z.cross(x)
    m = Matrix((x, y, z)).transposed().to_4x4(); m.translation = p
    base = bmesh.ops.create_cone(bm, cap_ends=True, segments=sides(8), radius1=.55 * e, radius2=.5 * e, depth=.5 * e,
                                 matrix=m @ Matrix.Translation((0, 0, .25 * e)))
    lens = bmesh.ops.create_uvsphere(bm, u_segments=sides(8), v_segments=sides(8) // 2, radius=.44 * e, matrix=m @ Matrix.Translation((0, 0, .5 * e)))
    out = []
    for res, mat in ((base, sg.Material.hull), (lens, paint.LIGHTS)):
        vs = set(res['verts']); fs = [f for f in bm.faces if set(f.verts) <= vs]
        low = [f for f in fs if (f.calc_center_median() - p).dot(z) < (.01 if mat == sg.Material.hull else .5) * e]
        bmesh.ops.delete(bm, geom=low, context='FACES')            # the base's bottom (on the hull), the lens' lower half
        for f in fs:
            if f.is_valid: f.material_index = mat; out.append(f)
    return out

def add_sight(bm, face, w, U):
    """Optical sight under the bow (part kind 'sight', on 'tip': the bow's front face; design_system
    type2_corsair_fighter: the red targeting eye under the chisel nose): a gunmetal housing hanging under the face's
    lower edge, a big red lens over a small one (lamps: _lamp, lens material paint.LIGHTS; export.lamp_uv gives
    'lgt@sight' lenses the red cell). Built on the centre line, so the mirror keeps it whole. lens: the big lens'
    radius in hull sizes U. Part 'lgt@sight' (built in the parts' pass: FINISHED keeps detail off it)."""
    c = face.calc_center_bounds(); zs = [v.co.z for v in face.verts]; xf = max(v.co.x for v in face.verts)
    R = w.get('lens', .07) * U; z1 = min(zs) + R * .6; hh = R * 4.2; dx = R * 3
    K = weapons.Kit(bm); K.box(Vector((xf - dx * .55, 0, z1 - hh / 2)), dx, R * 3, hh, mat=sg.Material.hull)
    xs = xf - dx * .55 + dx / 2
    for zc, r in ((z1 - R * 1.6, R), (z1 - R * 3.35, R * .5)):
        K.tube(Vector((xs + R * .25, 0, zc)), r * 1.2, R * .5, segs=8, caps=False)            # a dark hood round each lens
    K.finish()
    out = _lamp(bm, Vector((xs - R * 1.6, 0, z1 - R * 1.6)), Vector((1, 0, 0)), R / .44)      # the dome's top just
    return out + _lamp(bm, Vector((xs - R * .6, 0, z1 - R * 3.35)), Vector((1, 0, 0)), R * .5 / .44)   # out of the hood

def add_band(bm, T, s):
    """Paint bands round the bow (marks accent 'band', the corsair fighter: two broad burnt-orange bands across the nose,
    design_system type2_corsair_fighter), after the detail: every face of the hull (base, F*, R* and the detail grown
    from them, a planned marking's face too) cut by two planes per band, tilted `tilt` degrees about y
    (+: the top further back than the belly); the pieces between them get face layer 'band' = 1 (made at the start of
    build: a layer made later voids every face held in Python), which paint colours in the accent. band: {at: band
    centres as shares of the hull's length (its parts' faces, not guns reaching past the bow) from the nose, width:
    share of that length, tilt}."""
    b = s['marks'].get('band') or {}; lay = bm.faces.layers.int['band']
    hull = lambda f: is_hull_part(T.names[f[T.layer]])        # a planned marking's face too: bisect keeps it (one piece)
    xs = [v.co.x for f in bm.faces if hull(f) for v in f.verts]; x1 = max(xs); Lb = x1 - min(xs)   # the hull's length (not the guns')
    zc = sum(v.co.z for v in bm.verts) / len(bm.verts)
    t = math.radians(b.get('tilt', 25)); n = Vector((math.cos(t), 0, math.sin(t)))
    for at in b.get('at', [.18, .32]):
        p = Vector((x1 - at * Lb, 0, zc)); w = b.get('width', .045) * Lb / 2
        for d in (-w, w):
            fs = [f for f in bm.faces if hull(f)]
            geom = list(dict.fromkeys([v for f in fs for v in f.verts])) + list(dict.fromkeys([e for f in fs for e in f.edges])) + fs
            bmesh.ops.bisect_plane(bm, geom=geom, plane_co=p + n * d, plane_no=n, dist=1e-6 * Lb)
        for f in bm.faces:
            if hull(f) and abs((f.calc_center_median() - p).dot(n)) < w: f[lay] = 1

def add_lights(bm, T, s, resolved, spots=()):
    """Navigation lamps (spec 'lights', default on), built after all detail on the +y half and the centre line, so the
    mirror makes the starboard ones (export colours nav lamps by side: port red, starboard green):
      nav: the outermost spot of the ship's side (rays from the side), or the top of an arm or engine pod near its tip;
      stern: the rearmost spot on top of the centre line (white); beacons: its highest top and lowest bottom spot (red,
      or the recipe's "beacon" colour).
    Spots are found by rays over a grid one lens apart, so plating and machinery don't hide the ship's outline. A lamp
    needs a face of a hull part (LAMP_ON: no guns, no loads) with room for its base away from the face's edges (the
    bevel rounds those), nothing round it or for 8 lens sizes in front of it, and no turning gun that could sweep
    over it. spots (one-sided parts' nav lamps: add_boom, add_bay 'lamp'): [(part kind, point, facing)] built as
    'lgt@nav/<kind>' instead of the search; one_sided keeps the boom's -y copy and the bay's +y one, so they are
    listed as 'nav1' (not mirrored: export.lights_of) where they end up.
    -> resolved['lights']: (kind, lens top, facing, lens size) in build coordinates."""
    bm.faces.ensure_lookup_table()
    vx = [v.co.x for v in bm.verts]; vy = [v.co.y for v in bm.verts]; vz = [v.co.z for v in bm.verts]
    Lb = max(vx) - min(vx); size = s.get('size') or Lb
    e = min(max(LAMP[0] * size, LAMP[1]), LAMP[2]) * Lb / size
    tree = BVHTree.FromBMesh(bm); socks = resolved['sockets']; far = 4 * Lb
    guns = [(t['yaw'], (socks[t['socket']][1] - t['yaw']).length * 1.1 + 2 * e) for t in resolved['turrets']]
    muzzles = [x[1] for x in socks if x[0] == 'weapon']
    def kind(f):
        nm = T.names[f[T.layer]]; k = nm.split('@')[0] if '@' in nm else 'spine'
        return k if k in LAMP_ON and not ('#' in nm and k in ('cgo', 'hpr')) else None
    def fits(f, p, n):                          # p on face f, its base clear of f's edges, of guns and of anything near
        if f.material_index not in (sg.Material.hull, sg.Material.hull_lights) or kind(f) is None: return False
        ax = [k for k in range(3) if k != max(range(3), key=lambda k: abs(n[k]))]
        for k in ax:
            a, b = min(v.co[k] for v in f.verts), max(v.co[k] for v in f.verts)
            if min(p[k] - a, b - p[k]) < .3 * e + .2 * (b - a): return False
        if any((p - y).length < r for y, r in guns) or any((p - m).length < 3 * e for m in muzzles): return False
        u = Vector([1 if k == ax[0] else 0 for k in range(3)]); w = Vector([1 if k == ax[1] else 0 for k in range(3)])
        for o in [Vector()] + [u * a + w * b for a in (-.7 * e, .7 * e) for b in (-.7 * e, .7 * e)]:
            if tree.ray_cast(p + o + n * .05 * e, n, 8 * e if o.length == 0 else 2 * e)[0] is not None: return False
        return True
    def shoot(o, d):                            # -> (point, normal, face) where a ray from o along d meets the ship
        hit, nrm, i, _ = tree.ray_cast(o, d, far)
        return None if hit is None or nrm.dot(d) > -.9 else (hit, -d, bm.faces[i])
    def best(cands, centred=False):
        for key, (p, n, f) in sorted(cands, key=lambda t: t[0]):
            if centred: p = Vector((p.x, 0, p.z))
            if fits(f, p, n): return p, n
        return None
    xs = [min(vx) + e * (i + .5) for i in range(int(Lb / e))]
    zs = [min(vz) + e * (i + .5) for i in range(int((max(vz) - min(vz)) / e))]
    ys = [e * (i + .5) for i in range(int(max(vy) / e))]
    r6 = lambda v: round(v, 6)
    side = [h for x in xs for z in zs for h in [shoot(Vector((x, max(vy) + e, z)), Vector((0, -1, 0)))] if h]
    tips = [h for x in xs for y in ys for h in [shoot(Vector((x, y, max(vz) + e)), Vector((0, 0, -1)))]
            if h and kind(h[2]) in ('wing', 'nac')]
    up = [h for x in xs for h in [shoot(Vector((x, .02 * e, max(vz) + e)), Vector((0, 0, -1)))] if h]
    down = [h for x in xs for h in [shoot(Vector((x, .02 * e, min(vz) - e)), Vector((0, 0, 1)))] if h]
    def centres(cands):                         # each face once, at its centre (the point furthest from its edges),
        seen = {}                               # found by a ray along the candidate's own direction: on its plane, not
        for key, (p, n, f) in sorted(cands, key=lambda t: t[0]):   # the bounding box's centre off a tilted face
            if f.index in seen: continue
            c = f.calc_center_bounds(); hit, _, i, _ = tree.ray_cast(c + n * e, -n, 3 * e)
            seen[f.index] = (key, (hit, n, f)) if hit is not None and i == f.index else None
        return [v for v in seen.values() if v]
    navs = [((-r6(h[0].y), -r6(h[0].x), r6(h[0].z)), h) for h in side + tips]
    pick = {'nav': None if spots else best(navs) or best(centres(navs)),   # a corsair's boom hides much of the side and plating
            # cuts the rest small (no ray spot of destroyer_02 or cruiser_02 fitted): then the faces' centres
            'beacon': best([((-r6(h[0].z), -r6(h[0].x)), h) for h in up], True),
            'beacon_low': best([((r6(h[0].z), -r6(h[0].x)), h) for h in down], True),
            'stern': best([((r6(h[0].x), -r6(h[0].z)), h) for h in up], True)}
    if not s['symmetry_y']:                     # nothing mirrors the nav lamp: find the starboard one too
        right = [h for x in xs for z in zs for h in [shoot(Vector((x, min(vy) - e, z)), Vector((0, 1, 0)))] if h]
        pick['nav_r'] = best([((r6(h[0].y), -r6(h[0].x), r6(h[0].z)), h) for h in right])
    if pick['stern'] and pick['beacon'] and (pick['stern'][0] - pick['beacon'][0]).length < 8 * e: pick['stern'] = None
    out = []
    for k in ('nav', 'nav_r', 'stern', 'beacon', 'beacon_low'):
        if not pick.get(k): continue
        p, n = pick[k]; k = k[:3] if k == 'nav_r' else k
        T.run(f'lgt@{k}', lambda p=p, n=n: _lamp(bm, p, n, e))
        out.append((k, p + n * LAMP_TOP * e, n, e))
    flip = lambda v: Vector((v.x, -v.y, v.z))
    for who, p, n in spots:                     # the boom's copy stays on -y, the bay's on +y
        T.run(f'lgt@nav/{who}', lambda p=p, n=n: _lamp(bm, p, n, e))
        top = p + n * LAMP_TOP * e
        out.append(('nav1', flip(top), flip(n), e) if who == 'boom' else ('nav1', top, n, e))
    resolved['lights'] = out
