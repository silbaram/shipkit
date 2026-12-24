"""Prows, booms and asymmetric side bays with sockets and turrets."""
import math
import bpy  # Blender registers bmesh and mathutils on import
import bmesh
from mathutils import Matrix, Vector
import spaceship_generator as sg
import paint
import weapons
from .mesh import split_face, transform, walls
from .mining import build_drill


def add_prow(bm, face, w, sockets):
    """Split twin-prong bow (part kind 'prow', on the bow's front face, design_system: vanguard 'hull_split_wedge',
    sovereign split ceramic cowl): the face cut across y into prong | slot | channel | slot | prong, the channel's lower
    part (floor share of the height) grown forward as a low floor, the prongs grown forward `length` face widths and
    drawn to a wedge point (taper: [y, z] of their tip), slots and the channel's back wall dark. On the floor, by style:
      rail (vanguard spinal railgun): two dark rails, `coils` glowing coils between them, a muzzle block; weapon railgun
      lance (sovereign prism lance): a glowing channel strip along the floor, gold fins on the prongs' inner edges
      fighter: a long barrel with a brake (or a glow ring: laser) between short prongs
    The weapon (w['weapon']) fires from the floor's front end (socket, fixed, +x), clear between the prong tips.
    channel: the channel's half width as a share of the face's half width; slot: the slot width (same unit)."""
    c = face.calc_center_bounds(); ys = [v.co.y for v in face.verts]; zs = [v.co.z for v in face.verts]
    hw, z0, z1 = (max(ys) - min(ys)) / 2, min(zs), max(zs); fh = z1 - z0; fy = 2 * hw
    ch = w.get('channel', .26) * hw; sl = w.get('slot', .07) * hw; L = w.get('length', 1.2) * fy
    strips = split_face(bm, face, 1, [c.y - ch - sl, c.y - ch, c.y + ch, c.y + ch + sl], dist=1e-5)   # a cut on a chamfer corner
    if len(strips) != 5: return
    pr0, s0, mid, s1, pr1 = strips
    lo, hi = split_face(bm, mid, 2, [z0 + fh * w.get('floor', .42)])
    for g in (s0, s1, hi): g.material_index = sg.Material.hull_dark
    ty, tz = w.get('taper', [.55, .4])
    def inner_corner(face):
        return min((v.co for v in face.verts), key=lambda p: (-p.z, abs(p.y - c.y))).copy()

    rails = []
    for pr in (pr0, pr1):                                    # prongs: a long straight run, then the wedge point
        if w.get('style') == 'lance': start = inner_corner(pr)
        f = sg.extrude_face(bm, pr, L * .62); transform(bm, f.verts, f.calc_center_bounds(), sy=.92, sz=.88, move=(0, 0, -.04 * fh))
        if w.get('style') == 'lance': rails.append((start, inner_corner(f)))
        f = sg.extrude_face(bm, f, L * .38); transform(bm, f.verts, f.calc_center_bounds(), sy=ty, sz=tz, move=(0, 0, -.18 * fh))
    Lf = L * w.get('floor_len', .86)
    fl = sg.extrude_face(bm, lo, Lf); transform(bm, fl.verts, fl.calc_center_bounds(), sz=.85, move=(0, 0, -.04 * fh))
    top = max(walls(fl), key=lambda g: g.normal.z); zt = max(v.co.z for v in top.verts)
    x0, x1 = min(v.co.x for v in top.verts), max(v.co.x for v in top.verts)
    K = weapons.Kit(bm); st = w.get('style', 'rail'); kind = w.get('weapon')
    h = min(fh * .16, ch * .5)
    if st == 'rail':
        for sgn in (-1, 1):
            K.box(Vector(((x0 + x1) / 2, c.y + sgn * ch * .62, zt + h / 2)), x1 - x0, ch * .22, h)              # rails
        n = w.get('coils', 5)
        for k in range(n):
            K.box(Vector((x0 + (x1 - x0) * (.15 + .75 * k / max(n - 1, 1)), c.y, zt + h * .45)), (x1 - x0) * .045, ch * .95, h * .7, mat=sg.Material.glow_disc)
        K.box(Vector((x1 - (x1 - x0) * .03, c.y, zt + h * .55)), (x1 - x0) * .06, ch * 1.3, h * 1.1)           # muzzle block
    elif st == 'lance':
        # The floor drops toward the bow. Seat the light guide on it and
        # carry the gold rails along the actual upper edges of the prongs.
        drop = zt - min(v.co.z for v in top.verts)
        K.box(Vector(((x0 + x1) / 2, c.y, zt + h * .12 - drop / 2)), (x1 - x0) * .96, ch * .7,
              h * .24 + drop, mat=sg.Material.glow_disc)
        for start, end in rails:
            K.beam(start.lerp(end, .06), end, min(sl * .9, fh * .1), mat=paint.TRIM)
        # A low sill and two raked jaws leave the central emitter exposed.
        K.box(Vector((x1 - Lf * .02, c.y, zt - drop / 2)), Lf * .04, ch * 1.1, drop + .04 * h, mat=paint.TRIM)
        for side in (-1, 1):
            K.block(Vector((x1, c.y + side * ch * .435, zt + h * .3)),
                    (-Lf * .09, 0, ch * .115), (-Lf * .07, -Lf * .035, ch * .085),
                    h * .6, mat=paint.TRIM)
    else:                                                    # fighter: a gun between the prongs
        br = min(ch * .32, fh * .12)
        K.tube(Vector(((x0 + x1) / 2 + (x1 - x0) * .1, c.y, zt + br * 1.1)), br, (x1 - x0) * .9)
        if kind == 'laser':
            K.tube(Vector((x1 - (x1 - x0) * .2, c.y, zt + br * 1.1)), br * 1.6, (x1 - x0) * .06, mat=sg.Material.glow_disc)
        else:
            K.tube(Vector((x1 + (x1 - x0) * .02, c.y, zt + br * 1.1)), br * 1.45, (x1 - x0) * .1)
    K.finish()
    if kind:
        sockets.append(('weapon', Vector((x1 + (x1 - x0) * .1, c.y, zt + h * .6)), Vector((1, 0, 0)), kind, 'fixed', 1))

