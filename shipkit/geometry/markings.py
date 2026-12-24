"""Fit hull numbers, emblems and service labels to unoccupied faces."""
import math
import bpy  # registers mathutils
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import spaceship_generator as sg
import paint
from .mesh import is_hull_part
from .streams import use


# ---- markings ----------------------------------------------------------------------------
MARK_TEXT = .032             # hull number height: share of the ship's size (fitted to its face)
MARK_EMBLEM = .09            # emblem size: share of the ship's size
MARK_LABEL = (.01, .08, .35) # stencil label height: share of the size, at least / at most this many metres (plates 2:1)
MARK_OFF = .0008             # decals stand this share of the build length off the surface (export sets the real offset)
MARK_ON = ('spine', 'pod', 'wing', 'nac', 'blt', 'brg', 'hgr', 'dck', 'cgo', 'hpr', 'prw')   # parts a marking may sit on (not ore)
CELLS = list(paint.DECALS['cells']); GLYPH = paint.DECALS['glyph_aspect']
CELL = {k: i + 1 for i, k in enumerate(CELLS)}   # face attribute 'decal': cell number; text: -(line + 1)

def marking_frame(n):
    """Axes of a marking on a surface facing n: v up (world z; the nose, +x, on tops and bottoms) and u, the reading
    direction as seen from outside, so text reads the right way on both sides of a mirrored ship (export.decal_uv
    uses the same rule)."""
    up = Vector((0, 0, 1)) if abs(n.z) < .7 else Vector((1, 0, 0))
    v = (up - n * n.dot(up)).normalized(); return v.cross(n), v

def _fit(f, u, v, W, H, at=None, tmin=.45):
    """Largest share t (tmin..1) of a W x H block that fits in convex face f, away from its edges (the bevel rounds
    them), centred on the face or at (u, v) coordinates `at`. -> (t, (cu, cv)) or None."""
    P = [(q.co.dot(u), q.co.dot(v)) for q in f.verts]
    if sum(P[i - 1][0] * P[i][1] - P[i][0] * P[i - 1][1] for i in range(len(P))) < 0: P = P[::-1]
    us, vs = [p[0] for p in P], [p[1] for p in P]
    c = at or ((min(us) + max(us)) / 2, (min(vs) + max(vs)) / 2); e = .06 * min(max(us) - min(us), max(vs) - min(vs))
    def inside(x, y, m):
        for i in range(len(P)):
            (x0, y0), (x1, y1) = P[i - 1], P[i]; L = math.hypot(x1 - x0, y1 - y0)
            if L > 1e-9 and ((x1 - x0) * (y - y0) - (y1 - y0) * (x - x0)) / L < m: return False
        return True
    def ok(t):
        w, h, m = t * W / 2, t * H / 2, max(.12 * t * H, e)
        return all(inside(c[0] + a * w, c[1] + b * h, m) for a in (-1, 0, 1) for b in (-1, 0, 1))
    if not ok(tmin): return None
    if ok(1.0): return 1.0, c
    lo, hi = tmin, 1.0
    for _ in range(12):
        mid = (lo + hi) / 2
        if ok(mid): lo = mid
        else: hi = mid
    return lo, c

def _clear(tree, bm, c, n, u, v, W, H, ok, tol, sights=()):
    """The W x H rectangle centred at c (on a surface facing n) lies flat on faces ok() takes, nothing just over it:
    rays down onto it from half its height out, on a grid a third of its height apart, all meet a face of its plane.
    Optional sight directions also check the view past distant parts such as the ring nacelles."""
    hgt = .5 * H + 4 * tol; ku = int(W / (H / 3)) + 2; kv = 5
    for i in range(ku):
        for j in range(kv):
            p = c + u * ((2 * i / (ku - 1) - 1) * W * .49) + v * ((2 * j / (kv - 1) - 1) * H * .49)
            hit, nrm, k, d = tree.ray_cast(p + n * hgt, -n, 2 * hgt)
            if hit is None or abs(d - hgt) > tol or nrm.dot(n) < .995 or not ok(bm.faces[k]): return False
            for sight in sights:
                if tree.ray_cast(p + n * (4 * tol), sight)[0] is not None: return False
    return True

