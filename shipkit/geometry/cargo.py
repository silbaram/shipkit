"""Cargo containers, holds, collars and ore hoppers."""
import math
import bpy  # Blender registers bmesh and mathutils on import
import bmesh
from mathutils import Matrix, Vector
import spaceship_generator as sg
import paint
from .mesh import revolve, split_face, transform
from .streams import stream


def add_cargo(bm, face, w, T, a):
    """Cargo rack: a flat plate on a hull face holding a grid of containers (boxes) or a row of tanks (tubes along x).
    cover: [length, across] share of the face; rack: plate thickness (share of a cell); rows: containers across the
    face; ratio: a container's length / its across size; gap: share of a cell left between containers; depth: how far
    a container stands out (share of its across size); shape: 'box', 'tank' or a sealed 'cowl'.
    Each container is tagged as its own part ('cgo@<face>#<n>'), so paint gives it its own colour."""
    n = face.normal.copy(); top = abs(n.z) > .5
    c = face.calc_center_bounds(); k = 2 if not top else 1                      # across axis: z on a side, y on a top
    xs = [v.co.x for v in face.verts]; cs = [v.co[k] for v in face.verts]
    sx, sa = w.get('cover', [.92, .86]); Lx = (max(xs) - min(xs)) * sx; A = (max(cs) - min(cs)) * sa
    rows = w.get('rows', 2); cell = A / rows; g = cell * w.get('gap', .08); cw = cell - g
    shape = w.get('shape', 'box'); rack_depth = cell * w.get('rack', .12)
    def rack():
        f = sg.extrude_face(bm, face, 0.0)
        transform(bm, f.verts, c, sx=sx, **({'sy': sa} if top else {'sz': sa}))
        f = sg.extrude_face(bm, f, rack_depth * (.4 if shape == 'cowl' else 1))
        for e in f.edges:
            for g2 in e.link_faces:
                if g2 is not f: g2.material_index = sg.Material.hull_dark
        return f
    f = T.run('cgo@' + a, rack); base = f.calc_center_bounds()
    depth = cw * w.get('depth', 1.0)
    if shape == 'cowl':
        # One smooth pressure vessel per rack, with a dark joint and a narrow gold collar.
        def cowl():
            M = sg.Material
            # Use the outer part of the existing rack for a tapered
            # ceramic saddle. Keep both the dark joint and the pod axis.
            seat = sg.extrude_face(bm, f, rack_depth * .6)
            base = seat.calc_center_bounds()
            transform(bm, seat.verts, base, sx=.92, **({'sy': .90} if top else {'sz': .90}))
            centre = base + n * (cw * .38)
            end = w.get('end', .22)
            rings = [(-.5, .52), (-.42, .92), (-.36, 1), (-.33, 1), (end, 1), (.39, .82), (.5, .38)]
            prof = [(base.x + Lx * x, cw * t / 2) for x, t in rings]
            revolve(bm, prof, centre.z, 12, [M.hull_dark, M.hull, paint.TRIM, M.hull, M.hull, M.hull],
                     yc=centre.y)
            return seat
        return T.run(f'cgo@{a}#cowl', cowl)
    if shape == 'tank': cols = max(1, round(Lx / (cw * w.get('ratio', 4.0)))); ln = (Lx - (cols - 1) * g) / cols
    else:
        cols = max(1, int((Lx + g) // (cw * w.get('ratio', 2.4) + g))); ln = (Lx - (cols - 1) * g) / cols
    ax = Vector((0, 1, 0)) if top else Vector((0, 0, 1))
    i = 0
    for col in range(cols):
        for row in range(rows):
            x = base.x - Lx / 2 + ln / 2 + col * (ln + g)
            o = base.copy(); o.x = x; o += ax * (-A / 2 + cell / 2 + row * cell) + n * (depth / 2)
            def one(o=o):
                if shape == 'tank':
                    r = min(cw, depth) / 2
                    # The top rack meets the flat of a ten-sided tank, the side rack its vertex.
                    seat = o - n * (depth / 2 - r * (.94 if top else .99))
                    m = Matrix.Translation(seat) @ Matrix.Rotation(math.pi / 2, 4, 'Y')
                    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=r, radius2=r, depth=ln * .86, matrix=m)
                    vs = set(res['verts'])
                    for e in [f2 for f2 in bm.faces if set(f2.verts) <= vs and abs(f2.normal.x) > .9]:
                        e2 = sg.extrude_face(bm, e, ln * .07); transform(bm, e2.verts, e2.calc_center_bounds(), sy=.6, sz=.6)
                    return
                size = (ln, cw if top else depth, depth if top else cw)
                res = bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(o) @ Matrix.Diagonal((*size, 1)))
                vs = set(res['verts'])
                ends = [f2 for f2 in bm.faces if set(f2.verts) <= vs and abs(f2.normal.x) > .9]
                bmesh.ops.inset_individual(bm, faces=ends, thickness=min(cw, depth) * .1, depth=-min(cw, depth) * .04)
                for f2 in ends: f2.material_index = sg.Material.hull_dark
            T.run(f'cgo@{a}#{"tank" if shape == "tank" else ""}{i}', one); i += 1
    return f