ASYM = ('boom', 'bay')    # corsair parts on one side only (add_boom: starboard, add_bay: port)

def add_boom(bm, face, w, T, a, U, H, sockets, turrets, lamps=None):
    """Corsair starboard ordnance boom (part kind 'boom', design_system TYPE 2: 'boom_starboard_ordnance'), from the
    biggest +y side face of a segment: a long armoured beam beside the hull on two struts, a wedge nose, on its top a
    turning gun (w['top']) and, on the top of its front, a launcher (w['front']), under it a gun (w['bottom']); each a
    weapon part as weapons.mount builds it (keys of a turret part). drill (miners: an excavation arm): a drill on the
    nose (build_drill: size = collar radius per half the nose, head, tiers, teeth, sides, rows), parts 'drl@<a>/boom'.
    gatling / rockets (the corsair fighter, design_system type2_corsair_fighter): a flat armoured front plate and a
    raised top plate instead of the wedge nose; on the front a fixed six-barrel gun (weapons.gatling: size = radius per
    boom height, barrel = length per boom length, y/z = shares of the boom's width/height from its centre; socket weapon
    'rotary') high and outboard, and a rocket pod (weapons.rocket_box: tubes [cols, rows], length per boom length, w/h
    shares, y/z, sunk: how far behind the front, in pod lengths) low and inboard; parts 'tur@<a>/boom3', '/boom4', both
    'fixed'; brow: an armoured block on the top plate's front, sloped back over the guns (height per boom height).
    Struts only when out > .05 (a boom set against the hull needs none). lamp: the starboard nav lamp
    on the boom's outer side near its front (a spot in `lamps`; add_lights builds it, the concept's green lamp on the
    boom: the boom and cage hide the hull's sides). Sizes in hull sizes U: length,
    width, height, out (gap from the hull side); shift_x: share of the face length (+ = forward); z: share of the face height.
    Built on +y like every part, before the mirror; build() keeps only the -y copy (and the port bay's +y copy), so
    lamps, markings and detail were placed with it there on both sides. -> its weapons' socket indices."""
    c = face.calc_center_bounds(); xs = [v.co.x for v in face.verts]; zs = [v.co.z for v in face.verts]
    fx, z0, z1 = max(xs) - min(xs), min(zs), max(zs)
    L = w.get('length', 2.2) * U; W = w.get('width', .4) * U; Hb = w.get('height', .34) * U
    yb = c.y + w.get('out', .4) * U + W / 2; xb = c.x + w.get('shift_x', .15) * fx; zb = c.z + w.get('z', 0) * (z1 - z0)
    gat, rkt = w.get('gatling'), w.get('rockets')          # fighters: a gatling and a rocket pod on a flat front
    def body():
        K = weapons.Kit(bm)
        for t in ((-.24, .2) if w.get('out', .4) > .05 else ()):   # two struts from the hull side (none on a boom set into it)
            K.box(Vector((xb + t * L, (c.y - .05 * U + yb) / 2, zb)), L * .16, yb - c.y + .05 * U, Hb * .55, mat=sg.Material.hull)
        K.finish()
        res = bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(Vector((xb, yb, zb))) @ Matrix.Diagonal((L, W, Hb, 1)))
        vs = set(res['verts']); box = [g for g in bm.faces if set(g.verts) <= vs]
        front, rear = max(box, key=lambda g: g.normal.x), min(box, key=lambda g: g.normal.x)
        top, bottom = max(box, key=lambda g: g.normal.z), min(box, key=lambda g: g.normal.z)
        if gat or rkt:       # a flat armoured front plate (the guns stand on it) and a raised plate along the top
            front = sg.extrude_face(bm, front, L * .04); transform(bm, front.verts, front.calc_center_bounds(), sy=.92, sz=.9)
            top = sg.extrude_face(bm, top, Hb * .12); transform(bm, top.verts, top.calc_center_bounds(), sx=.72, sy=.7, move=(-L * .1, 0, 0))
            if w.get('brow'):    # an armoured brow over the guns: a block on the top's front, sloped back, overhanging them
                K = weapons.Kit(bm); bh = Hb * w['brow']; hx = L * .18
                K.block(Vector((xb + L / 2 - hx + L * .06, yb, zb + Hb / 2 + bh / 2 - Hb * .04)), (-hx, hx, W * .5), (-hx, hx - L * .14, W * .44), bh, mat=sg.Material.hull)
                K.finish()
        else:
            front = sg.extrude_face(bm, front, L * .12); transform(bm, front.verts, front.calc_center_bounds(), sy=.75, sz=.6, move=(0, 0, -Hb * .08))
        rear = sg.extrude_face(bm, rear, L * .05); transform(bm, rear.verts, rear.calc_center_bounds(), sy=.85, sz=.8)
        return top, bottom
    top, bottom = T.run('bom@' + a, body)
    if w.get('lamp') and lamps is not None: lamps.append(('boom', Vector((xb + L * w['lamp'], yb + W / 2, zb + Hb * .2)), Vector((0, 1, 0))))
    first = len(sockets)
    xf = xb + L / 2 + L * .04                                   # the front plate
    if gat:                  # the six-barrel cluster, high and outboard on the front (y, z: shares of the boom's width, height)
        R = Hb * gat.get('size', .28)
        def g():
            K = weapons.Kit(bm); m = weapons.gatling(K, Vector((xf, yb + W * gat.get('y', .24), zb + Hb * gat.get('z', .1))), R, L * gat.get('barrel', .6)); K.finish(); return m
        sockets.append(('weapon', T.run(f'tur@{a}/boom3', g), Vector((1, 0, 0)), gat.get('weapon', 'rotary'), 'fixed', 1))
    if rkt:                  # the rocket pod low and inboard on the front, half sunk into the boom (w, h: its size in shares)
        sx = L * rkt.get('length', .22); cols, rows = rkt.get('tubes', [3, 4])
        def k():
            K = weapons.Kit(bm); m = weapons.rocket_box(K, Vector((xf - sx * rkt.get('sunk', .45), yb + W * rkt.get('y', -.24), zb + Hb * rkt.get('z', -.12))),
                                                        sx, W * rkt.get('w', .4), Hb * rkt.get('h', .6), cols, rows); K.finish(); return m
        sockets.append(('weapon', T.run(f'tur@{a}/boom4', k), Vector((1, 0, 0)), rkt.get('weapon', 'rocket'), 'fixed', 1))
    if w.get('drill'):       # corsair miners: the boom is a one-sided excavation arm, a drill on its wedge nose
        dr = w['drill']; R = .5 * min(W * .75, Hb * .6) * dr.get('size', 1.0)
        build_drill(bm, T, f'{a}/boom', xb + L / 2 + L * .12, zb - Hb * .08, R, dr.get('head', 1.2), dr.get('tiers', 2),
               dr.get('teeth', 7), yc=yb, m=dr.get('sides', 10), rows=dr.get('rows', 1))
    pieces = split_face(bm, top, 0, [xb + L * .12]) if w.get('front') else [top]
    for k, (f, up, wk) in enumerate([(pieces[0], True, w.get('top')), (bottom, False, w.get('bottom')),
                                     (pieces[-1] if len(pieces) > 1 else None, True, w.get('front'))]):
        if not wk or f is None or not f.is_valid: continue
        T.run(f'tur@{a}/boom{k}', lambda f=f, up=up, wk=wk: weapons.mount(bm, f, {'look': 'outlaw', **wk}, up, sockets, turrets, H))
    return list(range(first, len(sockets)))