def _preferred_number_panels(s, sides, sign):
    """Try broadside and both 12° obliques before falling back to a sliding stencil.
    Destroyers have narrow bow plates. Keep their normal minimum so a clear
    bow number doesn't displace a fitting on a larger plate."""
    role = s.get('role')
    if s.get('look') != 'sovereign' or role not in ('corvette', 'destroyer', 'battleship'):
        return []
    sights = tuple(Vector((dx, sign, 0)) for dx in (0, -.22, .22))
    return [(tier, sights, .45 if role == 'destroyer' else .68) for tier in sides]

def _side_number(tree, bm, f, n, u, v, W, H, fit, ok, length, *, sliding_pods=False):
    """Keep the reserved panel. For an obstructed number try the nearest clear spot at each size, bow first."""
    t, (cu, cv) = fit
    side = Vector((0, 1 if n.y > 0 else -1, 0))
    base = n * f.verts[0].co.dot(n) + v * cv
    def visible(x, scale):
        # Include the full outer edges even though _clear samples at 98% width.
        pad = 1.025 if sliding_pods else 1
        return _clear(tree, bm, base + u * x, n, u, v, W * scale * pad, H * scale * pad, ok, 2e-4 * length, sights=(side,))
    if visible(cu, t): return None
    step = .1 * H * t
    bow = 1 if u.x > 0 else -1
    extent = max(abs(q.co.dot(u) - cu) for q in f.verts)
    # A shifted nacelle can leave a narrow strip of the original plate visible.
    # Search down to the normal fitting minimum before leaving the number behind it.
    minimum = 45 if sliding_pods else 60
    scales = [t * percent / 100 for percent in range(100, minimum - 1, -5) if t * percent / 100 >= .45]
    if sliding_pods:
        if scales and scales[-1] > .45: scales.append(.45)
        step *= .5
    for scale in scales:
        for i in range(1, math.ceil(extent / step)):
            for sign in (bow, -bow):
                x = cu + sign * i * step
                if _fit(f, u, v, W * scale, H * scale, (x, cv), tmin=1) and visible(x, scale):
                    centre = base + u * cu + n * (MARK_OFF * length)
                    return Matrix.Translation(centre + u * (x - cu)) @ Matrix.Scale(scale / t, 4) @ Matrix.Translation(-centre)
    return None

def place_side_numbers(me, names, moves):
    """Move only the number quads after canonical ordering and origin calculation."""
    if not moves: return
    tags = me.attributes['addr'].data
    for face in me.polygons:
        if names[tags[face.index].value] != 'mrk@num' or abs(face.normal.y) <= .95: continue
        move = moves.get(1 if face.normal.y > 0 else -1)
        if move is not None:
            for i in face.vertices:  # decal quads have their own vertices
                me.vertices[i].co = move @ me.vertices[i].co

def _mark_ok(T):
    """Faces a marking may lie on: plain plating (material hull) of a hull part (MARK_ON)."""
    def ok(g):
        nm = T.names[g[T.layer]]; kk = nm.split('@')[0] if '@' in nm else 'spine'
        return g.material_index == sg.Material.hull and kk in MARK_ON and '#ore' not in nm
    return ok

def _text(s, h):
    """Items (du, dv, w, h, decal value) of a text line s, h tall, centred on its block, and the block width."""
    w = h * GLYPH; adv = w + .06 * h; W = len(s) * adv - .06 * h
    return [(-W / 2 + w / 2 + k * adv, 0, w, h, None) for k in range(len(s))], W

