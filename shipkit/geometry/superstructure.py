"""Wings, nacelles, bridges, sensors, belts, flight decks and canopies."""
import math
import bpy  # Blender registers bmesh and mathutils on import
import bmesh
from mathutils import Matrix, Vector
import spaceship_generator as sg
import paint
import weapons
from .blueprint import LOOKS
from .engines import add_engine
from .hull import add_plates
from .mesh import split_face, transform, walls
from .streams import use


# ---- wings and fins (grammar extension test) ----------------------------------

def add_wing(bm, face, w, up):
    """Thin swept wing (or fin when up=True) grown out of a hull face.
    w: span, sweep (back along -x, in hull lengths of the root face), chord [root, tip] as a share of the
    root face's x size, thick (share of the root face height), lift (tip rise), sections (list of span shares).
    cant_deg sets the actual forward angle independent of the hull taper. Twin arms have an open slot."""
    c = face.calc_center_bounds(); xs = [v.co.x for v in face.verts]; fx = max(xs) - min(xs)
    hz = (lambda f: [v.co.y for v in f.verts]) if up else (lambda f: [v.co.z for v in f.verts])
    hs = hz(face); fh = max(hs) - min(hs)
    root = sg.extrude_face(bm, face, 0.02)
    cr, ct = w.get('chord', [.9, .35]); th = w.get('thick', .18)
    if up: transform(bm, root.verts, root.calc_center_bounds(), sx=cr, sy=th)
    else:  transform(bm, root.verts, root.calc_center_bounds(), sx=cr, sz=th)
    secs = w.get('sections', [1.0]); prev = 0; f = root
    for k, share in enumerate(secs):
        d = (share - prev) * w['span']; prev = share
        f = sg.extrude_face(bm, f, d)
        t = share; chord = cr + (ct - cr) * t
        sx = chord / (cr + (ct - cr) * (secs[k - 1] if k else 0))
        move = [-w.get('sweep', .6) * fx * (d / w['span']) if w['span'] else 0, 0, 0]
        if 'cant_deg' in w and not up:
            tip = f.calc_center_bounds()
            move[0] = c.x + abs(tip.y - c.y) * math.tan(math.radians(w['cant_deg'])) - tip.x
        if not up: move[2] = w.get('lift', 0) * d
        transform(bm, f.verts, f.calc_center_bounds(), sx=sx, sy=.85 if up else 1, sz=1 if up else .85, move=move)
    if w.get('twin') and not up:
        # Keep a continuous root and tip for the pod. Bridge the openings through the arm.
        skins = [g for g in walls(f) if abs(g.normal.z) > .8]
        if len(skins) == 2:
            bmesh.ops.inset_individual(bm, faces=skins, thickness=fx * min(cr, ct) * .26, depth=0)
            # Shorten the slot along the two swept rails. Keep the rail
            # widths and the outside edge carrying the weapon unchanged.
            for skin in skins:
                rails = sorted(skin.edges, key=lambda e: abs(e.verts[0].co.y - e.verts[1].co.y))[-2:]
                for e in rails:
                    root_v, tip_v = sorted(e.verts, key=lambda v: abs(v.co.y))
                    span = tip_v.co - root_v.co
                    root_v.co += span * .10
                    tip_v.co -= span * .08
            edges = [e for g in skins for e in g.edges]
            bmesh.ops.delete(bm, geom=skins, context='FACES_ONLY')
            for g in bmesh.ops.bridge_loops(bm, edges=edges)['faces']:
                g.material_index = sg.Material.hull_dark
    return f

def _seat_pylon(rings, root, n, pod, radius):
    """Blend the swept wingtip into the flat inner wall of an octagonal pod.
    Keep the original pod centre and the flare at each end of the neck."""
    seat_y = pod.y - math.copysign(.90 * radius, n.y)
    span = rings[-1][0].y - root.y
    # The octagon's flat ends at radius * tan(pi / 8). Limit the
    # whole profile together so a thick wing still has a flared foot.
    half_height = max(abs(v.co.z - centre.z) for centre, verts in rings for v in verts)
    z_scale = min(1.65, .40 * radius / max(half_height, 1e-6))
    for centre, verts in rings:
        t = (centre.y - root.y) / span
        for v in verts:
            dx = (v.co.x - centre.x) * 1.32
            dz = (v.co.z - centre.z) * z_scale
            # The root follows the wing plane. All four outer corners
            # penetrate the same flat by a tenth of the pod radius.
            y = (root.y - dx * n.x / n.y) * (1 - t) + seat_y * t
            v.co = (centre.x + dx, y, centre.z + dz)