def add_bay(bm, face, w, T, a, U, lamps=None):
    """Corsair port engineering bay (part kind 'bay', design_system TYPE 2: 'bay_orbital_truss_cryo'): the armour of a
    segment's +y side stripped (its face hull_dark), over it an open truss cage (gunmetal beams: posts, rails, X braces
    on the outside) holding `spheres` cryo tanks (trim, silver: part '...#cryo'), a reactor core (a glowing drum in a
    cage of bars) and, at the cage's back, copper radiator vanes (trim, part 'rad@...': `radiators` slanted plates).
    depth: how far the cage stands out, in hull sizes U. pod (fighters): _rad_pod instead of the cage, or with cage
    true the pod hangs under the cage (the corsair fighter, design_system type2_corsair_fighter). Its options: bays (frame
    posts), rise (the cage's top over the face, U), core_r / core_h (core radius per sphere radius, height share),
    roof (copper plates over the cage from roof_from of its length: `roof` panels along, two rows). With cage and
    armour (the cage set into the hull, design_system type2_corsair_fighter): the cage's posts, braces and top ribs in
    hull material (paint: titanium), X braces over its open top too, no bottom ribs or rails; the sphere at its front,
    the core behind it with full-height bars, roof = copper slats across the back roof_len of its length; part
    'bay@<a>/armour' (hull paint): a stern block behind the cage, taller than it, a ledge under it (ledge: its height
    share) reaching out past the cage, its front sloped back, and a heavy top edge; lamp: the port nav lamp on the stern
    block's outer face, a spot in `lamps` (like add_boom's). Built on +y; build() keeps only that copy."""
    if w.get('pod') and not w.get('cage'): return _rad_pod(bm, face, w['pod'], T, a, U)
    c = face.calc_center_bounds(); xs = [v.co.x for v in face.verts]; zs = [v.co.z for v in face.verts]
    x0, x1, z0, z1 = min(xs), max(xs), min(zs), max(zs); fx, fh = x1 - x0, z1 - z0
    face.material_index = sg.Material.hull_dark
    cage = w.get('cage'); fore = cage and w.get('armour')     # the corsair fighter's cage (type2_corsair_fighter)
    D = w.get('depth', .3) * U; t = min(fh, fx) * (.06 if cage else .045); y0 = c.y; y1 = c.y + D
    m = fx * .06; xa, xb = x0 + m, x1 - m; za, zb = z0 + fh * .08, z1 - fh * .08 + w.get('rise', 0) * U   # rise: the top over the side
    nr = w.get('radiators', 3); xr = xb - (xb - xa) * (.3 if nr else 0)   # the radiators take the back third
    mt = sg.Material.hull if cage else None                  # the fighter's lattice: titanium (paint: metal), not dark
    def frame():
        K = weapons.Kit(bm); n = w.get('bays') or max(2, round((xb - xa) / (zb - za)) + 1)
        for i in range(n + 1):
            x = xa + (xb - xa) * i / n
            K.box(Vector((x, y1, (za + zb) / 2)), t, t, zb - za + t, mat=mt)             # posts
            for z in ((zb,) if fore else (za, zb)): K.box(Vector((x, (y0 + y1) / 2, z)), t, D, t, mat=mt)   # ribs back to the hull
            if i < n:
                xn = xa + (xb - xa) * (i + 1) / n
                K.beam(Vector((x, y1, za)), Vector((xn, y1, zb)), t * .8, mat=mt)        # X braces on the outside
                K.beam(Vector((x, y1, zb)), Vector((xn, y1, za)), t * .8, mat=mt)
                if fore:                                                                 # and over the open top
                    K.beam(Vector((x, y0, zb)), Vector((xn, y1, zb)), t * .8, mat=mt)
                    K.beam(Vector((x, y1, zb)), Vector((xn, y0, zb)), t * .8, mat=mt)
        if not fore:
            for z in (za, zb): K.box(Vector(((xa + xb) / 2, y1, z)), xb - xa + t, t * 1.3, t * 1.3)   # rails
        K.finish()
    T.run('bay@' + a, frame)
    lh = (zb - za) * w.get('ledge', .18) if fore else 0     # the armoured ledge under the cage (armour)
    if w.get('armour'):      # the cage set into the hull (type2_corsair_fighter): a stern block behind it, taller than the
        def armour():        # cage, a ledge under it reaching past its outer face, its front sloped back, a heavy top edge
            K = weapons.Kit(bm); T_ = fx * .1; e = D * .12; hk = mt or sg.Material.hull
            K.box(Vector((xa - T_ / 2, (y0 + y1 + e) / 2, (za - lh + zb + t * 3) / 2)), T_, D + e, zb + t * 3 - za + lh, mat=hk)
            hx = (xb - xa) / 2; hy = (D + e) / 2
            K.block(Vector(((xa + xb) / 2, (y0 + y1 + e) / 2, za - lh / 2)), (-hx, hx - lh, hy), (-hx, hx + lh * .6, hy), lh, mat=hk)
            K.box(Vector(((xa + xb) / 2, y1, zb)), xb - xa, t * 2.2, t * 2.2, mat=hk)
            K.finish()
        T.run('bay@' + a + '/armour', armour)
        if w.get('lamp') and lamps is not None:     # the port nav lamp on the stern block's outer face
            lamps.append(('bay', Vector((xa - fx * .05, y1 + D * .12, (za + zb) / 2 + (zb - za) * .2)), Vector((0, 1, 0))))
    rs = min(D * .48, (zb - za) * .42); ns = w.get('spheres', 2)
    room = (xr - xa) - (rs * 2.4 if w.get('core', True) else 0)
    ns = max(1, min(ns, int(room / (rs * 2.15)))) if ns else 0
    xs_sph = [(xb - rs * 1.2 - i * rs * 2.15) if fore else (xa + rs * 1.1 + i * rs * 2.15) for i in range(ns)]   # fore: from the front
    def feed(K, x):
        # A short feed running from the side plating into each vessel inside the cage.
        z = (za + zb) / 2
        y = c.y - (face.normal.x * (x - c.x) + face.normal.z * (z - c.z)) / face.normal.y
        K.beam(Vector((x, y - t, z)), Vector((x, y0 + D * .5, z)), t * 1.5)
    def tanks():
        K = weapons.Kit(bm)
        for x in xs_sph:
            feed(K, x)
            K.sphere(Vector((x, y0 + D * .5, (za + zb) / 2)), rs, mat=paint.TRIM, **({'segs': 10, 'rings': 6} if w.get('cage') else {}))
        K.finish()
    if ns: T.run('bay@' + a + '#cryo', tanks)
    if w.get('core', True):
        def core():
            K = weapons.Kit(bm); rc = rs * w.get('core_r', .55); zc = (za + zb) / 2
            xc = (xs_sph[-1] - rs * 1.15 - rc * 1.3 if fore else xs_sph[-1] + rs * 2.2) if xs_sph else xa + (xr - xa) * .5
            feed(K, xc)
            K.tube(Vector((xc, y0 + D * .5, zc)), rc, (zb - za) * w.get('core_h', .7), segs=8, axis='z', mat=sg.Material.glow_disc)
            for k in range(4):                                                           # the cage's bars
                ang = math.pi / 4 + k * math.pi / 2
                K.box(Vector((xc + math.cos(ang) * rc * 1.25, y0 + D * .5 + math.sin(ang) * rc * 1.25, zc)), t * .7, t * .7, (zb - za) * (1 if fore else .78))
            for dz in (-.4, .4): K.tube(Vector((xc, y0 + D * .5, zc + dz * (zb - za))), rc * 1.4, t * 1.2, segs=8, axis='z')
            K.finish()
        T.run('bay@' + a + '/core', core)
    if nr:
        def vanes():
            K = weapons.Kit(bm)
            if w.get('joints'):
                # Supply and return rails across the tips of the copper vanes.
                for z in (za + (zb - za) * .12, zb - (zb - za) * .12):
                    K.box(Vector(((xr + xb) / 2, y0 + D * .94, z)), xb - xr, D * .11, t, mat=sg.Material.hull)
            for i in range(nr):
                x = xr + (xb - xr) * (i + .5) / nr
                K.block(Vector((x, y0 + D * .55, (za + zb) / 2)), (-(xb - xr) / nr * .3, (xb - xr) / nr * .3, D * .42),
                        (-(xb - xr) / nr * .3 + (xb - xr) / nr * .25, (xb - xr) / nr * .3 + (xb - xr) / nr * .25, D * .42),
                        (zb - za) * .86, 1, 1.0, mat=paint.TRIM)
            K.finish()
        T.run('rad@' + a, vanes)
    if w.get('roof') and fore:   # copper radiator slats across the cage's back (the core open ahead of them)
        n = w['roof']; xm = xa + (xb - xa) * w.get('roof_len', .45)
        def slats():
            K = weapons.Kit(bm); px = (xm - xa) / n
            for i in range(n): K.box(Vector((xa + px * (i + .5), y0 + D / 2, zb + t * 1.1)), px * .8, D * .94, t * .9, mat=paint.TRIM)
            K.finish()
        T.run('rad@' + a, slats)
    elif w.get('roof'):      # copper radiator plates over the cage: two rows across, `roof` panels along
        n = w['roof']; xm = xa + (xb - xa) * w.get('roof_from', .38)
        def roof():
            K = weapons.Kit(bm); px = (xb - xm) / n; py = D / 2
            for i in range(n):
                for j in range(2):
                    K.box(Vector((xm + px * (i + .5), y0 + py * (j + .5) + t * .3, zb + t * 1.1)), px * .86, py * .8, t * .9, mat=paint.TRIM)
            K.box(Vector(((xm + xb) / 2, y0 + D / 2, zb + t * .6)), xb - xm + t, t * .9, t * .6)        # the middle rail under them
            K.finish()
        T.run('rad@' + a, roof)
    if w.get('pod'): _rad_pod(bm, face, w['pod'], T, a, U, hang=(y0 + D * .5, za - lh))