def plan_marks(bm, T, s, occupied, cut, resolved):
    """The big markings (spec 'marks', roles.marks; False = none), planned before the detail so their faces stay plain
    (they join `occupied`): the hull number on a side face of the hull (the front half preferred; else of an engine pod,
    armour belt or pod), an emblem before it (regular, side_emblem) or tally marks after it (outlaw); the emblem on top
    of the hull or an engine pod, centred on the centre line (ships with arms: on the arms' tops or a fin's side first),
    else on a side. Small panels may take reduced numbers, crests or accents. Nothing may stand just over a mark.
    -> [(face, n, u, v, centre (cu, cv), items, kind)] and optional side-number transforms keyed by side.
    Text lines go to resolved['marks'] (export maps their letters by position)."""
    mk = s.get('marks'); out = []; moves = {}
    xs = [v.co.x for v in bm.verts]; Lb = max(xs) - min(xs); k = Lb / (s.get('size') or Lb); x0 = min(xs)
    resolved['mark_off'] = MARK_OFF * Lb                                   # every decal's offset (export moves them)
    if not mk: return out, moves
    addr = T.addresses(list(bm.faces)); bm.faces.ensure_lookup_table(); tree = BVHTree.FromBMesh(bm); ok = _mark_ok(T)
    def free(f): return f.is_valid and f not in occupied and f not in cut and f.material_index == sg.Material.hull
    def name(f): return T.names[f[T.layer]]
    def side(f, sgn): return f.normal.y * sgn > .95
    def front(f): return (f.calc_center_bounds().x - x0) / Lb
    def centred(f, u, v):                    # a top face across the centre line: centred on it; touching it: no
        ys = [q.co.y for q in f.verts]
        if not s['symmetry_y'] or abs(f.normal.z) < .7: return None
        if min(ys) < -1e-4 < 1e-4 < max(ys): cv = [q.co.dot(v) for q in f.verts]; return (0.0, (min(cv) + max(cv)) / 2)
        return False if min(ys) < 1e-4 else None
    def choose(cands, W, H, weight, tmin=.45, where=None, sights=()):
        best = None                          # W may depend on the face (W(f, u, v)); where(f, u, v): the block's (u, v)
        for f in sorted(cands, key=lambda f: addr[f]):
            n = f.normal.copy(); u, v = marking_frame(n); at = centred(f, u, v)
            if at is False: continue
            if where and at is None: at = where(f, u, v)
            Wf = W(f, u, v) if callable(W) else W
            fit = _fit(f, u, v, Wf, H, at, tmin)
            if not fit or (best and fit[0] * weight(f) <= best[0] + 1e-9): continue
            t, c = fit; cc = u * c[0] + v * c[1] + n * f.verts[0].co.dot(n)
            if not _clear(tree, bm, cc, n, u, v, t * Wf, t * H, ok, 2e-4 * Lb, sights): continue
            best = (t * weight(f), f, n, u, v, fit, Wf)
        return best
    pods = ('nac@', 'blt@', 'pod@')
    num_faces = []
    if mk.get('number'):
        h = MARK_TEXT * s['size'] * k; text, W = _text(mk['number'], h); line = len(resolved['marks'])
        resolved['marks'].append({'kind': 'number', 'text': mk['number'], 'style': mk['style']})
        tries = []
        for extra in (['emblem'] if mk.get('side_emblem') and mk.get('emblem') else []) + (['tally'] if mk.get('tally') else []) + [None]:
            items = [(du, dv, w, hh, -(line + 1)) for du, dv, w, hh, _ in text]; BW, BH = W, h
            if extra == 'emblem':        # [emblem] [number]
                E = 1.5 * h; BW = E + .4 * h + W; BH = E
                items = [(-BW / 2 + E / 2, 0, E, E, CELL[mk['emblem']])] + [(du + BW / 2 - W / 2, dv, w, hh, c) for du, dv, w, hh, c in items]
            elif extra == 'tally':       # [number] [tally]
                tw = 2 * h; BW = W + .4 * h + tw
                items = [(du - BW / 2 + W / 2, dv, w, hh, c) for du, dv, w, hh, c in items] + [(BW / 2 - tw / 2, 0, tw, h, CELL['tally'])]
            tries.append((extra, items, BW, BH))
        if '-' in mk['number']:          # stacked: the prefix over the digits (short, high faces: freighter blocks)
            top, bot = mk['number'].split('-', 1); a, wa = _text(top, h); b, wb = _text(bot, h); g = .3 * h
            items = [(du, (h + g) / 2, w, hh, -(line + 2)) for du, dv, w, hh, _ in a] + [(du, -(h + g) / 2, w, hh, -(line + 3)) for du, dv, w, hh, _ in b]
            tries.append(('stack', items, max(wa, wb), 2 * h + g))
        across = lambda f: min(q.co.y for q in f.verts) < -1e-4 < 1e-4 < max(q.co.y for q in f.verts)
        for sgn in ([1] if s['symmetry_y'] else [1, -1]):
            tops = []
            if mk.get('number_at') == 'top' and sgn > 0:
                # A wide rear plate must not outscore the smaller panel in front of the canopy.
                nose = max((v.co.x for f in addr if name(f).startswith('cpt@') for v in f.verts), default=x0)
                # On the short chisel the centre plate is steep enough to be tagged 'bare'.
                # It is still a safe marking face if it spans the centre and passes the fit and ray tests.
                bow = [f for f in addr if f not in occupied and f.material_index == sg.Material.hull
                       and f.normal.z > .75 and is_hull_part(name(f)) and across(f) and f.calc_center_bounds().x > nose]
                tops = [[f for f in bow if f.normal.z > .95], [f for f in bow if f.normal.z <= .95]]
            sides = [[f for f in addr if free(f) and side(f, sgn) and is_hull_part(name(f))],
                     [f for f in addr if free(f) and side(f, sgn) and name(f).startswith(pods)]]
            # Hangars can cover both flanks. Reserve a clear centre plate ahead of the flight deck.
            fallback = []
            if not tops and sgn > 0 and s['symmetry_y']:
                fallback = [[f for f in addr if free(f) and f.normal.z > .85 and is_hull_part(name(f)) and across(f)]]
            shape = s.get('shape', {})
            check_stencil = s.get('look') == 'regular' and ('cant_deg' in shape or 'engine_shift' in shape)
            tiers = _preferred_number_panels(s, sides, sgn) if not tops else []
            tiers.extend((tier, (), 0) for tier in tops + sides + fallback)
            for tier, sights, min_scale in tiers:
                on_top = tier in tops or tier in fallback
                # Keep the complete stencil (including an adjacent emblem) in view.
                if check_stencil and not on_top:
                    sights = (Vector((0, sgn, 0)),)
                best = None
                for extra, items, BW, BH in tries:
                    if on_top and extra is not None: continue
                    minimum = .34 if tops or on_top or extra == 'stack' else .45
                    best = choose(tier, BW, BH, lambda f: 1 + (2 if tops else .6) * front(f),
                                  tmin=max(minimum, min_scale), sights=sights)
                    if best and (extra in (None, 'stack') or best[5][0] > .7): break   # an emblem or tally: a good size
                if best: break
            if best:
                _, f, n, u, v, (t, c), _ = best; occupied.add(f); num_faces.append(f)
                if s.get('look') == 'sovereign' and not on_top:
                    move = _side_number(tree, bm, f, n, u, v, BW, BH, (t, c), ok, Lb,
                                        sliding_pods='engine_shift' in shape or 'engine_gap' in shape)
                    if move is not None:
                        moves[sgn] = move
                        if s['symmetry_y']:
                            mirror = Matrix.Diagonal((1, -1, 1, 1))
                            moves[-sgn] = mirror @ move @ mirror
                if on_top:     # on top: reads from the front, as the concept's '44' (marking_frame: from behind)
                    u, v, c = -u, -v, (-c[0], -c[1]); resolved['marks'][line]['flip'] = True
                if extra == 'stack' and len(resolved['marks']) == line + 1:
                    resolved['marks'] += [{'kind': 'number', 'text': x, 'style': mk['style']} for x in mk['number'].split('-', 1)]
                out.append((f, n, u, v, c, [(du * t, dv * t, w * t, hh * t, val) for du, dv, w, hh, val in items], 'num'))
    if mk.get('emblem'):
        E = MARK_EMBLEM * s['size'] * k
        arms = [f for f in addr if free(f) and name(f).startswith('wing@') and (f.normal.z > .85 or side(f, 1))]
        tops = [f for f in addr if free(f) and f.normal.z > .95 and (is_hull_part(name(f)) or name(f).startswith('nac@'))]
        sides = [f for f in addr if free(f) and side(f, 1) and f not in num_faces and (is_hull_part(name(f)) or name(f).startswith(pods))]
        tiers = ([sides, tops, arms] if mk.get('number_at') == 'top' else
                 [arms, tops, sides] if any(f.normal.z > .85 for f in arms) else [tops, arms, sides])
        for tier in tiers:
            best = choose(tier, E, E, lambda f: 1 + .3 * front(f),
                          tmin=.21 if s.get('look') == 'sovereign' else .45)
            if best: break
        if not best and s.get('look') != 'sovereign':
            # Keep the usual panels and full-size preference before trying a smaller crest.
            best = choose(arms + tops + sides, E, E, lambda f: 1 + .3 * front(f), tmin=.28)
        if best:
            _, f, n, u, v, (t, c), _ = best; occupied.add(f)
            out.append((f, n, u, v, c, [(0, 0, E * t, E * t, CELL[mk['emblem']])], 'emb'))
    if mk.get('tally') and num_faces and num_faces[0].normal.z > .75:   # the number on top: its tally marks on the bow's side
        h = MARK_TEXT * s['size'] * k * .8
        sides = [f for f in addr if free(f) and side(f, 1) and is_hull_part(name(f))]
        best = choose(sides, 2 * h, h, lambda f: 1 + 2 * front(f), tmin=.7)
        if best:
            _, f, n, u, v, (t, c), _ = best; occupied.add(f)
            out.append((f, n, u, v, c, [(0, 0, 2 * h * t, h * t, CELL['tally'])], 'tally'))
    # the faction's accent: vanguard 'stripes' (a pair of thin bands across the bow's top, a line along each side),
    # sovereign 'line' (a fine gold line along each side, high on the hull), corsair 'slash' (a broad worn war-paint
    # slash on the bow's side). In the accent colour (paint.mark_colors: str, lin, sla); their faces stay plain too.
    acc = mk.get('accent'); sz = s['size'] * k
    def span(f, u, v, axis):                 # extent of face f along axis (u or v)
        q = [p.co.dot(axis) for p in f.verts]; return min(q), max(q)
    if acc == 'stripes':
        th = .009 * sz; gap = .6 * th
        tops = [f for f in addr if free(f) and f.normal.z > .95 and is_hull_part(name(f)) and name(f)[0] == 'F']
        best = choose(tops, lambda f, u, v: .8 * (span(f, u, v, u)[1] - span(f, u, v, u)[0]), 2 * th + gap,
                      lambda f: 1 + front(f), tmin=.6)
        if best:
            _, f, n, u, v, (t, c), W = best; occupied.add(f); d = (th + gap) / 2 * t
            out.append((f, n, u, v, c, [(0, d, W * t, th * t, CELL['solid']), (0, -d, W * t, th * t, CELL['solid'])], 'str'))
    if acc in ('stripes', 'line'):
        th = (.005 if acc == 'line' else .006) * sz
        sides = [f for f in addr if free(f) and side(f, 1) and is_hull_part(name(f)) and f not in num_faces]
        long = lambda f, u, v: .86 * (span(f, u, v, u)[1] - span(f, u, v, u)[0])
        high = lambda f, u, v: ((span(f, u, v, u)[0] + span(f, u, v, u)[1]) / 2, span(f, u, v, v)[1] - .25 * (span(f, u, v, v)[1] - span(f, u, v, v)[0]))
        best = choose(sides, long, th, lambda f: (max(p.co.x for p in f.verts) - min(p.co.x for p in f.verts)) / Lb, tmin=.6, where=high)
        if not best:
            # The broad side can already carry a number or armour. Use the outside of a pod instead.
            panels = [f for f in addr if free(f) and side(f, 1) and name(f).startswith(pods)]
            best = choose(panels, long, th, lambda f: f.calc_area(), tmin=.45)
        if not best and acc == 'line':
            # Hangars can hide both broadsides. Try the exposed flight deck rim.
            rims = [f for f in addr if free(f) and side(f, 1) and name(f).startswith(('dck@', 'hgr@'))]
            best = choose(rims, long, th, lambda f: f.calc_area(), tmin=.45, sights=(Vector((0, 1, 0)),))
        if best:
            _, f, n, u, v, (t, c), W = best; occupied.add(f)
            out.append((f, n, u, v, c, [(0, 0, W * t, th * t, CELL['solid'])], 'lin' if acc == 'line' else 'str'))
    if acc == 'slash':                       # the tallest hull side, else smaller, else a pod's or belt's side (the
        sides = [f for f in addr if free(f) and side(f, 1) and is_hull_part(name(f)) and f not in num_faces]   # number,
        pods_ = [f for f in addr if free(f) and side(f, 1) and name(f).startswith(pods) and f not in num_faces]  # a boom
        def tall(fs): return max([span(f, *marking_frame(f.normal)[:2], marking_frame(f.normal)[1])[1] - span(f, *marking_frame(f.normal)[:2], marking_frame(f.normal)[1])[0] for f in fs] or [0])
        best = None                          # or a bay may have taken the tallest)
        # On a tapering bow the only free hull panels can be angled towards the nose.
        angled = [f for f in addr if free(f) and .75 < f.normal.y <= .95
                  and is_hull_part(name(f)) and f not in num_faces]
        for tier in (sides, pods_, angled):
            H0 = min(.11 * sz, tall(tier) * .85)
            for sc in ((1, .7, .5, .32) if H0 > 0 else ()):
                best = choose(tier, 2 * H0 * sc, H0 * sc, lambda f: 1 + 1.5 * front(f), tmin=.55)
                if best: H = H0 * sc; break
            if best: break
        if best:
            _, f, n, u, v, (t, c), W = best; occupied.add(f)
            out.append((f, n, u, v, c, [(0, 0, W * t, H * t, CELL['slash'])], 'sla'))
    return out, moves

