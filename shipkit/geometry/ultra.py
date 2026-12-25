"""Close-up detail of the ultra profile, built on the finished ship: machinery in every recess, armoured turrets, engine
petals and a cockpit on every ship; a big ship (closeup.armoured) also wears armour plates with real gaps between them
all over, a smaller one keeps its clean hull and gets a few hatches, vents, service boxes and thruster blocks.

The ship itself never changes. shipspec.build makes it as for every other profile, and this module only adds geometry
on its faces: dress() reads the built mesh and returns two layers, the full detail (LOD0) and a light one of the same
plates without bevels and small parts (LOD1). Under them the ship's hi mesh stays as the next levels (export.py).

Everything is sized in metres from the ship's length, so a 70 m battleship gets plates of a few metres and hatches a
person fits through, and a 7 m fighter plates of half a metre. Draws are keyed by the ship's seed and the face's
place, so a mirrored face gets the mirrored plates and the same seed the same ship.
"""
import math
import random

import bpy
import bmesh
import numpy as np
from mathutils import Vector, noise
from mathutils.bvhtree import BVHTree

import paint
import spaceship_generator as sg
from .streams import stream

M = sg.Material
TILE_M = 4.0                       # metres per texture tile, as export.TILE_M

# Per faction (spec 'look'): plate size, gap and bevel (times the ship's own unit), plate heights with their odds, odds
# of big, medium and small ones by region (mix), of slanted cuts, of each kind of cell (the rest are plain plates; on a
# clean hull vent, hatch and kit weigh its props), of bolts and stacked plates; tone: change of colour from plate to
# plate; wear: bare metal on the edges; grime: dark blotches; props: how many a clean hull gets, times its own number.
STYLE = {
    'regular': {'size': 1.05, 'mix': (.6, .4, 0), 'gap': 1.0, 'bevel': 1.0, 'segs': 2, 'levels': ((1.0, .7), (1.5, .14), (.6, .16)), 'slant': .2, 'cut': .3,
                'vent': .05, 'mech': .07, 'hatch': .06, 'kit': .1, 'bolts': .2, 'double': .14, 'tone': .09, 'odd': .62, 'wear': .4, 'grime': .16, 'props': 1.0},
    'outlaw': {'size': 1.0, 'mix': (.55, .45, 0), 'gap': 1.35, 'bevel': .9, 'segs': 2, 'levels': ((1.0, .45), (1.7, .2), (.55, .25), (1.35, .1)), 'slant': .3, 'cut': .35,
               'vent': .07, 'mech': .15, 'hatch': .04, 'kit': .14, 'bolts': .4, 'double': .2, 'tone': .16, 'odd': .55, 'wear': .9, 'grime': .34, 'props': 1.5},
    'sovereign': {'size': 1.6, 'mix': (.6, .4, 0), 'gap': .6, 'bevel': 1.6, 'segs': 3, 'levels': ((1.0, 1.0),), 'slant': .3, 'cut': .3,
                  'vent': .025, 'mech': .015, 'hatch': .04, 'kit': .02, 'bolts': 0, 'double': .05, 'tone': .015, 'odd': .93, 'wear': .06, 'grime': .05, 'props': .7},
}
SOLID = ('lgt', 'mrk', 'drl', 'cut', 'rad', 'cgo', 'hpr')    # finished pieces: no armour plates on them
GUNS = ('tur', 'gun')                                       # thin armour on their housings
PROPS_ON = ('spine', 'nac', 'wing')                         # where a clean hull carries its props
COCKPIT, THROAT = -2, -3                   # Soup.src of what stands behind a canopy's glass and in a nozzle's mouth
STEEL = Vector((.42, .43, .45))            # bare metal showing through worn paint


# ---- meshes as arrays --------------------------------------------------------------------
class Soup:
    """A mesh as arrays: points, faces (corner counts and corner points), and per corner colour and UV; per face
    material, turret tag and the source face it came from."""
    def __init__(self, co, count, loop, mat, tag, col, uv, src=None):
        self.co, self.count, self.loop, self.mat, self.tag, self.col, self.uv = co, count, loop, mat, tag, col, uv
        self.src = np.full(len(count), -1, np.int64) if src is None else src

    @classmethod
    def of(cls, me, scale=1.0):
        def get(seq, name, n, t): a = np.empty(n, t); seq.foreach_get(name, a); return a
        nf, nl = len(me.polygons), len(me.loops)
        attr = lambda k: get(me.attributes[k].data, 'value', nf, np.int32) if me.attributes.get(k) else np.zeros(nf, np.int32)
        uv = me.uv_layers.active
        return cls(get(me.vertices, 'co', 3 * len(me.vertices), np.float32).reshape(-1, 3).astype(np.float64) * scale,
                   get(me.polygons, 'loop_total', nf, np.int32), get(me.loops, 'vertex_index', nl, np.int32),
                   get(me.polygons, 'material_index', nf, np.int32), attr('turret'),
                   get(me.color_attributes['Color'].data, 'color', 4 * nl, np.float32).reshape(-1, 4)[:, :3].astype(np.float64),
                   get(uv.data, 'uv', 2 * nl, np.float32).reshape(-1, 2).astype(np.float64) if uv else np.zeros((nl, 2)),
                   attr('src') if me.attributes.get('src') else None)

    def __add__(self, o):
        cat = np.concatenate
        return Soup(cat([self.co, o.co]), cat([self.count, o.count]), cat([self.loop, o.loop + len(self.co)]), cat([self.mat, o.mat]),
                    cat([self.tag, o.tag]), cat([self.col, o.col]), cat([self.uv, o.uv]), cat([self.src, o.src]))

    def owner(self): return np.repeat(np.arange(len(self.count)), self.count)      # face of each corner

    def pick(self, faces):
        """The faces in a boolean mask as a mesh of their own."""
        c = faces[self.owner()]; used, loop = np.unique(self.loop[c], return_inverse=True)
        return Soup(self.co[used], self.count[faces], loop.astype(np.int32), self.mat[faces], self.tag[faces], self.col[c], self.uv[c], self.src[faces])

    def polys(self): return np.split(self.loop, np.cumsum(self.count)[:-1])

    def tris(self):
        """The faces as triangles, fanned from their first corners: points (n, 3, 3)."""
        return self.co[np.array([(p[0], p[k], p[k + 1]) for p in self.polys() for k in range(1, len(p) - 1)]).reshape(-1, 3)]

    def normals(self):
        """Face normals and areas (Newell: right for any flat polygon)."""
        a = self.co[self.loop]; start = np.concatenate([[0], np.cumsum(self.count)[:-1]])
        nxt = np.arange(1, len(self.loop) + 1); nxt[np.cumsum(self.count) - 1] = start
        n = np.add.reduceat(np.cross(a, a[nxt]), start, axis=0); s = np.linalg.norm(n, axis=1)
        return n / np.maximum(s, 1e-30)[:, None], s / 2

    def centres(self):
        start = np.concatenate([[0], np.cumsum(self.count)[:-1]])
        return np.add.reduceat(self.co[self.loop], start, axis=0) / self.count[:, None]

    def soft_normals(self, angle=42):
        """Corner normals weighted by face area over the faces round a point that meet at less than `angle` degrees:
        flat faces stay flat and the narrow bevels between them shade round."""
        n, a = self.normals(); own = self.owner(); order = np.argsort(self.loop, kind='stable')
        v = self.loop[order]; f = own[order]; out = n[own].copy()
        start = np.flatnonzero(np.concatenate([[True], v[1:] != v[:-1]])); size = np.diff(np.concatenate([start, [len(v)]]))
        lim = math.cos(math.radians(angle))
        for k in np.unique(size):                       # all points with k corners at once
            if k < 2: continue
            idx = start[size == k][:, None] + np.arange(k)
            F = f[idx]; N = n[F]; W = np.where(np.einsum('gic,gjc->gij', N, N) > lim, a[F][:, None, :], 0)
            s = np.einsum('gij,gjc->gic', W, N); s /= np.maximum(np.linalg.norm(s, axis=2), 1e-30)[..., None]
            out[order[idx]] = s
        return out

    def occlude(self, radius, others=(), rays=20, strength=.75, normals=None):
        """Darken the corners by the share of rays that hit the mesh (or the others) within radius, near hits counting
        more: paint.occlusion on arrays, one sample per point and corner normal. Glass casts none."""
        co = [self.co] + [o.co for o in others]; polys = []; n0 = 0
        for s, c in zip((self, *others), co): polys += [(p + n0).tolist() for p, m in zip(s.polys(), s.mat) if m != paint.CANOPY]; n0 += len(c)
        tree = BVHTree.FromPolygons(np.concatenate(co).tolist(), polys, epsilon=0.0)
        N = self.soft_normals() if normals is None else normals; own = self.owner(); mid = self.centres()[own]
        q = np.round(N * 64).astype(np.int64)
        key = np.column_stack([self.loop, q]); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
        n = N[first]; p = self.co[self.loop[first]]; o = p + n * radius * 1e-3 + (mid[first] - p) * 1e-3
        x = np.where(np.abs(n[:, :1]) < .9, [[1.0, 0, 0]], [[0, 0, 1.0]]); x = x - n * (x * n).sum(1)[:, None]
        x /= np.linalg.norm(x, axis=1)[:, None]; y = np.cross(n, x)
        D = np.array([tuple(d) for d in paint._dirs(rays)]); ao = np.empty(len(first)); cast = tree.ray_cast
        for a in range(0, len(first), 4096):
            b = slice(a, a + 4096)
            d = D[:, 0, None, None] * x[b] + D[:, 1, None, None] * y[b] + D[:, 2, None, None] * n[b]
            for i, (oi, di) in enumerate(zip(o[b].tolist(), d.transpose(1, 0, 2).tolist())):
                s = 0.0
                for v in di:
                    h = cast(oi, v, radius)[3]
                    if h is not None: s += (1 - h / radius) ** 2
                ao[a + i] = 1 - strength * s / rays
        dark = ~np.isin(self.mat, (M.exhaust_burn, M.glow_disc, paint.LIGHTS))[own]
        self.col = np.where(dark[:, None], self.col * ao[inv.reshape(-1)][:, None], self.col)

    def points(self, most=160000):
        """Corners, edge middles and face centres (every nth of a big mesh)."""
        a = self.co[self.loop]; end = np.cumsum(self.count) - 1; nxt = np.arange(1, len(self.loop) + 1); nxt[end] = np.concatenate([[0], end[:-1] + 1])
        p = np.concatenate([self.co, (a + a[nxt]) / 2, self.centres()]); return p[::max(1, math.ceil(len(p) / most))]

    def tree(self): return BVHTree.FromPolygons(self.co.tolist(), [p.tolist() for p in self.polys()], epsilon=0.0)

    def gap(self, o):
        """Largest gap to another level, both ways (export.lod_error on arrays)."""
        far = lambda t, q: max(t.find_nearest(p)[3] for p in q.points().tolist())
        return max(far(self.tree(), o), far(o.tree(), self))

    def mesh(self, name, mats, normals=True):
        me = bpy.data.meshes.new(name); nl = len(self.loop)
        me.vertices.add(len(self.co)); me.vertices.foreach_set('co', self.co.astype(np.float32).ravel())
        me.loops.add(nl); me.loops.foreach_set('vertex_index', self.loop.astype(np.int32))
        me.polygons.add(len(self.count)); me.polygons.foreach_set('loop_start', np.concatenate([[0], np.cumsum(self.count)[:-1]]).astype(np.int32))
        for m in mats: me.materials.append(m)
        me.polygons.foreach_set('material_index', self.mat.astype(np.int32))
        me.uv_layers.new(name='UVMap').data.foreach_set('uv', self.uv.astype(np.float32).ravel())
        ca = me.color_attributes.new('Color', 'FLOAT_COLOR', 'CORNER')
        ca.data.foreach_set('color', np.column_stack([self.col, np.ones(nl)]).astype(np.float32).ravel())
        me.color_attributes.active_color = ca; me.color_attributes.render_color_index = 0
        me.update(calc_edges=True)
        if normals:
            me.polygons.foreach_set('use_smooth', np.ones(len(self.count), bool))
            me.normals_split_custom_set(self.soft_normals().astype(np.float32).tolist())
        return me