HOLDS = ('ring', 'sphere')                    # cargo shapes built round a whole spine segment (add_hold)

def _box(bm, o, size):
    """A box (o: centre, size: x, y, z) -> its faces, in creation order."""
    res = bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(o) @ Matrix.Diagonal((*size, 1)))
    vs = set(res['verts']); return [f for f in bm.faces if set(f.verts) <= vs]

def _tube(bm, o, r, length, sides, spin=0.0):
    """A closed tube along x (o: centre), turned `spin` about x -> its faces, its two end caps last."""
    m = Matrix.Translation(o) @ Matrix.Rotation(spin, 4, 'X') @ Matrix.Rotation(math.pi / 2, 4, 'Y')
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=sides, radius1=r, radius2=r, depth=length, matrix=m)
    vs = set(res['verts']); fs = [f for f in bm.faces if set(f.verts) <= vs]
    return sorted(fs, key=lambda f: abs(f.normal.x) > .9)

def add_hold(bm, face, w, T, a):
    """Cargo round a spine segment (part kind 'cargo', freighter holds): the load, not the hull, makes the hold's
    shape. The segment (found by its part name; a = its biggest +y side face) is the spine it hangs on; its faces get
    nothing else. Built on the +y half (the ship is mirrored); what crosses y = 0 is built whole.
    shape 'ring': `count` vessels round the spine, just clear of it and of each other (gap), `sides` round (12: tanks,
      6: hexagonal pods, a flat side out), `ratio` = a vessel's length / its diameter (0: one as long as the hold),
      ends stepped in (`ends`: [[length, scale], ...], length in radii: domes or flat caps); clamp collars round the
      bundle (_collar: flats lying on the vessels' outsides, 8 or more sides, so the bundle reads round) near
      the hold's ends, over the joints between vessels (as wide as the gap between their straight parts) and along a
      long vessel about every 6 radii; the end collars get spokes into the spine through the gaps between vessels.
    shape 'sphere': spheres threaded on the spine (`radius` x the spine's height, as many along the hold as fit), each
      with a band round it across x and a collar where the spine goes in.
    cover: share of the segment's length; ring: clamp collar [width, thickness] in spine heights (0 = none).
    Vessels are parts 'cgo@<a>#pod<n>' (one colour per ship, paint.TANKS), rings, bands and collars 'cgo@<a>' (gunmetal)."""
    seg = a.split('.')[0]
    vs = list(dict.fromkeys(v for f in bm.faces if T.names[f[T.layer]] == seg for v in f.verts))
    xs = [v.co.x for v in vs]; zs = [v.co.z for v in vs]
    x0, x1, z0, z1 = min(xs), max(xs), min(zs), max(zs); hw = max(abs(v.co.y) for v in vs); Hs = z1 - z0; zc = (z0 + z1) / 2
    L = (x1 - x0) * w.get('cover', .94); xa = (x0 + x1) / 2 - L / 2
    rw, rt = (k * Hs for k in (w.get('ring', [.2, .065]) or [0, 0])); s = math.hypot(hw, Hs / 2) * 1.02   # the spine's corner
    i = 0; metal = []; collars = []                    # (centre, r, length, sides) tubes; (x, width, spokes) collars
    if w.get('shape') == 'sphere':
        r = w.get('radius', 1.4) * Hs; n = max(1, int(L / (2 * r) + .6)); r = min(r, L / n / 2 * .96)   # fill the hold
        for j in range(n):
            cx = xa + (j + .5) * L / n
            def one(cx=cx):
                bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=r, matrix=Matrix.Translation((cx, 0, zc)))
            T.run(f'cgo@{a}#pod{i}', one); i += 1
            metal.append((Vector((cx, 0, zc)), r * 1.03, r * .14, 16))                       # band
            dx = math.sqrt(max(r * r - s * s, 0))
            for e in (-1, 1): metal.append((Vector((cx + e * dx, 0, zc)), s * 1.15, r * .16, 8))   # collars
    else:
        k = w.get('count', 6); sides = w.get('sides', 12); g = w.get('gap', .07); sn = math.sin(math.pi / k)
        tr = s * sn / (1 + g - sn); R0 = s + tr; ends = w.get('ends', [[.275, .82], [.225, .55]]); cap = tr * sum(d for d, _ in ends)
        ratio = w.get('ratio', 0); n = max(1, round(L / (2 * tr * ratio))) if ratio else 1; gx = tr * g * 2
        ln = (L - (n - 1) * gx) / n
        at = [math.pi / k + 2 * math.pi * j / k for j in range(k)]
        for t in at:
            y, z = R0 * math.sin(t), zc + R0 * math.cos(t)
            if y < 0: continue
            for j in range(n):
                cx = xa + j * (ln + gx) + ln / 2
                def one(cx=cx, y=y, z=z, t=t):
                    fs = _tube(bm, Vector((cx, y, z)), tr, ln - 2 * cap, sides, math.pi - t + math.pi / sides)
                    for e in fs[-2:]:
                        for d, sc in ends:                                 # stepped ends: a dome or a flat cap
                            e = sg.extrude_face(bm, e, tr * d); transform(bm, e.verts, e.calc_center_bounds(), sy=sc, sz=sc)
                T.run(f'cgo@{a}#pod{i}', one); i += 1
        straight = [(xa + j * (ln + gx) + cap, xa + j * (ln + gx) + ln - cap) for j in range(n)]   # each vessel's straight part
        if rw > 0:
            collars += [(straight[0][0] + rw * .7, rw, True), (straight[-1][1] - rw * .7, rw, True)]
            collars += [((b0 + a1) / 2, a1 - b0 + rw, False) for (_, b0), (a1, _) in zip(straight, straight[1:])]
            for p0, p1 in straight:                       # a long vessel: more collars along it
                m = round((p1 - p0) / (6 * tr)) - 1
                collars += [(p0 + (p1 - p0) * (q + 1) / (m + 1), rw, False) for q in range(m)]
        clear = R0 * sn - tr                             # from a spoke's middle line to the nearest vessel
        m = k * math.ceil(8 / k)                         # collar sides: at least 8 (a hexagon round six vessels reads as a box)
        dm = abs((math.pi / k + math.pi / m) % (2 * math.pi / m) - math.pi / m)   # a spoke (between vessels) off a flat's normal
        spoke = (rw * .5, min(rt * .8, clear * 1.4), min(hw, Hs / 2) * .8, (R0 + tr) / math.cos(dm) + rt * .5)
    def rings():                                      # collars round the load (they cross y = 0: built whole), bands, collars
        for x, wd, sp in sorted(collars):
            # Seat the clamp on the vessel's flat, not on its circumscribed circle.
            seat = R0 + tr * math.cos(math.pi / sides) - .04 * min(rt, tr)
            _collar(bm, x, wd, zc, seat, R0 + tr + rt, m, math.pi / k)
            for j in (range(k) if sp else []):        # spokes from inside the spine, between the vessels, out into the collar
                c = 2 * math.pi * j / k; xw, tt, r0, r1 = spoke
                o = Vector((x, (r0 + r1) / 2 * math.sin(c), zc + (r0 + r1) / 2 * math.cos(c)))
                bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(o) @ Matrix.Rotation(-c, 4, 'X') @ Matrix.Diagonal((xw, tt, r1 - r0, 1)))
        for o, r, ln, facets in metal: _tube(bm, o, r, ln, facets)
    T.run('cgo@' + a, rings)