def _decal(bm, T, kind, c, n, u, v, items, off, lay):
    """Build planned decals: one quad per item (its own points, material paint.LIGHTS), off out from the surface."""
    def make():
        for du, dv, w, h, val in items:
            o = c + u * du + v * dv + n * off
            vs = [bm.verts.new(o + u * (a * w / 2) + v * (b * h / 2)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            f = bm.faces.new(vs); f.material_index = paint.LIGHTS; f[lay] = val; f.normal_update()
    T.run('mrk@' + kind, make); bm.faces.ensure_lookup_table()   # new faces go last: the tree's numbers still hold

def add_marks(bm, T, s, plan, resolved):
    """Build the planned big markings (plan_marks): their faces stayed plain, so the place it found still holds."""
    lay = bm.faces.layers.int['decal']
    for f, n, u, v, (cu, cv), items, kind in plan:
        if not f.is_valid: continue
        _decal(bm, T, kind, u * cu + v * cv + n * f.verts[0].co.dot(n), n, u, v, items, resolved['mark_off'], lay)
        resolved['marks_built'].append(kind)

def add_labels(bm, T, s, resolved, hatches):
    """Small stencil labels (and hazard stripes) scattered over flat plating, after the lamps: on faces of hull parts
    (MARK_ON, containers too), each face a keyed chance (spec marks 'labels'), at most ~one per 4 m of ship. A label
    needs a flat spot clear of everything (rays, as the big markings), apart from the others; on the centre line it is
    centred on it, else wholly on the +y half (the mirror makes the other side)."""
    mk = s.get('marks')
    if not mk or not mk.get('labels'): return
    sd = s['seed']; xs = [q.co.x for q in bm.verts]; Lb = max(xs) - min(xs); size = s.get('size') or Lb; k = Lb / size
    lh = min(max(MARK_LABEL[0] * size, MARK_LABEL[1]), MARK_LABEL[2]) * k; lay = bm.faces.layers.int['decal']
    cap = min(max(round(size / 4), 2), 10); style = mk.get('style', 'clean')
    bm.faces.ensure_lookup_table(); tree = BVHTree.FromBMesh(bm); placed = []; ok = _mark_ok(T)
    addr = T.addresses(list(bm.faces))
    def priority(f):
        if f in hatches: return 0
        if a_name(f).startswith(('nac@', 'hgr@', 'bay@')) and mk.get('hazard'): return 1
        if a_name(f).startswith('brg@') and mk.get('emblem'): return 2
        return 3
    def a_name(f): return T.names[f[T.layer]]
    for f, a in sorted(addr.items(), key=lambda t: (priority(t[0]), t[1])):
        if len(placed) >= cap: break
        n = f.normal.copy()
        if not ok(f) or max(abs(n.x), abs(n.y), abs(n.z)) < .985 or n.z < -.5 or (s['symmetry_y'] and n.y < -.5): continue
        r = use(sd, 'mark.' + a)
        target = ('svc', 'haz', 'unit', None)[priority(f)]
        if target in resolved['marks_built']: target = None
        if r.random() > mk['labels'] and not target: continue
        kind = target or ('haz' if r.random() < mk.get('hazard', 0) else 'lbl')
        if kind == 'svc':
            number = f'{r.randrange(1, 100):02d}'
            glyphs, W = _text(number, lh); H = lh
        elif kind == 'unit': cells = [mk['emblem']]; W = H = 1.45 * lh
        elif kind == 'haz': hh = .45 * lh; cells = ['hazard_worn' if style == 'worn' else 'hazard'] * r.choice([2, 3]); W, H = 4 * hh * len(cells), hh
        else: cells = [f"{style}.label{r.randrange(8)}"]; W, H = 2 * lh, lh
        u, v = marking_frame(n)
        if kind in ('haz', 'lbl') and n.z > .9 and r.random() < .5: u, v = v, -u
        ys = [q.co.y for q in f.verts]
        fit = _fit(f, u, v, W, H, tmin=.75)
        if not fit: continue
        t, (cu, cv) = fit
        c = u * cu + v * cv + n * f.verts[0].co.dot(n)
        if s['symmetry_y']:                                                 # on the centre line or clear of it
            ext = abs(u.y) * t * W / 2 + abs(v.y) * t * H / 2
            if c.y - ext < 1e-4:
                if not (min(ys) < -1e-4 < 1e-4 < max(ys)): continue
                c -= Vector((0, c.y, 0))
                fit = _fit(f, u, v, W, H, (c.dot(u), c.dot(v)), tmin=.75)
                if not fit: continue
                t = fit[0]
            elif kind == 'svc' and n.z > .9: continue  # a mirrored off-axis top would double the text line
        rad = math.hypot(t * W, t * H) / 2
        if any((c - q).length < rad + qr for q, qr in placed): continue
        if not _clear(tree, bm, c, n, u, v, t * W, t * H, ok, 2e-4 * Lb): continue
        if kind == 'svc':
            resolved['marks'].append(dict(kind='service', text=number, style=style))
            items = [(du*t, dv*t, w*t, h*t, -len(resolved['marks'])) for du, dv, w, h, _ in glyphs]
        else:
            w = t * W / len(cells); items = [(-t * W / 2 + w / 2 + i * w, 0, w, t * H, CELL[cl]) for i, cl in enumerate(cells)]
        _decal(bm, T, kind, c, n, u, v, items, resolved['mark_off'], lay)
        placed.append((c, rad)); resolved['marks_built'].append(kind)