# ---- flat shapes on a face ------------------------------------------------------------------
class Frame:
    """A plane to build on: a point, two axes along it and its normal. flip: the mirror image of another frame, so
    shapes laid out in one come out mirrored in the other."""
    def __init__(self, o, U, V, N, flip=False, dev=0.0):
        self.o, self.U, self.V, self.N, self.flip = o, U, V, N, flip
        self.dev = dev                                  # how far the face it lies on bulges from the plane
    def at(self, x, y, h=0.0): return self.o + self.U * x + self.V * y + self.N * h
    def flat(self, p): d = p - self.o; return d.dot(self.U), d.dot(self.V)
    def mirrored(self):
        m = lambda v: Vector((v.x, -v.y, v.z)); return Frame(m(self.o), m(self.U), m(self.V), m(self.N), not self.flip, self.dev)


class Poly:
    """A convex outline, counter-clockwise. Per edge: m, how far the outline moves out per metre of height (the mitre
    where two hull faces meet, so their plates close round the corner), and g, the gap kept there."""
    def __init__(self, pts, m, g): self.pts, self.m, self.g = pts, m, g

    def area(self):
        p = self.pts; return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1])) / 2

    def width(self):                                    # about the diameter of the largest circle inside
        p = self.pts; return 4 * self.area() / max(sum(math.dist(a, b) for a, b in zip(p, p[1:] + p[:1])), 1e-9)

    def box(self):
        xs, ys = zip(*self.pts); return min(xs), max(xs), min(ys), max(ys)

    def centre(self):
        n = len(self.pts); return sum(p[0] for p in self.pts) / n, sum(p[1] for p in self.pts) / n

    def ring(self, h=0.0, inset=0.0):
        """The outline at height h, moved in by inset -> corner points (as many as the outline has), or None if an
        edge would vanish."""
        p = self.pts; n = len(p); out = []; N = []
        for i in range(n):
            (ax, ay), (bx, by) = p[i], p[(i + 1) % n]; L = math.hypot(bx - ax, by - ay)
            N.append(((by - ay) / L, -(bx - ax) / L, self.m[i] * h - self.g[i] - inset))
        for i in range(n):
            (ax, ay, da), (bx, by, db) = N[i - 1], N[i]; det = ax * by - ay * bx
            if det < .1: return None
            out.append((p[i][0] + (da * by - db * ay) / det, p[i][1] + (ax * db - bx * da) / det))
        for i in range(n):
            a, b = out[i], out[(i + 1) % n]; q, r = p[i], p[(i + 1) % n]
            if (b[0] - a[0]) * (r[0] - q[0]) + (b[1] - a[1]) * (r[1] - q[1]) <= 1e-9: return None
        return out

    def clip(self, nx, ny, c, gap=0.0):
        """The part where nx * x + ny * y <= c, with `gap` along the cut; None when nothing is left."""
        p = self.pts; n = len(p); d = [nx * x + ny * y - c for x, y in p]; e = 1e-7
        if max(d) <= e: return self
        if min(d) >= -e: return None
        pts, m, g = [], [], []
        for i in range(n):
            j = (i + 1) % n
            if d[i] <= e: pts.append(p[i]); m.append(self.m[i]); g.append(self.g[i])
            if (d[i] <= e) != (d[j] <= e):
                t = d[i] / (d[i] - d[j]); q = (p[i][0] + (p[j][0] - p[i][0]) * t, p[i][1] + (p[j][1] - p[i][1]) * t)
                pts.append(q)
                if d[i] <= e: m.append(0.0); g.append(gap)
                else: m.append(self.m[i]); g.append(self.g[i])
        return Poly(pts, m, g).tidy()

    def tidy(self, e=1e-4):
        """Drop doubled corners and corners on a straight edge (the careful mitre and gap win)."""
        pts, m, g = list(self.pts), list(self.m), list(self.g); i = 0
        while i < len(pts) and len(pts) > 2:
            j = (i + 1) % len(pts)
            if math.dist(pts[i], pts[j]) < e: del pts[i], m[i], g[i]; i = 0; continue
            i += 1
        i = 0
        while i < len(pts) and len(pts) > 3:
            a, b, c = pts[i - 1], pts[i], pts[(i + 1) % len(pts)]
            x = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
            if x < .02 * math.dist(a, b) * math.dist(b, c):
                m[i - 1], g[i - 1] = min(m[i - 1], m[i]), max(g[i - 1], g[i]); del pts[i], m[i], g[i]; i = 0; continue
            i += 1
        return Poly(pts, m, g) if len(pts) > 2 else None

    def cut_corner(self, i, k):
        """The corner i cut off, k along both edges."""
        n = len(self.pts); b = self.pts[i]; ends = []
        for j in (i - 1, (i + 1) % n):
            a = self.pts[j]; L = math.dist(a, b)
            if L < 2.5 * k: return self
            ends.append(((a[0] - b[0]) / L * k + b[0], (a[1] - b[1]) / L * k + b[1]))
        (ax, ay), (bx, by) = ends; L = math.dist(*ends); nx, ny = (by - ay) / L, -(bx - ax) / L
        return self.clip(nx, ny, nx * ax + ny * ay, max(self.g[i], self.g[i - 1])) or self

    def blunt(self, k):
        """Sharp corners (under 50 degrees) cut off: a mitre or a gap would turn them into long spikes."""
        out = self
        for _ in range(3):
            p = out.pts; n = len(p); worst = None
            for i in range(n):
                a, b, c = p[i - 1], p[i], p[(i + 1) % n]; u, v = math.atan2(a[1] - b[1], a[0] - b[0]), math.atan2(c[1] - b[1], c[0] - b[0])
                t = abs((u - v + math.pi) % (2 * math.pi) - math.pi)
                if t < math.radians(50) and (worst is None or t < worst[0]): worst = (t, i)
            if worst is None: return out
            i = worst[1]; reach = min(math.dist(p[i], p[i - 1]), math.dist(p[i], p[(i + 1) % n]))
            cut = out.cut_corner(i, min(k / (2 * math.sin(worst[0] / 2)), reach * .39))
            if cut is out: return out
            out = cut
        return out

    def span(self, axis, at):
        """Where a line across the outline (x or y = at) enters and leaves it, or None."""
        lo, hi = math.inf, -math.inf; p = self.pts
        for a, b in zip(p, p[1:] + p[:1]):
            if (a[axis] - at) * (b[axis] - at) <= 0 and a[axis] != b[axis]:
                x = a[1 - axis] + (b[1 - axis] - a[1 - axis]) * (at - a[axis]) / (b[axis] - a[axis]); lo, hi = min(lo, x), max(hi, x)
        return (lo, hi) if hi > lo else None


def plain(pts): return Poly(list(pts), [0.0] * len(pts), [0.0] * len(pts))
def rect(x, y, w, h): return plain([(x - w / 2, y - h / 2), (x + w / 2, y - h / 2), (x + w / 2, y + h / 2), (x - w / 2, y + h / 2)])