def _collar(bm, x, w, zc, ri, ro, m, phase):
    """An m-sided ring round the line (y, z) = (0, zc), w long along x at x: its flats face phase + 2 pi j/m (angles
    from +z towards +y; add_hold's vessels sit at some of them) from ri to ro off the line. Symmetric about y = 0 when
    phase is a multiple of pi/m. -> its faces."""
    kc = 1 / math.cos(math.pi / m); vs = []
    for j in range(m):                                 # per corner: inner -x, inner +x, outer -x, outer +x
        c = phase + math.pi / m + 2 * math.pi * j / m
        vs.append([bm.verts.new((x + d, r * kc * math.sin(c), zc + r * kc * math.cos(c))) for r in (ri, ro) for d in (-w / 2, w / 2)])
    fs = []
    for j in range(m):
        a, b = vs[j], vs[(j + 1) % m]
        fs += [bm.faces.new(q) for q in ((a[2], b[2], b[3], a[3]), (a[0], a[1], b[1], b[0]), (a[0], b[0], b[2], a[2]), (a[1], a[3], b[3], b[1]))]
    bmesh.ops.recalc_face_normals(bm, faces=fs)
    return fs

def add_hopper(bm, face, w, T, a, sd):
    """Ore bin on a top face (cargo shape 'hopper', miners): a solid block flaring out from a plate on the face, a flat
    rim round a dark lid, and a heap of rubble on the lid: one jagged sheet of small triangles (a grid, its inner
    points jittered and raised to a flat-topped heap with a few low mounds), so the LOD levels thin it out as one
    surface. Separate lumps collapsed to points and a sunk pit's knife-edge rim folded in (LOD errors 1.5-2.5% of the
    ship); one ridge of big facets read as a tent roof from afar. cover: [length, across] share
    of the face; wall: height as a share of the bin's width; flare: top / foot; rubble: grid cells across each half;
    heap: the heap's height over the lid (share of the wall); mounds: how many low mounds rise on it. sealed
    (design_system: vanguard sealed hopper, sovereign ceramic store): no heap; a low cover (cover_h: share of the wall)
    over the lid, cut into `hatches` panels with dark seams.
    Parts: 'hpr@<a>' (the bin: hull paint) and 'hpr@<a>#ore' (the heap: paint.ORE, two tones by facet). The -y half
    is made too; the mirror replaces it with the +y one (the grid has a line of points on y = 0)."""
    c = face.calc_center_bounds(); xs = [v.co.x for v in face.verts]; ys = [v.co.y for v in face.verts]
    sx, sa = w.get('cover', [.86, .8]); Lx = (max(xs) - min(xs)) * sx; A = (max(ys) - min(ys)) * sa
    h = A * w.get('wall', .3); fl = w.get('flare', 1.08); t = min(Lx, A) * .07
    def walls():
        f = sg.extrude_face(bm, face, 0.0); transform(bm, f.verts, c, sx=sx, sy=sa)
        f = sg.extrude_face(bm, f, h); transform(bm, f.verts, f.calc_center_bounds(), sx=fl, sy=fl)
        bmesh.ops.inset_individual(bm, faces=[f], thickness=t, depth=0)
        f.material_index = sg.Material.hull_dark
        return f
    lid = T.run('hpr@' + a, walls)
    if w.get('sealed'):      # vanguard sealed ore hopper, sovereign ceramic store: a low closed cover in hatch panels
        def cover():
            f = sg.extrude_face(bm, lid, h * w.get('cover_h', .14)); transform(bm, f.verts, f.calc_center_bounds(), sx=.98, sy=.94)
            f.material_index = sg.Material.hull                  # its walls stay dark: a seam round the cover
            xs = [v.co.x for v in f.verts]; x0, x1 = min(xs), max(xs); k = w.get('hatches', 3)
            for g in split_face(bm, f, 0, [x0 + (x1 - x0) * i / k for i in range(1, k)]):
                ring = bmesh.ops.inset_individual(bm, faces=[g], thickness=t * .35, depth=-t * .08)['faces']
                for e in ring: e.material_index = sg.Material.hull_dark
        T.run('hpr@' + a, cover); return
    fc = lid.calc_center_bounds()
    px = [v.co.x for v in lid.verts]; py = [v.co.y for v in lid.verts]; Lp, Ap = max(px) - min(px), max(py) - min(py)
    r = stream(sd, 'ore.' + a); ny = 2 * max(1, w.get('rubble', 2)); cell = Ap / ny; nx = max(3, round(Lp / cell))
    top = h * w.get('heap', .6); low = fc.z + h * .03
    # a few low mounds (one stream draw each) on a flat-topped heap; one ridge along x read as a tent from afar
    mounds = [(r.uniform(-.35, .35) * Lp, r.uniform(.05, .3) * Ap, r.uniform(.12, .22) * Ap) for _ in range(w.get('mounds', 3))]
    def heap():
        vs = []
        for ix in range(nx + 1):
            row = []
            for iy in range(ny + 1):
                u = ix / nx - .5; v = iy / ny - .5; edge = ix in (0, nx) or iy in (0, ny)
                x = fc.x + u * Lp + (0 if edge else r.uniform(-.3, .3) * Lp / nx)
                y = 0.0 if 2 * iy == ny else fc.y + v * Ap + (0 if edge else r.uniform(-.3, .3) * cell)
                bump = sum(math.exp(-((x - fc.x - mx) ** 2 + (abs(y - fc.y) - my) ** 2) / ms ** 2) for mx, my, ms in mounds)
                z = low if edge else fc.z + top * (1 - (2 * u) ** 6) * (1 - (2 * v) ** 6) * (.55 + .45 * min(bump, 1)) + r.uniform(-.45, .45) * cell
                row.append(bm.verts.new((x, y, max(z, low))))
            vs.append(row)
        for ix in range(nx):
            for iy in range(ny):
                a0, a1, b0, b1 = vs[ix][iy], vs[ix][iy + 1], vs[ix + 1][iy], vs[ix + 1][iy + 1]
                for q in (((a0, b0, b1), (a0, b1, a1)) if (ix + iy) % 2 else ((a0, b0, a1), (b0, b1, a1))):
                    f = bm.faces.new(q); f.normal_update()
                    if f.normal.z < 0: f.normal_flip()
    T.run(f'hpr@{a}#ore', heap)