def add_nacelle(bm, face, w, sd, key):
    """Engine pod on a short pylon: a box along x with a tapered front and an exhaust at the rear.
    plates: true covers its long faces with armour plating (add_plates). Faction pods (design_system/):
      sides: 8 makes the pod an eight-sided prism (sovereign: a rounder cowl);
      intake: 'halo' (sovereign halo ring pod) opens the front as a ring intake instead of tapering it: a gold rim
        (trim), a glowing ring (glow_disc) and a sunk dark core;
      louver: n (vanguard quad louver pod): radiator slots cut across the rear two thirds of its long faces;
      nozzles: 1, k across, or [k, rows] (vanguard: [2, 2], a quad cluster); nozzle: the style (NOZZLES)."""
    n = face.normal.copy(); root = face.calc_center_bounds()
    f = sg.extrude_face(bm, face, 0.02)
    transform(bm, f.verts, f.calc_center_bounds(), sx=w.get('pylon_chord', .5), sz=.35) if abs(n.y) > .5 else \
        transform(bm, f.verts, f.calc_center_bounds(), sx=w.get('pylon_chord', .5), sy=.35)
    length = w.get('pylon', .3) + w.get('engine_gap', 0)
    wing_pod = w.get('at') == 'wingtip' and w.get('sides') == 8 and abs(n.y) > .5
    # Record the rings before reshaping them so the pod and exhaust
    # still follow the original extrusion path, even on swept wings.
    rings = [(f.calc_center_bounds(), list(f.verts))] if wing_pod else []
    stages = ((.16, .8), (.68, 1), (.16, 1.25)) if length > .05 else ((1, 1),)
    for share, scale in stages:
        f = sg.extrude_face(bm, f, share * length)
        if scale != 1:
            sg.scale_face(bm, f, scale, scale, scale)
            for g in walls(f): g.material_index = sg.Material.hull_dark
        if wing_pod:
            rings.append((f.calc_center_bounds(), list(f.verts)))
    r = w.get('radius', .35); L = w.get('length', 2.0)
    c = f.calc_center_bounds() + n * r + Vector((w.get('shift_x', 0), 0, 0))
    if wing_pod:
        _seat_pylon(rings, root, n, c, r)
    else:
        for v in f.verts: v.co += n * (.06 * r)
    if w.get('sides', 4) == 4:
        res = bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(c) @ Matrix.Diagonal((L, 2 * r, 2 * r, 1)))
    else:                                     # a prism along x, flat on top and bottom
        m = w['sides']; rr = r / math.cos(math.pi / m)
        res = bmesh.ops.create_cone(bm, cap_ends=True, segments=m, radius1=rr, radius2=rr, depth=L,
                                    matrix=Matrix.Translation(c) @ Matrix.Rotation(math.pi / 2, 4, 'Y') @ Matrix.Rotation(math.pi / m, 4, 'Z'))
    vs = set(res['verts']); box = [g for g in bm.faces if set(g.verts) <= vs]
    front = max(box, key=lambda g: g.normal.x); rear = min(box, key=lambda g: g.normal.x)
    sides = sorted([g for g in box if abs(g.normal.x) < .5], key=lambda g: (round(g.normal.y, 3), round(g.normal.z, 3)))
    if w.get('intake') == 'halo':             # ring intake: gold rim, glowing ring, dark core
        front = sg.extrude_face(bm, front, L * .04); transform(bm, front.verts, front.calc_center_bounds(), sy=1.04, sz=1.04)
        for t, d, mat in ((.1, 0, paint.TRIM), (.1, -.04, sg.Material.glow_disc), (.06, -.25, sg.Material.hull_dark)):
            ring = bmesh.ops.inset_individual(bm, faces=[front], thickness=r * t, depth=r * d, use_even_offset=True)['faces']
            for g in ring: g.material_index = mat
        front.material_index = sg.Material.hull_dark
    else:
        for k, t in enumerate(w.get('front_taper', [.8, .5])):
            front = sg.extrude_face(bm, front, L * .15); transform(bm, front.verts, front.calc_center_bounds(), sy=t, sz=t)
    if w.get('joints'):
        # Two shoulders on either side of a recessed exhaust collar. Keep the nozzle plane fixed.
        for share, scale, mat in ((.014, .96, sg.Material.hull_dark), (.016, 1, sg.Material.hull_dark),
                                  (.020, 1.1 / .96, paint.TRIM if w.get('intake') == 'halo' else sg.Material.hull)):
            rear = sg.extrude_face(bm, rear, L * share)
            transform(bm, rear.verts, rear.calc_center_bounds(), sy=scale, sz=scale)
            for g in walls(rear): g.material_index = mat
    else:
        rear = sg.extrude_face(bm, rear, L * .05); transform(bm, rear.verts, rear.calc_center_bounds(), sy=1.1, sz=1.1)
    use(sd, 'shape.' + key); add_engine(bm, rear, w.get('nozzles', 1), w.get('nozzle', 'bell'))
    if w.get('louver'):                       # radiator slots across the rear two thirds of the long faces
        k = w['louver']; x0 = c.x - L / 2; cuts = [x0 + L * (.3 + .62 * i / (2 * k)) for i in range(2 * k + 1)]
        def pod(g):                           # the pod's long faces (cut all round at once: the cut points are shared)
            q = g.calc_center_bounds()
            return abs(g.normal.x) < .5 and x0 - 1e-6 <= q.x <= x0 + L + 1e-6 and abs(q.y - c.y) <= r * 1.001 and abs(q.z - c.z) <= r * 1.001
        region = sides
        for xc in cuts:
            geom = list(dict.fromkeys(v for g in region for v in g.verts)) + list(dict.fromkeys(e for g in region for e in g.edges)) + region
            res = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=Vector((xc, 0, 0)), plane_no=Vector((1, 0, 0)))
            region = [g for g in dict.fromkeys(g for g in res['geom'] if isinstance(g, bmesh.types.BMFace)) if g.is_valid and pod(g)]
        for g in region:
            j = sum(g.calc_center_bounds().x > xc for xc in cuts)   # strip number: cuts behind it
            if j % 2 == 0 and 0 < j < len(cuts):                    # every other strip between the first and last cut
                for e in bmesh.ops.inset_individual(bm, faces=[g], thickness=r * .05, depth=-r * .06, use_even_offset=True)['faces']:
                    e.material_index = sg.Material.hull_dark
                g.material_index = sg.Material.hull_dark
    elif w.get('plates'):                     # armour plating on the pod's four long faces (battleships)
        use(sd, 'plates.' + key)
        for g in sides: add_plates(bm, g, w.get('machinery', LOOKS[None]['machinery']))
    return front