def _rad_pod(bm, face, w, T, a, U, hang=None):
    """Corsair fighters' port pod (add_bay "pod"): an eight-sided drum (part 'bay@<a>': titanium, like the cage), its
    front tapered round an intake, a glowing core in a collar at its back ('bay@<a>/core'). Alone (no cage) it stands on
    two struts from the side face, `fins` copper rings round its back half (part 'rad@<a>'). Under a cage (hang = the
    cage's (y, bottom), design_system type2_corsair_fighter: the pipe pod under the port truss) it hangs from the cage
    on two struts, its intake glows (glow_disc in a dark ring), `pipes` copper pipes run along its upper outboard side
    ('rad@<a>') under two clamp bands. length, radius, out (gap from the hull side) in hull sizes U; shift_x: share of
    the face length (+ = forward); z: share of the face height; drop: the gap under the cage in radii (0: no struts,
    the pod against the cage's ledge); cowl (hung): the front flares to cowl x the radius round a deep dark intake
    with the glow at its bottom, copper sleeves instead of clamp bands, no core ring at the back, the drum painted hull
    (part 'bay@<a>/pod')."""
    c = face.calc_center_bounds(); xs = [v.co.x for v in face.verts]; zs = [v.co.z for v in face.verts]
    fx, fh = max(xs) - min(xs), max(zs) - min(zs)
    L = w.get('length', 1.2) * U; r = w.get('radius', .16) * U; nf = w.get('fins', 4)
    yp = c.y + w.get('out', .12) * U + r; xp = c.x + w.get('shift_x', 0) * fx; zp = c.z + w.get('z', 0) * fh
    if hang: yp = hang[0] + w.get('out', 0) * U; zp = hang[1] - r * (1 + w.get('drop', .25))
    cowl = w.get('cowl')                             # hung under the fighter's cage: a flared cowl round a deep intake
    def body():
        K = weapons.Kit(bm)
        if hang:
            if w.get('drop', .25) > 0:
                for t in (-.25, .2): K.box(Vector((xp + t * L, yp, (zp + hang[1]) / 2)), L * .12, r * .6, hang[1] - zp, mat=sg.Material.hull)
        else:
            y0, y1 = c.y - .05 * U, yp - r * .8
            for t in (-.25, .2): K.box(Vector((xp + t * L, (y0 + y1) / 2, zp)), L * .14, y1 - y0, r * .7, mat=sg.Material.hull)
        K.tube(Vector((xp, yp, zp)), r, L, segs=8, mat=sg.Material.hull)                                   # the drum
        K.tube(Vector((xp + L / 2 + r * .25, yp, zp)), r, r * .5, r2=r * (cowl or .7), segs=8, mat=sg.Material.hull)  # front
        if hang and cowl:
            K.tube(Vector((xp + L / 2 + r * .68, yp, zp)), r * cowl * .85, r * .36, segs=8, caps=False)    # dark intake mouth, open
            K.tube(Vector((xp + L / 2 + r * .52, yp, zp)), r * .62, r * .02, segs=8, mat=sg.Material.glow_disc)   # the glow at its bottom
        elif hang:
            K.tube(Vector((xp + L / 2 + r * .6, yp, zp)), r * .72, r * .2, segs=8, caps=False)             # dark intake ring, open
            K.tube(Vector((xp + L / 2 + r * .52, yp, zp)), r * .5, r * .02, segs=8, mat=sg.Material.glow_disc)   # the glow sunk in it
            for t in (-.3, .12): K.tube(Vector((xp + t * L, yp, zp)), r * 1.32, L * .05, segs=8)           # clamp bands
        else:
            K.tube(Vector((xp + L / 2 + r * .52, yp, zp)), r * .55, r * .05, segs=8)                      # dark intake
        K.finish()
    T.run('bay@' + a + ('/pod' if hang and cowl else ''), body)
    def fins():
        K = weapons.Kit(bm)
        for i in range(nf): K.tube(Vector((xp + L * (.05 - .42 * i / max(nf - 1, 1)), yp, zp)), r * 1.45, L * .035, segs=8, mat=paint.TRIM)
        K.finish()
    if nf: T.run('rad@' + a, fins)
    if hang and w.get('pipes'):
        n = w['pipes']
        def pipes():
            K = weapons.Kit(bm)
            for i in range(n):
                ang = math.radians(15 + 75 * i / max(n - 1, 1))                                            # outboard, up
                K.tube(Vector((xp - L * .06, yp + math.cos(ang) * r * 1.08, zp + math.sin(ang) * r * 1.08)), r * .17, L * .8, segs=6, mat=paint.TRIM)
            if cowl:                                                                                       # copper sleeves
                for t in (-.3, .12): K.tube(Vector((xp + t * L, yp, zp)), r * 1.3, L * .1, segs=8, mat=paint.TRIM)
            K.finish()
        T.run('rad@' + a, pipes)
    def core():
        K = weapons.Kit(bm)
        K.tube(Vector((xp - L / 2 - r * .1, yp, zp)), r * .85, r * .2, segs=8, mat=sg.Material.hull)       # rear collar
        K.tube(Vector((xp - L / 2 - r * .22, yp, zp)), r * .62, r * .05, segs=8, mat=sg.Material.glow_disc)  # the core's glow
        K.finish()
    if not (hang and cowl): T.run('bay@' + a + '/core', core)