# ---- building ---------------------------------------------------------------------------------
class Sheet:
    """Detail being built, twice: every piece in full, and plainly (or not at all: fine) for the lighter level."""
    def __init__(self): self.full, self.light = [[] for _ in range(8)], [[] for _ in range(8)]; self.tag = 0; self.src = -1

    def soup(self, light=False):
        """One of the two levels as arrays."""
        co, count, loop, mat, tag, col, uv, src = self.light if light else self.full
        return Soup(np.array(co, np.float64), np.array(count, np.int32), np.array(loop, np.int32), np.array(mat, np.int32),
                    np.array(tag, np.int32), np.array(col, np.float64), np.array(uv, np.float64), np.array(src, np.int64))

    def points(self, out, pts):
        co = out[0]; k = len(co); co.extend((p.x, p.y, p.z) for p in pts); return range(k, k + len(pts))

    def face(self, out, ids, mat, cols, uv, flip=False):
        """One face: its point numbers, material, corner colours and texture coordinates in metres."""
        if flip: ids, cols, uv = ids[::-1], cols[::-1], [(-u, v) for u, v in uv[::-1]]
        out[1].append(len(ids)); out[2].extend(ids); out[3].append(int(mat)); out[4].append(self.tag); out[7].append(self.src)
        out[5].extend((c.x, c.y, c.z) for c in cols); out[6].extend((u / TILE_M, v / TILE_M) for u, v in uv)

    def loft(self, out, fr, rings, mat, cols, cap=True, at=(0.0, 0.0)):
        """Bands between outlines [(points, height)], the first outermost; the last is closed with a flat face.
        cols: per ring a colour or one per corner. at: shift of the texture, a new place for every plate."""
        n = len(rings[0][0]); ids = [self.points(out, [fr.at(x, y, h) for x, y in p]) for p, h in rings]
        cols = [c if isinstance(c, (list, tuple)) else [c] * n for c in cols]; fold = 0.0; shift = [0.0] * len(rings)
        for k in range(len(rings) - 2, -1, -1): fold += abs(rings[k + 1][1] - rings[k][1]); shift[k] = fold
        last = rings[-1][0]; out_n = []
        for i in range(n):
            a, b = last[i], last[(i + 1) % n]; L = math.dist(a, b) or 1; out_n.append(((b[1] - a[1]) / L, -(b[0] - a[0]) / L))
        for k in range(len(rings) - 1):
            p, q = rings[k][0], rings[k + 1][0]
            for i in range(n):
                j = (i + 1) % n; (nx, ny), s, t = out_n[i], shift[k], shift[k + 1]
                uv = [(x + nx * d + at[0], y + ny * d + at[1]) for (x, y), d in ((p[i], s), (p[j], s), (q[j], t), (q[i], t))]
                self.face(out, [ids[k][i], ids[k][j], ids[k + 1][j], ids[k + 1][i]], mat, [cols[k][i], cols[k][j], cols[k + 1][j], cols[k + 1][i]], uv, fr.flip)
        if cap: self.face(out, list(ids[-1]), mat, list(cols[-1]), [(x + at[0], y + at[1]) for x, y in last], fr.flip)

    def slab(self, fr, poly, h0, h, bevel, mat, col, segs=2, wear=None, hole=0.0, floor=None, fine=False, at=(0.0, 0.0), rim=0.0):
        """A plate standing on the plane, from height h0 to h, its top edge rounded. wear: colour of the rounded edge;
        rim: how far it fades into the plate. hole: a frame this wide round an opening that goes down to `floor`.
        -> False when the outline is too small for it."""
        base, top = poly.ring(h0), poly.ring(h, bevel + rim + hole)
        if h0 == 0: h0 = -fr.dev
        if not base or not top or not poly.ring(h, bevel): return False
        edge = wear or col; rings, cols = [(base, h0)], [col]
        for k in range(segs + 1):
            a = math.pi / 2 * k / segs; z = h - bevel + bevel * math.sin(a); r = poly.ring(z, bevel * (1 - math.cos(a)))
            if not r: return False
            rings.append((r, z)); cols.append(edge if k else col)
        if rim: rings.append((poly.ring(h, bevel + rim), h)); cols.append(col)
        if hole:
            for inset, z, c in ((hole - bevel, h, edge), (hole, h - bevel, edge), (hole, floor or h0, col)):
                r = poly.ring(h, bevel + rim + inset)
                if not r: return False
                rings.append((r, z)); cols.append(c)
        self.loft(self.full, fr, rings, mat, cols, cap=not hole, at=at)
        if not fine:
            low = [(base, h0), (poly.ring(h), h)]
            if hole: r = poly.ring(h, bevel + rim + hole); low += [(r, h), (r, floor or h0)]
            self.loft(self.light, fr, low, mat, [col] * len(low), cap=not hole, at=at)
        return True

    def tube(self, path, r, mat, col, segs=8, ends=True, fine=False, radii=None):
        """A round pipe through points in space; radii: one per point instead of r."""
        for out, m in ((self.full, segs), (self.light, max(segs // 2, 4))):
            if out is self.light and fine: continue
            rings = []; n = len(path); side = None
            for i, p in enumerate(path):
                t = (path[min(i + 1, n - 1)] - path[max(i - 1, 0)]).normalized()
                if side is None: side = t.orthogonal().normalized()
                side = (side - t * side.dot(t)).normalized(); up = t.cross(side); rr = radii[i] if radii else r
                rings.append(self.points(out, [p + (side * math.cos(2 * math.pi * k / m) + up * math.sin(2 * math.pi * k / m)) * rr for k in range(m)]))
            run = 0.0; w = 2 * math.pi * (r or max(radii)) / m
            for i in range(n - 1):
                L = (path[i + 1] - path[i]).length
                for k in range(m):
                    j = (k + 1) % m
                    self.face(out, [rings[i][k], rings[i][j], rings[i + 1][j], rings[i + 1][k]], mat, [col] * 4,
                              [(run, k * w), (run, (k + 1) * w), (run + L, (k + 1) * w), (run + L, k * w)])
                run += L
            if ends:
                for ring in (list(rings[0])[::-1], list(rings[-1])):
                    self.face(out, ring, mat, [col] * m, [(math.cos(2 * math.pi * k / m) * r, math.sin(2 * math.pi * k / m) * r) for k in range(m)])

    def lathe(self, o, axis, prof, segs, mat, cols, fine=False, close=True, mats=None, ref=None, squash=None):
        """A surface of revolution round an axis: prof [(along, radius)], cols per ring. The outside is on the left of
        the profile walked in order, so a wall can go out along the axis and come back inside. close: end with a disc."""
        axis = axis.normalized(); x = ((ref or axis.orthogonal()) - axis * (ref or axis.orthogonal()).dot(axis)).normalized(); y = axis.cross(x)
        kx, ky = squash or (1, 1)
        for out, m in ((self.full, segs), (self.light, max(segs // 2, 6))):
            if out is self.light and fine: continue
            ring = lambda d, r: self.points(out, [o + axis * d + (x * (kx * math.cos(2 * math.pi * k / m)) + y * (ky * math.sin(2 * math.pi * k / m))) * r for k in range(m)])
            rings = [ring(*p) for p in prof]; run = 0.0
            for i in range(len(prof) - 1):
                (d0, r0), (d1, r1) = prof[i], prof[i + 1]; L = math.hypot(d1 - d0, r1 - r0); w = 2 * math.pi * max(r0, r1, 1e-6) / m
                for k in range(m):
                    j = (k + 1) % m
                    self.face(out, [rings[i][k], rings[i][j], rings[i + 1][j], rings[i + 1][k]], mats[i] if mats else mat,
                              [cols[i], cols[i], cols[i + 1], cols[i + 1]], [(run, k * w), (run, (k + 1) * w), (run + L, (k + 1) * w), (run + L, k * w)])
                run += L
            if close:
                d, r = prof[-1]
                self.face(out, list(rings[-1]), mats[-1] if mats else mat, [cols[-1]] * m, [(math.cos(2 * math.pi * k / m) * r, math.sin(2 * math.pi * k / m) * r) for k in range(m)])

    def dome(self, fr, x, y, h, r, mat, col, segs=8):
        """A bolt head."""
        pts = lambda k: [(x + math.cos(2 * math.pi * i / segs) * r * k, y + math.sin(2 * math.pi * i / segs) * r * k) for i in range(segs)]
        self.loft(self.full, fr, [(pts(1), h - r * .1), (pts(1), h + r * .35), (pts(.62), h + r * .7)], mat, [col] * 3)


def bulge(me, p, f):
    """How far a face's corners lie off its plane, metres."""
    c, n = p.center, p.normal; return max(abs((me.vertices[v].co - c).dot(n)) for v in p.vertices) * f


def flatten(me, f, size):
    """Cut the bent faces into triangles, so a plate lies on what is there, and number the faces ('src')."""
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    bent = [bm.faces[p.index] for p in me.polygons if len(p.vertices) > 3 and bulge(me, p, f) > size * 1e-4]
    if bent: bmesh.ops.triangulate(bm, faces=bent, quad_method='SHORT_EDGE', ngon_method='BEAUTY')
    bm.to_mesh(me); bm.free(); me.update()
    me.attributes.new('src', 'INT', 'FACE').data.foreach_set('value', list(range(len(me.polygons))))


class Dresser:
    def __init__(self, me, names, nozzles, s, f, com, marks=(), armour=True):
        """me: the ship as built, before its bevel (build units, origin at its centre), painted; f: metres a unit;
        com: where that centre is in build coordinates; marks: the markings' outlines (points in metres);
        armour: plates all over, else a clean hull with a few props and simpler machinery."""
        self.armour = armour; self.sites = []
        self.me, self.names, self.s, self.f, self.com, self.nozzles = me, names, s, f, com, nozzles
        self.stamps = list(marks); self.seed = s['seed']; self.look = s.get('look'); self.st = STYLE.get(self.look, STYLE['regular']); st = self.st
        self.L = L = s['size']; self.sheet = Sheet(); self.plated = set(); self.sym = bool(s.get('symmetry_y'))
        self.S = .5 * (L / 7) ** .68 * st['size']       # plate size: about .5 m on a fighter, 2.4 m on a battleship
        self.T = .0017 * L; self.gap = .0011 * L * st['gap']; self.bv = .0006 * L * st['bevel']
        self.V = [v.co * f for v in me.vertices]; a = me.attributes
        self.part = [names[d.value] for d in a['addr'].data]; self.tag = [d.value for d in a['turret'].data]
        self.decal = [d.value for d in a['decal'].data] if a.get('decal') else [0] * len(me.polygons)
        col = me.color_attributes['Color'].data
        self.col = [Vector(col[p.loop_start].color[:3]) for p in me.polygons]
        self.edges = {}
        for p in me.polygons:
            if self.decal[p.index]: continue
            for k in p.edge_keys: self.edges.setdefault(k, []).append(p.index)
        self.metal = paint.hls(s['colors']['metal']) if 'metal' in s['colors'] else Vector((.16, .17, .18))
        self.dark = self.metal * .32
        self.accent = paint.hls(s['colors'].get('accent', paint.ACCENTS[0]))
        self.nose = max(v.x for v in self.V); self.tail = min(v.x for v in self.V)

    def rng(self, *key): return stream(self.seed, 'ultra|' + '|'.join(map(str, key)))

    def shade(self, col, p, amount):
        """Colour with soft blotches: dirt and faded paint, the same at the same place."""
        k = 7 / self.L ** .5; n = noise.fractal(Vector((p.x * k, abs(p.y) * k, p.z * k)), 1.0, 2.0, 3)
        return col * (1 + amount * max(min(n, .8), -1.0))

    # ---- what a face can carry ----
    def frame(self, p):
        """The frame of a face: x along the ship (across it on faces that look ahead or astern), y to its left."""
        n = p.normal.copy(); U = Vector((1, 0, 0)) if abs(n.x) < .8 else Vector((0, 1, 0))
        if n.y < -1e-3 and self.sym:                    # a mirrored face: the frame of its other half, mirrored
            m = Vector((n.x, -n.y, n.z)); U = (U - m * m.dot(U)).normalized()
            c = p.center * self.f
            return Frame(Vector((c.x, -c.y, c.z)), U, m.cross(U), m).mirrored()
        U = (U - n * n.dot(U)).normalized()
        return Frame(p.center * self.f, U, n.cross(U), n)

    def edge(self, p, a, b):
        """Mitre and gap along one edge of a face (point numbers a, b), from the face on its other side."""
        near = [q for q in self.edges.get((min(a, b), max(a, b)), ()) if q != p.index]
        if not near: return 0.0, self.gap / 2
        q = self.me.polygons[near[0]]; d = max(min(p.normal.dot(q.normal), 1), -1)
        if d > .9995: return 0.0, self.gap / 2
        t = min(math.tan(math.acos(d) / 2), 1.3)
        if p.normal.dot(q.center * self.f - self.V[a]) < 0: return t, self.gap / 2     # plates close round an outer corner
        return -t, self.gap + self.T * .5                                              # and keep off an inner one

    def outline(self, p, fr):
        """A face as a convex outline with its mitres, or None. A face on the centre line comes with its mirrored
        half (the mirror step cut every face there in two): `whole` remembers that half."""
        vs = list(p.vertices); n = len(vs); on = [abs(self.V[v].y) < 1e-4 for v in vs]
        pts = [self.V[v] for v in vs]; e = [self.edge(p, vs[i], vs[(i + 1) % n]) for i in range(n)]
        k = next((i for i in range(n) if on[i] and on[(i + 1) % n]), None); twin = None
        if self.sym and k is not None and abs(p.normal.y) < 1e-3:
            twin = next((q for q in self.edges[tuple(sorted((vs[k], vs[(k + 1) % n])))] if q != p.index and self.me.polygons[q].normal.dot(p.normal) > .9995
                         and abs(self.me.polygons[q].area - p.area) < .01 * p.area), None)
        if twin is not None:
            m = lambda v: Vector((v.x, -v.y, v.z)); r = [(k + 1 + i) % n for i in range(n)]       # from one centre point round to the other
            half, he = [pts[i] for i in r], [e[i] for i in r[:-1]]
            pts, e = half + [m(v) for v in half[-2:0:-1]], he + he[::-1]
        if fr.flip: pts, e = pts[::-1], e[-2::-1] + e[-1:]
        poly = Poly([fr.flat(v) for v in pts], [x[0] for x in e], [x[1] for x in e]).tidy()
        if poly is None or poly.area() <= 0: return self.half(p, fr) if twin is not None else None
        q = poly.pts; k = len(q)
        for i in range(k):
            a, b, c = q[i - 1], q[i], q[(i + 1) % k]
            if (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]) < -1e-6: return self.half(p, fr) if twin is not None else None
        if twin is not None: self.whole[p.index] = twin
        return poly

    def half(self, p, fr):
        sym, self.sym = self.sym, False
        try: return self.outline(p, fr)
        finally: self.sym = sym

    def halves(self, p, fr, poly):
        """A face across the centre line in three: a middle strip and two mirrored halves -> [(frame, outline, strip)]."""
        ny, c0 = (fr.U.y, fr.V.y), fr.o.y; ys = [c0 + ny[0] * x + ny[1] * y for x, y in poly.pts]; w = max(ys)
        if not self.sym or min(ys) > -1e-3 or max(ys) < 1e-3 or abs(min(ys) + w) > .02 * w: return [(fr, poly, False)]
        c = min(max(w * .26, self.S * .3), self.S * .75); out = []
        if w < 1.6 * c: return [(fr, poly, True)]
        half = poly.clip(-ny[0], -ny[1], c0 - c, self.gap / 2)
        mid = poly.clip(ny[0], ny[1], c - c0, self.gap / 2); mid = mid and mid.clip(-ny[0], -ny[1], c + c0, self.gap / 2)
        if half: out += [(fr, half, False), (fr.mirrored(), half, False)]
        if mid: out.append((fr, mid, True))
        return out

    def hits(self, fr, poly, h):
        """What stands in the way of a plate h high: per face of the ship that would run through it, its footprint on
        the plane and the way it faces there."""
        z0 = max(h * .06, fr.dev * 1.1); lo, hi = poly.ring(z0), poly.ring(h * 1.08)
        if not lo or not hi: return []
        n = len(lo); pts = [fr.at(x, y, z0) for x, y in lo] + [fr.at(x, y, h * 1.08) for x, y in hi]
        faces = [list(range(n)), list(range(n, 2 * n))] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
        near = {b for _, b in BVHTree.FromPolygons(pts, faces, epsilon=0.0).overlap(self.tree)}
        cx, cy = poly.centre()
        for x, y in [(cx, cy)] + [((x + cx) / 2, (y + cy) / 2) for x, y in hi]:
            _, _, i, _ = self.tree.ray_cast(fr.at(x, y, h * 1.05), -fr.N, h * 1.05 - z0)
            if i is not None: near.add(i)
        out = []
        for i in sorted(near):
            q = [Vector(self.solid.co[v]) - fr.o for v in self.solid_polys[i]]; q = [(v.dot(fr.U), v.dot(fr.V), v.dot(fr.N)) for v in q]; foot = []
            for a, b in zip(q, q[1:] + q[:1]):                      # the part of it within the plate's height
                if 0 <= a[2] <= h * 1.1: foot.append(a[:2])
                for z in (0, h * 1.1):
                    if (a[2] - z) * (b[2] - z) < 0: t = (z - a[2]) / (b[2] - a[2]); foot.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
            N = Vector(self.solid_n[i])
            if foot: out.append((foot, N.dot(fr.U), N.dot(fr.V)))
        return out or [([(cx, cy)], 0.0, 0.0)] if near else []

    def fit(self, fr, poly, h, depth=0):
        """The outline cut round whatever stands on it, along its walls -> the clear pieces."""
        poly = poly.blunt(4 * self.gap)
        if poly.width() < self.least: return []
        walls = self.hits(fr, poly, h)
        if not walls: return [poly]
        if depth >= 7: return []
        best = None; k = self.gap * .6
        for foot, nx, ny in walls:                                  # the wall that leaves the largest piece in front of it
            L = math.hypot(nx, ny)
            if L < .3: continue
            nx, ny = nx / L, ny / L; c = max(nx * x + ny * y for x, y in foot) + k
            a, b = poly.clip(-nx, -ny, -c, self.gap / 2), poly.clip(nx, ny, c, self.gap / 2)
            if a and b and a.width() > self.least and (best is None or a.area() > best[0]): best = (a.area(), a, b)
        if best: return self.fit(fr, best[1], h, depth + 1) + self.fit(fr, best[2], h, depth + 1)
        X0, X1, Y0, Y1 = poly.box(); n, c = ((1, 0), (X0 + X1) / 2) if X1 - X0 > Y1 - Y0 else ((0, 1), (Y0 + Y1) / 2)
        if poly.width() < 2 * self.least: return []
        return [p for q in (poly.clip(*n, c, self.gap / 2), poly.clip(-n[0], -n[1], -c, self.gap / 2)) if q for p in self.fit(fr, q, h, depth + 2)]

    def cells(self, poly, size, r, along=False, slant=0.0, depth=0):
        """The outline cut into plates of about `size`, by cuts across its longer side, some slanted. A wedge (a triangle
        or nearly one) is cut across its length only: cuts both ways left a trail of shards along its long edge."""
        x0, x1, y0, y1 = poly.box(); w, h = x1 - x0, y1 - y0; wedge = not along and poly.area() < .68 * w * h; tall = w < h
        if (max(w, h) * .75 if wedge else max(w, h * (.8 if along else 1))) <= size * r.uniform(.8, 1.9) or depth > 14: return [poly]
        if wedge: slant = 0.0
        ax = int(tall) if wedge else 0 if along or w > h * r.uniform(.7, 1.5) else 1; t = r.choice((.34, .4, .5, .5, .6, .66))
        tilt = r.choice((-1, 1)) * r.choice((.3, .5, 1.0)) if r.random() < slant and min(w, h) > .5 * size else 0.0
        for lean in ((tilt, 0.0) if tilt else (0.0,)):
            n = Vector((1, lean) if ax == 0 else (lean, 1)).normalized(); c = n.x * (x0 + t * w if ax == 0 else (x0 + x1) / 2) + n.y * ((y0 + y1) / 2 if ax == 0 else y0 + t * h)
            a, b = poly.clip(n.x, n.y, c, self.gap / 2), poly.clip(-n.x, -n.y, -c, self.gap / 2)
            if a and b and min(a.width(), b.width()) > max(.26 * size, self.least):
                return self.cells(a, size, r, along, slant, depth + 1) + self.cells(b, size, r, along, slant, depth + 1)
        return [poly]

    # ---- pieces ----
    def plate(self, fr, poly, r, col, h, mat=M.hull, plainly=False, scale=1.0):
        st = self.st; b = self.bv * scale; tone = (1 + st['tone'] * (2 * r.random() - 1)) * (st['odd'] if not plainly and r.random() < .09 else 1); at = (r.uniform(0, TILE_M), r.uniform(0, TILE_M))
        if not plainly and r.random() < st['cut'] and len(poly.pts) == 4 and poly.width() > 6 * self.gap:
            i = r.randrange(4)
            if not any(poly.m[j] for j in (i, i - 1)): poly = poly.cut_corner(i, poly.width() * r.uniform(.16, .34))
        x, y = poly.centre(); base = self.shade(col * tone, fr.at(x, y), st['grime'])
        worn = base.lerp(STEEL, st['wear'] * r.uniform(.15, .75)) if st['wear'] else base
        ok = self.sheet.slab(fr, poly, 0.0, h, b, mat, base, st['segs'] if self.armour else 1, wear=worn, rim=b * 2.5 if self.armour else 0.0, at=at) or \
            self.sheet.slab(fr, poly, 0.0, h, b * .5, mat, base, 1, wear=worn, at=at)
        if not ok or plainly: return ok
        w = poly.width()
        if r.random() < st['double'] and w > .5 * self.S:                      # a second, smaller plate on it
            q = poly.ring(0, w * r.uniform(.1, .2))
            if q: self.sheet.slab(fr, plain(q), h, h + self.T * r.uniform(.3, .6), b, mat, base * r.uniform(.9, 1.08), 1, wear=worn, at=at)
        elif r.random() < st['bolts'] and w > 12 * self.gap:
            q = poly.ring(h, self.gap * 2.2 + b)
            for x, y in q or (): self.sheet.dome(fr, x, y, h, self.gap * .75, mat, base.lerp(STEEL, .35))
        return True

    def machine(self, fr, poly, r, h, size=None, col=None):
        """Machinery on the open plane: boxes, pipes and ribs, dark, no higher than h."""
        size = size or self.S * (.34 if self.armour else .5); metal = col or self.metal; sh = self.sheet; sides = 8 if self.armour else 6
        for q in self.cells(poly, size, r):
            k = r.random(); w = q.width(); x0, x1, y0, y1 = q.box(); c = metal * r.uniform(.45, 1.15)
            if k < .55 or w < 5 * self.gap:
                top = h * r.uniform(.3, 1); b = min(self.bv * .8, top * .3, w * .1)
                if sh.slab(fr, q, 0.0, top, b, M.hull_dark, c, 1, wear=c.lerp(STEEL, .2)) and r.random() < .35 and w > 6 * self.gap and self.armour:
                    i = q.ring(0, w * .24)
                    if i: sh.slab(fr, plain(i), top, min(top + h * .35, h * 1.05), b, M.hull_dark, c * 1.3, 1, fine=True)
            elif k < .78:                                                       # pipes along it, bent down into the floor
                ax = 0 if x1 - x0 > y1 - y0 else 1; lo, hi = (y0, y1) if ax == 0 else (x0, x1)
                n = max(1, min(4, int((hi - lo) / (h * 1.3)))); step = (hi - lo) / n; rr = min(step * .36, h * .42); tint = metal * r.uniform(.7, 1.6)
                for i in range(n):
                    v = lo + (i + .5) * step; s = q.span(1 - ax, v)
                    if not s or s[1] - s[0] < 6 * rr: continue
                    a, b = s[0] + 2 * rr, s[1] - 2 * rr; P = (lambda u, z: fr.at(u, v, z)) if ax == 0 else (lambda u, z: fr.at(v, u, z))
                    sh.tube([P(a - rr, -rr * .4), P(a - rr * .6, rr), P(a, rr * 1.4), P(b, rr * 1.4), P(b + rr * .6, rr), P(b + rr, -rr * .4)], rr, M.hull_dark, tint, sides, ends=False)
                    for t in (.25, .75) if self.armour else ():
                        u = a + (b - a) * t; sh.tube([P(u - rr * .35, rr * 1.4), P(u + rr * .35, rr * 1.4)], rr * 1.25, M.hull_dark, metal * .6, 8, fine=True)
            elif k < .93: self.slats(fr, q, r, h * .75, c)

    def slats(self, fr, poly, r, h, col, axis=None, most=999):
        """Slanted louvres across the outline, all at one pitch, at most so many."""
        x0, x1, y0, y1 = poly.box(); ax = (0 if x1 - x0 > y1 - y0 else 1) if axis is None else axis      # the slats' own direction is the other axis
        lo, hi = (x0, x1) if ax == 0 else (y0, y1); pitch = max(h * 1.15, self.gap * 2.2, (hi - lo) / most); n = max(2, int((hi - lo) / pitch)); step = (hi - lo) / n
        for i in range(n):
            u = lo + i * step + step * .12; w = step * .62; s0, s1 = poly.span(ax, u + .01 * w), poly.span(ax, u + w)
            if not s0 or not s1: continue
            a, b = max(s0[0], s1[0]) + self.gap * .4, min(s0[1], s1[1]) - self.gap * .4
            if b - a < h: continue
            for out in (self.sheet.full, self.sheet.light):
                P = (lambda q, v, z: fr.at(q, v, z)) if ax == 0 else (lambda q, v, z: fr.at(v, q, z)); fl = fr.flip != (ax == 1)
                ids = self.sheet.points(out, [P(u, a, 0), P(u, b, 0), P(u + w * .25, a, h), P(u + w * .25, b, h), P(u + w, a, h * .25), P(u + w, b, h * .25)])
                q = lambda *c: [ids[j] for j in c]; L = b - a; cs = [col * .5, col * .5, col, col]
                self.sheet.face(out, q(1, 0, 2, 3), M.hull_dark, cs, [(L, 0), (0, 0), (0, h), (L, h)], fl)
                self.sheet.face(out, q(3, 2, 4, 5), M.hull_dark, [col, col, col * .6, col * .6], [(L, 0), (0, 0), (0, w), (L, w)], fl)

    def vent(self, fr, poly, r, col, h):
        w = poly.width(); frame = min(max(w * .13, 2.2 * self.gap), .1 * self.S + 2 * self.gap); base = self.shade(col, fr.at(*poly.centre()), self.st['grime'])
        if not self.sheet.slab(fr, poly, 0.0, h * 1.12, self.bv, M.hull, base, self.st['segs'], wear=base.lerp(STEEL, self.st['wear'] * .5), hole=frame, floor=0.0): return False
        q = poly.ring(0, frame + self.bv)
        if q: self.slats(fr, plain(q), r, h * .85, self.metal * .7 if self.look != 'sovereign' else base * .5, most=24 if self.armour else 9)
        return True

    def hatch(self, fr, poly, r, col, h):
        """A plate with a door a crew member fits through (a service door on a fighter)."""
        if not self.plate(fr, poly, r, col, h, plainly=True): return False
        q = poly.ring(0, self.gap * 3)
        if not q: return True
        x, y = poly.centre(); w = min(max(.04 * self.L, .22), .85); d = min(w * 1.7, 1.7); x0, x1, y0, y1 = plain(q).box()
        if (x1 - x0) < (y1 - y0): w, d = d, w
        k = min(1, (x1 - x0) * .8 / d, (y1 - y0) * .8 / w); d, w = d * k, w * k; e = min(self.T * .5, .05); sh = self.sheet
        o = rect(x, y, d, w)
        for i in (3, 2, 1, 0): o = o.cut_corner(i, min(w, d) * .2)
        rim = min(w, d) * .09; tone = col * r.uniform(.85, 1.1)
        if not sh.slab(fr, o, h, h + e, e * .3, M.hull, tone, 1, wear=tone.lerp(STEEL, .3), hole=rim, floor=h): return True
        i = o.ring(0, rim + e * .6)
        if i: sh.slab(fr, plain(i), h, h + e * .65, e * .25, M.hull, tone * .82, 1)
        for s in (-1, 1): sh.slab(fr, rect(x + s * d * .26, y + w * .5, d * .13, w * .12), h, h + e * 1.5, e * .3, M.hull_dark, self.metal, 1, fine=True)
        sh.tube([fr.at(x - d * .12, y - w * .22, h + e * .5), fr.at(x - d * .12, y - w * .22, h + e * 1.6), fr.at(x + d * .12, y - w * .22, h + e * 1.6), fr.at(x + d * .12, y - w * .22, h + e * .5)],
                e * .28, M.hull_dark, STEEL * .7, 6, ends=False, fine=True)
        return True

    def equip(self, fr, poly, r, col, h):
        """A plate with a bank of service boxes on it."""
        if not self.plate(fr, poly, r, col, h, plainly=True): return False
        q = poly.ring(0, self.gap * 3)
        if not q: return True
        x0, x1, y0, y1 = plain(q).box(); w, d = min((x1 - x0) * r.uniform(.6, .85), 1.1 * self.S), min((y1 - y0) * r.uniform(.45, .7), .6 * self.S); x, y = (x0 + x1) / 2, (y0 + y1) / 2
        bank = rect(x, y, w, d); g, self.gap = self.gap, min(self.gap, .06 * min(w, d))
        try: boxes = self.cells(bank, max(w, d) * .3, r, along=w > d)                   # a bank of them, side by side
        finally: self.gap = g
        for b in boxes:
            z = h + self.T * r.choice((.45, .8, 1.2)); c = self.metal * r.uniform(.7, 1.2) if r.random() < .6 else col * r.uniform(.75, .95)
            self.sheet.slab(fr, b, h, z, min(self.bv, .1 * b.width()), M.hull, c, 1, wear=c.lerp(STEEL, .3))
        return True

    def thrusters(self, fr, poly, r, col, h):
        """An attitude thruster block: four small bells round a low housing."""
        if not self.plate(fr, poly, r, col, h, plainly=True): return False
        x, y = poly.centre(); q = poly.ring(0, self.gap * 2); k = plain(q).width() if q else 0; a = min(.012 * self.L, k * .42); sh = self.sheet
        if a < 4 * self.gap: return True
        o = rect(x, y, a * 1.25, a * 1.25)
        for i in (3, 2, 1, 0): o = o.cut_corner(i, a * .36)
        sh.slab(fr, o, h, h + a * .3, a * .09, M.hull, col * .8, 2, wear=col.lerp(STEEL, .3))
        for ux, uy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ax = (fr.U * ux + fr.V * uy) * .82 + fr.N * .57; p = fr.at(x + ux * a * .28, y + uy * a * .28, h + a * .2); d = self.metal; b = a * .17
            prof = [(0, b * .75), (a * .2, b * .8), (a * .42, b * 1.3), (a * .42, b * 1.08), (a * .16, b * .5)]
            sh.lathe(p, ax, prof, 16, M.hull_dark, [d, d * 1.3, d * .8, d * .35, d * .1])
        return True

    # ---- the ship ----
    def layout(self):
        """The faces to dress and their outlines. Edges no plate covers get the ship's bevel (edge weight), the others
        stay sharp: the plates over them have edges of their own, and a bevel would bend the face under them."""
        self.least = 3.4 * self.gap; self.todo = []; self.whole = {}; done = set(); me = self.me
        for p in me.polygons:
            n = self.part[p.index]; kind = paint._part(n); mat = p.material_index; tag = self.tag[p.index]; head = tag % 2 == 1 if tag > 0 else kind in GUNS
            if p.index in done or self.decal[p.index] or mat not in (M.hull, M.hull_dark, M.hull_lights) or kind in SOLID or tag < 0 or (tag > 0 and not head): continue
            fr = self.frame(p); fr.dev = bulge(me, p, self.f); poly = self.outline(p, fr)
            if p.index in self.whole: done.add(self.whole[p.index])
            if poly is None: continue
            clean = not self.armour and not head and mat != M.hull_dark
            if clean and (mat != M.hull or kind not in PROPS_ON): continue
            for fr2, q, strip in self.halves(p, fr, poly) if not head else [(fr, poly, False)]:
                if q.width() < self.least * (.8 if head else 1): continue
                c = fr2.at(*q.centre()); r = self.rng(n, round(c.x, 2), round(abs(c.y), 2), round(c.z, 2), round(fr2.N.z, 2))
                if clean: self.sites.append((p.index, fr2, q, strip, r, kind)); continue
                self.todo.append((p.index, fr2, q, strip, r, kind, head))
        under = {i for t in self.todo if me.polygons[t[0]].material_index != M.hull_dark for i in (t[0], self.whole.get(t[0], t[0]))}
        near = {v for i in under for v in me.polygons[i].vertices}; w = []      # a bevel that ends at such a corner throws spikes
        for e in me.edges:
            f = self.edges.get(e.key, ()); a = me.polygons[f[0]].normal.angle(me.polygons[f[1]].normal, 0) if len(f) == 2 else 0
            w.append(1.0 if a > math.radians(30) and not near.intersection(e.vertices) else 0.0)
        me.attributes.new('bevel_weight_edge', 'FLOAT', 'EDGE').data.foreach_set('value', w)

    def dress(self, solid):
        """Dress every face worth it. solid: the bevelled ship (Soup, metres) that the pieces must not run into."""
        self.solid = solid; self.solid_polys = solid.polys(); self.solid_n = solid.normals()[0].tolist(); own = [p.tolist() for p in self.solid_polys]
        self.tree = BVHTree.FromPolygons(solid.co.tolist(), own, epsilon=0.0)
        self.marks = BVHTree.FromPolygons([v for m in self.stamps for v in m], [list(range(k, k + len(m))) for m, k in zip(self.stamps, np.cumsum([0] + [len(m) for m in self.stamps]).tolist())], epsilon=0.0) if self.stamps else None
        self.stamped = np.array([v for m in self.stamps for v in m], np.float64).reshape(-1, 3)
        sides = []
        for i, fr, poly, strip, r, kind, head in self.todo:
            self.sheet.tag = self.tag[i]; col = self.col[i]; mat = self.me.polygons[i].material_index
            if head: self.turret_face(i, fr, poly, r, col, mat)
            elif mat == M.hull_dark: self.dark_face(i, fr, poly, r)
            elif mat == M.hull_lights: self.window_face(i, fr, poly, r, col, kind)
            else: sides += self.hull_face(i, fr, poly, strip, r, col, kind)
        self.sheet.tag = 0
        if self.armour: self.finish_cells(sides)
        else: self.props()
        self.sheet.tag = 0
        self.engines(); self.sheet.src = COCKPIT; self.cockpit(); self.sheet.src = -1
        return self.sheet

    def hull_face(self, i, fr, poly, strip, r, col, kind):
        """Plates over a painted face -> its cells, built later (finish_cells) when the thruster blocks are placed."""
        st = self.st; size = self.S * {'nac': 1.1, 'blt': 1.5, 'wing': .8, 'brg': .9, 'cpt': .5}.get(kind, 1.0); out = []; slant = 0 if kind == 'brg' else st['slant']      # slanted cuts leave shards on a bridge's narrow walls
        self.plated.update((i, self.whole.get(i, i)))
        regions = [(poly, 1.0)] if strip else [(q, r.choices((1.9, 1.05, .52), st['mix'])[0]) for q in self.cells(poly, size * 2.6, r, slant=slant)]
        for q in (c for region, k in regions for c in self.cells(region, size * k, r, along=strip, slant=0 if strip else slant * .6)):
            k = r.random(); lv = r.random(); h = 1.0
            for x, share in st['levels']:
                if lv < share: h = x; break
                lv -= share
            for c in self.fit(fr, q, self.T * 1.6 if h > 1.4 else self.T * 1.12):
                out.append([fr, c, r.random(), h * self.T, col, kind, k, strip, r.getrandbits(48)])
        return out

    def marked(self, fr, poly):
        """Does a marking lie over this cell? Its plate then keeps the plain height, with nothing on it."""
        if not self.marks: return False
        q = poly.ring(0); n = len(q or ()); d = self.L * .004
        if not n: return False
        pts = [fr.at(x, y, z) for z in (-d, d) for x, y in q]
        faces = [list(range(n)), list(range(n, 2 * n))] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
        if BVHTree.FromPolygons(pts, faces, epsilon=0.0).overlap(self.marks): return True
        if self.marks.ray_cast(fr.at(*poly.centre(), d), -fr.N, 2 * d)[0] is not None: return True
        p = self.stamped - np.array(fr.o); x, y, z = p @ np.array(fr.U), p @ np.array(fr.V), p @ np.array(fr.N); inside = np.abs(z) < d   # a small one wholly inside
        for (ax, ay), (bx, by) in zip(q, q[1:] + q[:1]): inside &= (bx - ax) * (y - ay) - (by - ay) * (x - ax) > 0
        return bool(inside.any())

    def jets_at(self): return self.nose - .24 * self.L, self.tail + .16 * self.L

    def seat(self, fr, poly, x, y, w, d):
        """A place for a prop: a w x d rectangle round a point of a face, along the ship, down to .4 of that size where
        the face is narrow, on bare hull clear of markings and of whatever stands there -> its outline and the hull's colour there, or None."""
        edge = .1 * self.S / self.st['size']
        for k in (1, .85, .7, .58, .48, .4):
            q = rect(x, y, w * k, d * k); room = rect(x, y, w * k + edge, d * k + edge)
            if any((b[0] - a[0]) * (v[1] - a[1]) - (b[1] - a[1]) * (v[0] - a[0]) < 0 for a, b in zip(poly.pts, poly.pts[1:] + poly.pts[:1]) for v in room.pts): continue
            z = 4 * self.T; flat = True
            for a, b in room.pts + [(x, y)]:
                _, _, i, hit = self.tree.ray_cast(fr.at(a, b, z), -fr.N, 2 * z); flat = flat and hit is not None and abs(hit - z) < max(fr.dev, .1 * self.T)
            if flat and not self.hits(fr, room, z) and not self.marked(fr, room): return q, self.col[self.solid.src[i]]
        return None

    def props(self):
        """A clean hull's few pieces: a thruster block near bow and stern, then hatches, vents and service boxes in the
        faction's shares, kept apart. Chosen on one side and set on the other too where that is free."""
        st = self.st; S = self.S / st['size']; spots = []; taken = []; L = self.L    # props of one size in every faction
        for i, fr, poly, strip, r, kind in self.sites:
            if self.sym and fr.at(*poly.centre()).y < -1e-3: continue
            x0, x1, y0, y1 = poly.box(); nx, ny = max(1, int((x1 - x0) / (.7 * S))), max(1, int((y1 - y0) / (1.2 * S)))
            for k in range(nx * ny):
                x = x0 + (x1 - x0) * (k % nx + r.uniform(.3, .7)) / nx; y = y0 + (y1 - y0) * (k // nx + (.5 if ny < 3 else r.uniform(.35, .65))) / ny
                if strip: p = fr.at(x, y); x, y = fr.flat(Vector((p.x, 0, p.z)))
                spots.append((fr, poly, x, y, r.random(), strip, kind))
        def put(want, score, w, d, build):
            for u, k in sorted((score(*c), n) for n, c in enumerate(spots) if want(*c)):
                fr, poly, x, y, _, strip, kind = spots[k]; p = fr.at(x, y)
                if any((p - t).length < 2.2 * S for t in taken): continue
                if self.seat(fr, poly, x, y, w, d) is None: continue
                other = fr.mirrored() if self.sym and not strip else None; key = self.rng('prop', round(p.x, 2), round(p.y, 2), round(p.z, 2)).getrandbits(48)
                taken.append(p)
                for f in (fr, other):
                    free = f and self.seat(f, poly, x, y, w, d)
                    if free: build(f, free[0], random.Random(key), free[1], self.T)
                return True
            return False
        a = .036 * L
        for t in self.jets_at():
            put(lambda fr, poly, x, y, u, strip, kind: kind == 'spine' and fr.N.y > .55 and abs(fr.at(x, y).x - t) < .14 * L, lambda fr, poly, x, y, *c: abs(fr.at(x, y).x - t), a, a, self.thrusters)
        door = min(max(.04 * L, .22), .85); r = self.rng('props')
        kinds = {'vent': (S * 1.1, S * .5, self.vent, self.tail + .3 * L), 'hatch': (door * 2.3, door * 1.5, self.hatch, self.nose - .4 * L), 'kit': (S * 1.0, S * .7, self.equip, None)}
        for _ in range(round((2.5 + L / 6) * st['props'])):
            first = r.choices(list(kinds), [st[k] for k in kinds])[0]
            for name in [first] + [k for k in kinds if k != first]:             # no room for that one: another
                w, d, build, aim = kinds[name]
                if put(lambda fr, poly, x, y, u, strip, kind: name != 'hatch' or (kind == 'spine' and fr.N.y > .3), lambda fr, poly, x, y, u, *c: u + (abs(fr.at(x, y).x - aim) / L if aim is not None else 0), w, d, build): break

    def finish_cells(self, cells):
        st = self.st; free = []
        for c in cells: c.append(self.marked(c[0], c[1]))
        for c in cells:                                             # thruster blocks: broadside, near bow and stern
            fr, q = c[:2]; p = fr.at(*q.centre())
            if not c[-1] and c[5] == 'spine' and abs(fr.N.y) > .55 and q.width() > .5 * self.S and p.y > 0: free.append((p, c))
        jets = []
        for x in self.jets_at():
            best = min(free, key=lambda t: (round(abs(t[0].x - x), 2), round(t[0].z, 2)), default=None)
            if best and abs(best[0].x - x) < .14 * self.L: jets.append(best[0])
        for fr, q, u, h, col, kind, k, strip, key, marked in cells:
            r = random.Random(key); p = fr.at(*q.centre()); w = q.width(); big = w > .62 * self.S
            if marked: self.plate(fr, q, r, col, self.T, plainly=True); continue
            if any(abs(p.x - j.x) < .02 * self.S and abs(abs(p.y) - j.y) < .02 * self.S and abs(p.z - j.z) < .02 * self.S for j in jets):
                self.thrusters(fr, q, r, col, self.T); continue
            mech = st['mech'] * (4 if strip and self.look != 'sovereign' else 1); edge = 0.0; done = False
            if big and kind != 'cpt':
                for name, share in (('vent', st['vent']), ('mech', mech), ('hatch', st['hatch']), ('kit', st['kit'])):
                    edge += share
                    if k < edge:
                        if name == 'vent': done = self.vent(fr, q, r, col, self.T)
                        elif name == 'hatch': done = self.hatch(fr, q, r, col, h)
                        elif name == 'kit': done = self.equip(fr, q, r, col, h)
                        else:                                                   # an open bay of machinery inside a low frame
                            f = max(2.4 * self.gap, .06 * w); done = self.sheet.slab(fr, q, 0.0, self.T, self.bv, M.hull, col * .92, 1, wear=col.lerp(STEEL, st['wear'] * .5), hole=f, floor=0.0)
                            i = q.ring(0, f + self.bv + self.gap)
                            if done and i: self.machine(fr, plain(i), r, self.T * .95)
                        break
            if not done: self.plate(fr, q, r, col, h)

    def window_face(self, i, fr, poly, r, col, kind):
        """Armour between the rows of windows, which then sit in slots. The rows are 1 m apart from the ship's origin
        (the texture's window band, textures/make_textures.BAND)."""
        if kind == 'brg' or abs(fr.N.z) > .6: return
        nx, ny, c = fr.U.z, fr.V.z, fr.o.z; zs = [c + nx * x + ny * y for x, y in poly.pts]
        for k in range(math.floor(min(zs)) - 1, math.ceil(max(zs)) + 1):       # between the band of deck k - 1 and that of deck k
            q = poly.clip(nx, ny, k + .33 - c, 0.0); q = q and q.clip(-nx, -ny, -(k - .33 - c), 0.0)
            if not q or q.width() < self.least: continue
            for cell in self.cells(q, self.S, r, along=True):
                for p in self.fit(fr, cell, self.T * .75): self.plate(fr, p, r, col, self.T * .7, plainly=True, scale=.7)

    def dark_face(self, i, fr, poly, r):
        """Machinery on dark faces: the floors of recesses and the plates behind the engines."""
        w = poly.width(); c = fr.at(*poly.centre()); inner = poly.ring(0, self.gap)
        if not inner: return
        up = self.tree.ray_cast(c + fr.N * self.T * .3, fr.N, self.S)[3]; h = min(self.T * 1.1, w * .3, (up or 9) * .6)
        x0, x1, y0, y1 = poly.box(); long = max(x1 - x0, y1 - y0) / max(min(x1 - x0, y1 - y0), 1e-6)
        if h < self.gap: return
        if long > 3.2 and w < .5 * self.S and not self.hits(fr, poly, h): return self.slats(fr, plain(inner), r, h * .8, self.metal * .5, axis=1 if x1 - x0 > y1 - y0 else 0)
        for q in self.cells(plain(inner), self.S * .75, r):
            for p in self.fit(fr, q, h): self.machine(fr, p, r, h)

    def turret_face(self, i, fr, poly, r, col, mat):
        """Thin armour on a turret's housing: a few plates of nearly one colour (many in many tones read as brickwork)."""
        t, g, b, S = self.T, self.gap, self.bv, self.S; k = .5; st = self.st; self.st = {**st, 'tone': st['tone'] * .4, 'odd': 1}
        self.T, self.gap, self.bv, self.S = t * k, g * .6, b * k, S * (.8 if self.armour else .9); poly.g = [x * .6 for x in poly.g]
        try:
            for q in self.cells(poly, self.S, r, slant=.1):
                for p in self.fit(fr, q, self.T * 1.2): self.plate(fr, p, r, col, self.T * r.choice((1, 1, .7)), mat)
        finally: self.T, self.gap, self.bv, self.S, self.st = t, g, b, S, st

    # ---- engines ----
    def engines(self):
        """Petals round each nozzle, a flame holder in its throat."""
        from . import engines as E
        for z in self.nozzles:
            c = z['c'] - self.com
            if self.sym and z['c'].y < -1e-4: continue
            for side in ((1, -1) if self.sym and z['c'].y > 1e-4 else (1,)):
                m = lambda v: Vector((v.x, v.y * side, v.z)); self.nozzle(z, m(c) * self.f, m(z['n']), m(z['Y']), m(z['Z']), side < 0, E)

    def nozzle(self, z, c, n, Y, Z, flip, E):
        shape, prof, lip, mats = E.NOZZLES.get(z['style'], E.NOZZLES['bell']); f = self.f; R = z['R'] * f; ry, rz = z['ry'] * f, z['rz'] * f; bell = z['bell']
        out = [(a + b * bell, r) for a, b, r in prof[:lip + 1]]; sh = self.sheet; m = len(shape)
        def rad(d):                                                    # the shell's outer radius (share) at a distance from the plate
            for (d0, r0), (d1, r1) in zip(out, out[1:]):
                if min(d0, d1) <= d <= max(d0, d1) and d0 != d1: return r0 + (r1 - r0) * (d - d0) / (d1 - d0)
            return out[-1][1]
        def rim(s):                                                    # a point of the outline, s = 0..1 round it
            s = s % 1 * m; i = int(s); t = s - i; a, b = shape[i % m], shape[(i + 1) % m]; return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        if z['style'] == 'bell' or z['style'] == 'ring' or z['style'] == 'halo': rim = lambda s: (math.cos(math.pi / 2 + 2 * math.pi * s), math.sin(math.pi / 2 + 2 * math.pi * s))
        P = lambda s, d, r: (lambda q: c + n * (d * R) + Y * (q[0] * ry * r) + Z * (q[1] * rz * r))(rim(s))
        d1 = max(d for d, _ in out); d0 = d1 * .22; metal = self.metal; hot = Vector((.09, .1, .19)); straw = Vector((.34, .22, .11))
        small = R < .6 * max(q['R'] for q in self.nozzles) * f; parts = 1 if small else 3 if self.armour else 2          # a pod's little nozzles
        k = 12 if small else 16 if z['style'] == 'square' else 18; steps = [d0, d0 + (d1 - d0) * .3, d0 + (d1 - d0) * .7, d1 * .955]; tint = [metal * .8, metal * .75, metal.lerp(straw, .45), metal.lerp(hot, .75)]
        for i in range(k):                                             # petals: a slab each, a gap between them
            s0, s1 = (i + .1) / k, (i + .9) / k; across = [s0 + (s1 - s0) * j / parts for j in range(parts + 1)]; lift = .05 + (.018 if i % 2 else 0)
            for o, cols in ((sh.full, across), (sh.light, [s0, s1])):
                grid = []
                for a, d in enumerate(steps):
                    grid.append((sh.points(o, [P(s, d, rad(d) + lift * (1 if 0 < a < 3 else .7)) for s in cols]), sh.points(o, [P(s, d, rad(d) - .02) for s in cols])))
                w = 2 * math.pi * R / k / (len(cols) - 1); g = grid; fl = not flip
                q = lambda ids, cs, L: sh.face(o, ids, M.hull_dark, cs, [(0, 0), (w, 0), (w, L), (0, L)], fl)
                for a in range(3):
                    L = (steps[a + 1] - steps[a]) * R
                    for b in range(len(cols) - 1): q([g[a][0][b], g[a][0][b + 1], g[a + 1][0][b + 1], g[a + 1][0][b]], [tint[a], tint[a], tint[a + 1], tint[a + 1]], L)
                    q([g[a][1][0], g[a][0][0], g[a + 1][0][0], g[a + 1][1][0]], [tint[a] * .5, tint[a], tint[a + 1], tint[a + 1] * .5], L)
                    q([g[a][0][-1], g[a][1][-1], g[a + 1][1][-1], g[a + 1][0][-1]], [tint[a], tint[a] * .5, tint[a + 1] * .5, tint[a + 1]], L)
                for b in range(len(cols) - 1):
                    q([g[0][1][b], g[0][1][b + 1], g[0][0][b + 1], g[0][0][b]], [tint[0] * .5] * 4, .05 * R)
                    q([g[3][0][b], g[3][0][b + 1], g[3][1][b + 1], g[3][1][b]], [tint[3]] * 4, .05 * R)
        # flame holder: rings and struts, dark against the glow
        glow = next((j for j, v in mats.items() if v == 'glow'), len(prof) - 2); ga, gb, gr = prof[glow]; gd = ga + gb * bell + .04
        if z['style'] != 'halo':
            sh.src = THROAT
            for r in (gr * .92, gr * .5):
                t = .035; ring = [(gd - t, r - t), (gd + t, r - t), (gd + t, r + t), (gd - t, r + t), (gd - t, r - t)]
                sh.lathe(c, n, [(a * R, b * R) for a, b in reversed(ring)], 32 if self.armour else 24, M.hull_dark, [metal * .5] * 5, close=False, ref=Y, squash=(ry / R, rz / R))
            for i in range(6):
                a = 2 * math.pi * (i + .5) / 6; e = Y * (math.cos(a) * ry) + Z * (math.sin(a) * rz)
                sh.tube([c + n * (gd * R) + e * gr * .1, c + n * (gd * R) + e * (gr + .12)], .028 * R, M.hull_dark, metal * .45, 6)
            sh.src = -1

    # ---- cockpit ----
    def cockpit(self):
        """A fighter's canopy: metal frames round the panes and, behind the glass, a tub with a seat, consoles, lit
        screens and a pilot."""
        panes = [p for p in self.me.polygons if p.material_index == paint.CANOPY and self.part[p.index].startswith('cpt@')]
        if not panes or self.s.get('role') != 'fighter': return
        sh = self.sheet; pts = [self.V[v] for p in panes for v in p.vertices]
        framed = self.look == 'outlaw'                  # its panes already have frames (canopy part 'frame')
        done = set()
        for p in panes:
            if p.index in done: continue
            fr = self.frame(p); poly = self.outline(p, fr); done.add(self.whole.get(p.index))
            if poly is None: continue
            w = poly.width(); f = min(.035, w * .12)
            if framed or w < .06: continue
            poly.g = [0.0] * len(poly.g); poly.m = [max(m, 0) for m in poly.m]
            sh.slab(fr, poly, -.004, .012, .004, M.hull, self.metal * .9, 1, wear=self.metal.lerp(STEEL, .4), hole=f, floor=-.004)
        # the rim the glass stands on, which may slope with the deck: framed panes (corsair) share no edge with it
        glass = {p.index for p in panes}; rim = [self.V[v] for v in dict.fromkeys(v for p in panes for k in p.edge_keys for v in k if set(self.edges[k]) - glass)]
        z0 = min(v.z for v in rim); z1 = max(v.z for v in pts)
        if framed: rim = [v for v in rim if v.z < z0 + .25 * (z1 - z0)]
        x0, x1 = min(v.x for v in rim), max(v.x for v in rim); w = max(abs(v.y) for v in rim); mid = (x0 + x1) / 2; L = x1 - x0
        mean = lambda q: sum(v.z for v in q) / max(len(q), 1); back, front = mean([v for v in rim if v.x < x0 + .1 * L]), mean([v for v in rim if v.x > x1 - .1 * L])
        X = Vector((L, 0, front - back)).normalized(); N = Vector((-X.z, 0, X.x)); D = max(.42, (z1 - z0) * .9)
        fr = Frame(Vector((mid, 0, (front + back) / 2)) - N * D, X, Vector((0, 1, 0)), N); dark = Vector((.07, .075, .085)); grey = Vector((.2, .21, .225))
        # the tub: its walls face in
        top = [(-L / 2, -w), (L / 2, -w), (L / 2, w), (-L / 2, w)]; foot = [(x * .9, y * .72) for x, y in top]
        for o in (sh.full, sh.light):
            a, b = sh.points(o, [fr.at(x, y, D) for x, y in top]), sh.points(o, [fr.at(x, y, 0) for x, y in foot])
            for i in range(4):
                j = (i + 1) % 4; sh.face(o, [a[j], a[i], b[i], b[j]], M.hull_dark, [grey, grey, dark, dark], [(0, 0), (1, 0), (1, D), (0, D)])
            sh.face(o, list(b), M.hull_dark, [dark] * 4, foot)
        k = min(w / .36, 1.0); box = lambda x, y, z, dx, dy, dz, c, mat=M.hull_dark, fine=False: sh.slab(fr, rect(x, y, dx, dy), z, z + dz, min(dx, dy, dz) * .18, mat, c, 2, fine=fine)
        sx = -L * .16; seat = D - .1 * k                                     # the pilot's shoulders at the sill
        box(sx, 0, 0, .42 * k, .4 * k, seat * .42, grey * .8); box(sx - .22 * k, 0, 0, .12 * k, .4 * k, seat + .16 * k, grey * .7); box(sx - .2 * k, 0, seat + .14 * k, .1 * k, .2 * k, .16 * k, grey)
        for s in (-1, 1):
            box(sx + .1 * k, s * w * .56, 0, L * .5, w * .26, D * .72, grey * .9)
            for i in range(5): box(sx - .08 * k + i * .085 * k, s * w * .56, D * .72, .045 * k, w * .12, .012, Vector((1, 1, 1)) if i % 2 else grey * 2, M.glow_disc if i % 2 else M.hull_dark, True)
        px = min(L * .27, sx + .62 * k); box(px, 0, 0, .16 * k, w * 1.15, D * .86, grey * .8)                                  # instrument panel
        tilt = (N * .45 - X).normalized(); face = Frame(fr.at(px - .085 * k, 0, D * .7), Vector((0, -1, 0)), tilt.cross(Vector((0, -1, 0))), tilt)
        for y, ww in ((-.36, .26), (0, .34), (.36, .26)): sh.slab(face, rect(y * w * 1.1, 0, ww * w, .11 * k), 0, .012, .003, M.glow_disc, Vector((1, 1, 1)), 1)
        suit = Vector((.42, .4, .34)) if self.look != 'sovereign' else Vector((.7, .7, .72)); p = lambda x, y, z: fr.at(sx + x * k, y * k, seat + z * k)
        sh.tube([p(-.02, 0, -.34), p(-.03, 0, -.12), p(-.02, 0, .0), p(0, 0, .05)], .1 * k, M.hull, suit, 16, radii=[.13 * k, .17 * k, .15 * k, .06 * k])        # torso
        for s in (-1, 1): sh.tube([p(-.02, s * .16, -.02), p(.06, s * .21, -.17), p(.26, s * .13, -.2), p(.34, s * .08, -.16)], .05 * k, M.hull, suit * .9, 10)       # arms to the stick
        helmet = [( -.11, .045), (-.085, .09), (-.03, .122), (.03, .124), (.085, .094), (.115, .05), (.124, .006)]
        sh.lathe(p(.0, 0, .17), N, [(a * k, b * k) for a, b in helmet], 24, M.hull, [Vector((.85, .86, .88)).lerp(self.accent, .15 if i not in (3, 4) else .8) for i in range(7)])
        visor = [(-.03, .03), (-.01, .085), (.02, .1), (.04, .08), (.05, .02)]
        sh.lathe(p(.055, 0, .17), X + N * .1, [(a * k + .02 * k, b * k) for a, b in visor], 20, M.hull_dark, [Vector((.03, .03, .035))] * 5)


def bake(ob, segments):
    """The ship with its bevel applied where layout() left it, the modifier's own settings kept."""
    bv = ob.modifiers['Bevel']; keep = (bv.segments, bv.limit_method, bv.vertex_group, bv.profile)
    bv.segments, bv.limit_method, bv.profile = segments, 'WEIGHT', .5
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()), preserve_all_data_layers=True, depsgraph=bpy.context.evaluated_depsgraph_get())
    bv.segments, bv.limit_method, bv.vertex_group, bv.profile = keep
    return me