def add_bridge(bm, face, w, U=1.0):
    """Command tower or superstructure: stepped blocks rising from a top face, a lit window band, a flat roof.
    foot: [x, y] share of the face; shift_x: share of the face length (+ = forward).
    tiers: [h, shrink] or [h, sx, sy, back, ledge]: each tier a block whose top is sx, sy of its foot (sloped walls), set
    back by `back` face lengths; ledge leaves a flat step round the next tier: a share, or [x share, y share, shift] (shift
    in face lengths, + = forward).
    band: the window band's height; wings: the band flares out sideways this much (bridge wings); roof: [overhang
    height, top height]; mast: [height, width share of the roof] of a mast on the roof.
    visor: the band is dark glass (canopy material: corsair and sovereign visor bridges) instead of lit windows;
    trim: the roof's overhang rim is trim metal (sovereign gold).
    Heights are build units, or hull sizes U with "unit": "hull" (U: mean of the bare hull's height and width, so a
    superstructure is sized to its ship, flat wide hulls included)."""
    c = face.calc_center_bounds(); xs = [v.co.x for v in face.verts]; ys = [v.co.y for v in face.verts]
    fx, fy = max(xs) - min(xs), max(ys) - min(ys); k = U if w.get('unit') == 'hull' else 1.0
    f = sg.extrude_face(bm, face, 0.0)
    transform(bm, f.verts, c, sx=w.get('foot', [.45, .5])[0], sy=w.get('foot', [.45, .5])[1],
        move=(w.get('shift_x', -.15) * fx, 0, 0))
    for t in w.get('tiers', [[.35, .8], [.3, .75]]):
        h, sx, sy, back, ledge = (list(t) + [None] * 3)[:5] if len(t) > 2 else (t[0], t[1], t[1], 0, None)
        f = sg.extrude_face(bm, f, h * k); transform(bm, f.verts, f.calc_center_bounds(), sx=sx, sy=sy, move=(-(back or 0) * fx, 0, 0))
        if ledge:
            lx, ly, ls = (list(ledge) + [0])[:3] if isinstance(ledge, list) else (ledge, ledge, 0)
            f = sg.extrude_face(bm, f, 0.0); transform(bm, f.verts, f.calc_center_bounds(), sx=lx, sy=ly, move=(ls * fx, 0, 0))
    wings = w.get('wings')
    if wings: f = sg.extrude_face(bm, f, .03 * k); transform(bm, f.verts, f.calc_center_bounds(), sy=wings)   # flares out under the band
    f = sg.extrude_face(bm, f, w.get('band', .12) * k)   # the window band: its walls lit, its top (under the roof) hull
    for g in walls(f): g.material_index = CANOPY if w.get('visor') else sg.Material.hull_lights   # a visor: dark glass
    over, top = w.get('roof', [.04, .05])
    f = sg.extrude_face(bm, f, over * k); transform(bm, f.verts, f.calc_center_bounds(), sx=1.15, sy=1.15)
    if w.get('trim'):                                    # a gold (trim) rim round the roof's overhang
        for g in walls(f): g.material_index = paint.TRIM
    f = sg.extrude_face(bm, f, top * k)
    if w.get('joints') and w.get('face') != 'bottom':
        # A recessed seam and a sloping equipment housing above the continuous window band.
        f = sg.extrude_face(bm, f, 0)
        transform(bm, f.verts, f.calc_center_bounds(), sx=.72, sy=.76)
        f = sg.extrude_face(bm, f, .015 * k)
        for g in walls(f): g.material_index = sg.Material.hull_dark
        f = sg.extrude_face(bm, f, .046 * k)
        transform(bm, f.verts, f.calc_center_bounds(), sx=.72, sy=.88)
    m = w.get('mast')
    if m:
        f = sg.extrude_face(bm, f, 0.0); transform(bm, f.verts, f.calc_center_bounds(), sx=m[1], sy=m[1])
        f = sg.extrude_face(bm, f, m[0] * k * .6); transform(bm, f.verts, f.calc_center_bounds(), sx=.6, sy=.6)
        f = sg.extrude_face(bm, f, m[0] * k * .4)
    return f