def one_sided(bm, T, asym, sockets, turrets):
    """After the mirror: a corsair's boom stays to starboard (-y), its bay to port (+y). Both were built on +y and
    mirrored; the boom's +y copy and the bay's -y copy go, and the boom's sockets and turrets move to its -y copy (they
    were recorded on +y; a socket off the centre line on -y is not mirrored again: arcs.weapons_of)."""
    boom = lambda n: n.startswith('bom@') or (n.startswith(('tur@', 'drl@', 'lgt@')) and '/boom' in n)
    bay = lambda n: n.startswith(('bay@', 'rad@')) or n == 'lgt@nav/bay'      # (part-carried nav lamps: add_lights)
    gone = [f for f in bm.faces if (boom(T.names[f[T.layer]]) and f.calc_center_bounds().y > 0)
            or (bay(T.names[f[T.layer]]) and f.calc_center_bounds().y < 0)]
    bmesh.ops.delete(bm, geom=gone, context='FACES')
    flip = lambda v: Vector((v.x, -v.y, v.z))
    for socks, turs in asym['boom']:
        for i in socks:
            x = sockets[i]; sockets[i] = (x[0], flip(x[1]), flip(x[2])) + tuple(x[3:])
        for i in turs:
            t = turrets[i]; t['yaw'], t['pitch'] = flip(t['yaw']), flip(t['pitch'])
            k, base, r, z, w = t['args']; t['args'] = (k, flip(base), r, z, w)