def add_sensor(bm, face, w, H):
    """Braced array, corsair lattice or sovereign optical sensor on a tapered mast."""
    kit = weapons.Kit(bm)
    c = face.calc_center_bounds()
    span, h = H * w['span'], H * w['height']
    def at(x, y, z): return c + Vector((x * H, y * span, z * h))
    # Sink the foot across a sloping foredeck. The bow edge must not hang above the deck.
    rise = abs(face.normal.x / face.normal.z) * .36 * H
    kit.block(at(0, 0, .1) - Vector((0, 0, rise / 2)), (-.36, .36, .32), (-.27, .27, .22),
              .24*h + rise, unit=H, mat=sg.Material.hull)
    kit.block(at(0, 0, .45), (-.21, .21, .18), (-.1, .1, .1), .5*h, unit=H)
    kit.tube(at(0, 0, .69), .21*H, .16*h, axis='z', mat=sg.Material.hull)
    array = w.get('array', 'regular')
    for side in (-1, 1):
        kit.beam(at(0, side*.1, .45), at(0, side*.34, .84), .052*H, mat=sg.Material.hull)
    if array == 'sovereign':
        # Gold-rimmed optical collector with a pair of swept lateral vanes.
        for side in (-1, 1):
            kit.beam(at(0, 0, .89), at(-.06, side*.5, 1.05), .15*H, mat=sg.Material.hull)
        kit.tube(at(0, 0, 1.08), .27*H, .23*H, segs=12, mat=sg.Material.hull)
        kit.tube(at(.13, 0, 1.08), .23*H, .06*H, segs=12, mat=paint.TRIM)
        kit.tube(at(.16, 0, 1.08), .17*H, .04*H, segs=12)
        kit.tube(at(.18, 0, 1.08), .105*H, .03*H, segs=12, mat=sg.Material.glow_disc)
        kit.finish()
        return
    if array == 'outlaw':
        for z in (.81, 1.24):
            kit.box(at(0, 0, z), .12*H, span, .07*H, mat=sg.Material.hull)
        for i in range(w['panels']):
            y = i / w['panels'] - .5
            kit.beam(at(0, y, .81), at(0, y + 1/w['panels'], 1.24), .06*H, mat=paint.TRIM)
        for side in (-1, 1):
            kit.tube(at(0, side*.47, 1.26), .038*H, 1.02*h, axis='z')
        kit.finish()
        return
    kit.box(at(0, 0, 1), .18*H, span, .48*h, mat=sg.Material.hull)
    for i in range(w['panels']):
        y = (i + .5) / w['panels'] - .5
        for z in (.89, 1.11):
            kit.box(at(0, y, z), .20*H, .87*span/w['panels'], .18*h)
    for side in (-1, 1):
        kit.box(at(0, side*.485, 1), .23*H, .045*span, .54*h, mat=sg.Material.hull)
        kit.tube(at(0, side*.485, 1.39), .018*H, .27*h, axis='z')
    kit.finish()


def add_belt(bm, face, w, U=1.0):
    """Armour belt: a raised plate on a hull side face with sloped top and bottom edges. cover: [length, height] share of
    the face; drop: the plate's middle below the face's middle (share of the face height); depth: how far it stands
    out (hull sizes U, see add_bridge); slope: share of the plate's height left on its outer face."""
    c = face.calc_center_bounds(); zs = [v.co.z for v in face.verts]
    fz = max(zs) - min(zs); sx, sz = w.get('cover', [.94, .6])
    f = sg.extrude_face(bm, face, 0.0)
    transform(bm, f.verts, c, sx=sx, sz=sz, move=(0, 0, -w.get('drop', 0) * fz))
    depth = w.get('depth', .08) * U
    if w.get('joints'):
        # A dark gasket behind each individual plate, keeping the original outer clearance.
        f = sg.extrude_face(bm, f, depth * .24)
        for g in walls(f): g.material_index = sg.Material.hull_dark
        f = sg.extrude_face(bm, f, depth * .16)
        transform(bm, f.verts, f.calc_center_bounds(), sx=.96, sz=.94)
        depth *= .60
    f = sg.extrude_face(bm, f, depth)
    transform(bm, f.verts, f.calc_center_bounds(), sx=w.get('taper', .97), sz=w.get('slope', .7))
    return f

def _bay(bm, f, axis, mouth, frame, depth, trim=False):
    """An open bay in flat face f: cut out the middle `mouth` share across axis, sink it `depth` behind a frame
    `frame` thick: dark walls, a lit back wall (hull_lights). trim: the frame gold (sovereign). Returns the back wall."""
    cs = [v.co[axis] for v in f.verts]; c = (min(cs) + max(cs)) / 2; m = (max(cs) - min(cs)) * mouth / 2
    mid = split_face(bm, f, axis, [c - m, c + m])[1] if mouth < 1 else f
    walls = bmesh.ops.inset_individual(bm, faces=[mid], thickness=frame, depth=0.0)['faces']
    if trim:
        for g in walls: g.material_index = paint.TRIM
    walls = bmesh.ops.inset_individual(bm, faces=[mid], thickness=frame * .05, depth=-depth)['faces']
    for g in walls: g.material_index = sg.Material.hull_dark
    zs = [v.co.z for v in mid.verts]; z0, z1 = min(zs), max(zs)
    lo, band, hi = split_face(bm, mid, 2, [z0 + (z1 - z0) * .2, z0 + (z1 - z0) * .6])
    lo.material_index = sg.Material.hull_dark; band.material_index = sg.Material.glow_disc
    hi.material_index = sg.Material.hull_lights
    return mid

def add_hangar(bm, face, w, U=1.0):
    """Hangar bays on a hull side: a low plate cut into `count` bays along x, each an open, lit pit (_bay).
    cover: [length, height] share of the face; plate: its thickness (hull sizes U); mouth: share of a bay's height
    left open; frame: share of a bay's height round the mouth; depth: how deep a bay goes (share of its height,
    at most .7 of the way to the centre line). Sovereign bays get gold frames (the design system's white-gold hangar
    slits)."""
    c = face.calc_center_bounds(); zs = [v.co.z for v in face.verts]; sx, sz = w.get('cover', [.9, .72])
    f = sg.extrude_face(bm, face, 0.0); transform(bm, f.verts, c, sx=sx, sz=sz)
    f = sg.extrude_face(bm, f, w.get('plate', .02) * U); transform(bm, f.verts, f.calc_center_bounds(), sx=w.get('taper', .98), sz=.94)
    xs = [v.co.x for v in f.verts]; x0, x1 = min(xs), max(xs); k = w.get('count', 2)
    h = (max(zs) - min(zs)) * sz * .94; d = min(h * w.get('depth', .7), .7 * abs(f.calc_center_bounds().y))
    rows = w.get('rows', 1)
    z0 = min(v.co.z for v in f.verts)
    # Adjacent columns share the row cut. Reuse its vertex before insetting either opening.
    cols = split_face(bm, f, 0, [x0 + (x1 - x0) * i / k for i in range(1, k)])
    slits = [slit for p in cols for slit in split_face(bm, p, 2, [z0 + h * i / rows for i in range(1, rows)], dist=1e-5)]
    for slit in slits:
        _bay(bm, slit, 2, w.get('mouth', 1.0), h / rows * w.get('frame', .12), d / rows, w.get('look') == 'sovereign')
    return f

def add_deck(bm, face, w, U=1.0):
    """Flight deck on a top face: a low plate with sloped edges, a sunk runway down its middle with lit markers along
    both edges, and at its back a hangar block whose front is an open, lit bay (_bay) the runway leads into.
    cover: [length, width] share of the face; height: plate height (U); slope: share of the plate's width left on
    its top; runway: share of the top's width; lights: markers per edge; hangar: [length share, height (U), mouth
    width share]."""
    c = face.calc_center_bounds(); xs = [v.co.x for v in face.verts]; fx = max(xs) - min(xs)
    L, W = w.get('cover', [.95, .8])
    f = sg.extrude_face(bm, face, 0.0); transform(bm, f.verts, c, sx=L, sy=W, move=(w.get('shift_x', 0) * fx, 0, 0))
    f = sg.extrude_face(bm, f, w.get('height', .05) * U)
    transform(bm, f.verts, f.calc_center_bounds(), sx=w.get('taper', .97), sy=w.get('slope', .88))
    xs = [v.co.x for v in f.verts]; x0, x1 = min(xs), max(xs); hl, hh, hw = w.get('hangar', [.3, .12, .6])
    back, run = split_face(bm, f, 0, [x0 + (x1 - x0) * hl])
    ys = [v.co.y for v in run.verts]; xs = [v.co.x for v in run.verts]
    cy = (min(ys) + max(ys)) / 2; rw = (max(ys) - min(ys)) * w.get('runway', .4); rx0, rx1 = min(xs), max(xs)
    # Leave room for the outer edge of each lamp even at the narrow end of a tapered deck.
    normal = run.normal.copy(); plane = run.verts[0].co.dot(normal)
    rw = min(rw, min(abs(y - cy) for y in ys) / .74)
    tilt = Vector((0, 0, 1)).rotation_difference(normal).to_matrix().to_4x4()
    strip = split_face(bm, run, 1, [cy - rw / 2, cy + rw / 2])[1]
    bmesh.ops.inset_individual(bm, faces=[strip], thickness=rw * .05, depth=-rw * .04); strip.material_index = sg.Material.hull_dark
    nl = w.get("lights", 7); s = rw * .1; lx = (rx1 - rx0) / nl * .5
    for side in (-1, 1):                           # markers: short glowing dashes either side of the runway
        for i in range(nl):
            o = Vector((rx0 + (rx1 - rx0) * (i + .5) / nl, cy + side * (rw / 2 + s * 1.5), 0))
            o.z = (plane - normal.dot(o)) / normal.z
            res = bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(o + normal * (s * .20)) @ tilt @ Matrix.Diagonal((lx, s, s * .5, 1)))
            for g in {g for v in res['verts'] for g in v.link_faces}: g.material_index = sg.Material.glow_disc
    blk = sg.extrude_face(bm, back, hh * U)          # (its list argument gets the top alone, not the walls)
    mouth = max((g for e in blk.edges for g in e.link_faces if g is not blk), key=lambda g: g.normal.x)
    bl = (x1 - x0) * hl
    _bay(bm, mouth, 1, hw, hh * U * .14, bl * .8, w.get('look') == 'sovereign')
    return blk

CANOPY = len(sg.Material)            # material index of cockpit glass (paint.materials adds it after the generator's five)

def add_canopy(bm, face, w):
    """Cockpit: a low sill on a top face, then glass rising in two steps, each narrower and set back, so the front
    reads as a sloped windscreen. foot: [length, width] share of the face; height: share of the face width; tiers:
    [[height share, length scale, width scale, set back], ...]; frame: each pane inset by this share of the face width,
    the ring hull (a metal frame round dark panes, the corsair fighter's canopy)."""
    c = face.calc_center_bounds(); xs = [v.co.x for v in face.verts]; ys = [v.co.y for v in face.verts]
    fx, fy = max(xs) - min(xs), max(ys) - min(ys); L, W = w.get('foot', [.55, .5]); h = w.get('height', .35) * fy
    # A long visor can overhang F0. Expanding its footprint on the deck
    # folds the end faces back over the hull. Keep the seat inside F0
    # and flare the raised sill to the original glass size and position.
    shift = w.get('shift_x', .1)
    overhang = L + 2 * abs(shift) >= 1
    before = set(bm.faces)
    f = sg.extrude_face(bm, face, 0.0)
    if overhang:
        transform(bm, f.verts, c, sx=.90, sy=W)
    else:
        transform(bm, f.verts, c, sx=L, sy=W, move=(shift * fx, 0, 0))
    f = sg.extrude_face(bm, f, w.get('sill', .04) * fy)
    if overhang:
        transform(bm, f.verts, f.calc_center_bounds(), sx=L / .90, move=(shift * fx, 0, 0))
    for up, sx, sy, back in w.get('tiers', ((.6, .8, .85, .08), (.4, .55, .6, .12))):
        f = sg.extrude_face(bm, f, h * up)
        for g in [f] + walls(f): g.material_index = CANOPY        # glass: the tier's sides and top
        transform(bm, f.verts, f.calc_center_bounds(), sx=sx, sy=sy, move=(-back * fx * L, 0, 0))
    if w.get('frame'):       # framed panes (design_system corsair concepts): each pane inset, its ring hull metal
        glass = [g for g in bm.faces if g.material_index == CANOPY and g not in before]   # mesh order
        t = w['frame'] * fy
        ring = bmesh.ops.inset_individual(bm, faces=glass, thickness=t, depth=-t * .3, use_even_offset=True)['faces']
        for g in ring: g.material_index = sg.Material.hull
    return f
