"""Shared topology operations, stable face addresses and mesh measurements."""
import math
import bpy
import bmesh
from mathutils import Matrix, Vector
import spaceship_generator as sg


def reset_scene():
    """Remove every object and the data left behind (meshes, materials, images), so each ship starts clean
    and its materials keep their plain names (hull, not hull.003) in the exported GLB."""
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)

ROUND = 1                 # the ultra profile builds a ship again with this many times the sides on its round pieces

def sides(n):
    """Sides of a round piece (tube, nozzle, lamp, vessel). Square and triangular bars stay as they are, and a corner
    of the plain piece stays a corner of the rounder one, so both fill the same space."""
    return n * ROUND if n >= 6 else n

LAYER_TYPES = ('bool', 'color', 'float', 'float_color', 'float_vector', 'int', 'string')

def orient_edges(me):
    """Each edge of a Mesh from its lower point to its higher. canonical_order fixes the order of the edges but can't
    turn one round in a BMesh, and the bevel leaves the direction to memory order; Decimate (the hull LODs) breaks
    ties by it, so the far LODs of some ships changed from run to run."""
    import array
    ev = array.array('i', [0]) * (2 * len(me.edges)); me.edges.foreach_get('vertices', ev)
    for i in range(0, len(ev), 2):
        if ev[i] > ev[i + 1]: ev[i], ev[i + 1] = ev[i + 1], ev[i]
    me.edges.foreach_set('vertices', ev); me.update()

def centre_of_surface(me):
    """The area-weighted centre of a Mesh's faces, summed in mesh order (deterministic). Blender's
    ORIGIN_CENTER_OF_MASS gave the same centre to within 1e-8 but not to the bit from build to build: a ship moved
    by it rounded some points one way and some the other, so a pack built twice differed (freighter_07, 2026-12)."""
    import numpy as np
    me.calc_loop_triangles()
    co = np.empty(3 * len(me.vertices)); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    t = np.empty(3 * len(me.loop_triangles), np.int64); me.loop_triangles.foreach_get('vertices', t); t = t.reshape(-1, 3)
    a, b, c = co[t[:, 0]], co[t[:, 1]], co[t[:, 2]]
    w = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    return Vector((w[:, None] * (a + b + c)).sum(0) / (3 * w.sum()))

def cut_centre(bm):
    """Split every edge crossing y = 0 exactly on it, the same way whichever way round the edge runs. bmesh.ops.symmetrize
    cuts them itself, from each edge's first point: an edge's direction follows memory order, so the cut points (a hold's
    collars, built whole across y = 0) moved by their last bit from build to build (freighter_04, 2026-12)."""
    for e in [e for e in bm.edges if e.verts[0].co.y * e.verts[1].co.y < 0]:
        a, b = sorted(e.verts, key=lambda v: tuple(v.co))
        (ax, ay, az), (bx, by, bz) = a.co, b.co; t = ay / (ay - by)
        v = bmesh.utils.edge_split(e, a, t)[1]; v.co = (ax + (bx - ax) * t, 0.0, az + (bz - az) * t)

def recanon(bm):
    """The BMesh again in canonical order, each edge from its lower point (a BMesh can't turn an edge: through a Mesh).
    bmesh.ops.dissolve_degenerate keeps a short edge's second point, so after the mirror's weld (its own order) the
    points it kept moved by their last bit from build to build (freighter_04, 2026-12)."""
    canonical_order(bm); me = bpy.data.meshes.new('recanon'); bm.to_mesh(me); bm.free(); orient_edges(me)
    bm = bmesh.new(); bm.from_mesh(me); bpy.data.meshes.remove(me); return bm

def canonical_order(bm):
    """Put a mesh in one fixed order: points by position, each face starting at its lowest point, faces and edges by
    their points. Blender's mesh tools leave the order to memory addresses, so it changes from run to run though the
    shape doesn't; Decimate (the hull LODs), the centre of mass and the GLB follow the order, so the same seed needs
    the same order to give the same ship."""
    def ranks(seq, key):
        return {e: i for i, e in enumerate(sorted(seq, key=key))}
    near = lambda v: sorted(tuple(e.other_vert(v).co) for e in v.link_edges)       # tie-break for points in one place
    r = ranks(bm.verts, lambda v: (tuple(v.co), near(v))); bm.verts.sort(key=r.get); bm.verts.index_update()
    fl = [(t, l) for t in LAYER_TYPES for l in getattr(bm.faces.layers, t).values()]
    ll = [(t, l) for t in LAYER_TYPES + ('uv',) for l in getattr(bm.loops.layers, t).values()]
    keep = lambda x: x.copy() if hasattr(x, 'copy') else x
    for f in list(bm.faces):                                            # a face can't turn its corners: make it again
        vs = list(f.verts); k = min(range(len(vs)), key=lambda i: vs[i].index)
        if k == 0: continue
        fd = (f.material_index, f.smooth, f.select, f.hide, [keep(f[l]) for _, l in fl])
        cd = [[keep(c[l].uv if t == 'uv' else c[l]) for t, l in ll] for c in f.loops]
        bm.faces.remove(f); g = bm.faces.new(vs[k:] + vs[:k])
        g.material_index, g.smooth, g.select, g.hide = fd[:4]
        for (_, l), x in zip(fl, fd[4]): g[l] = x
        for c, d in zip(g.loops, cd[k:] + cd[:k]):
            for (t, l), x in zip(ll, d):
                if t == 'uv': c[l].uv = x
                else: c[l] = x
    r = ranks(bm.edges, lambda e: sorted(v.index for v in e.verts)); bm.edges.sort(key=r.get)
    r = ranks(bm.faces, lambda f: [v.index for v in f.verts]); bm.faces.sort(key=r.get)
    for seq in (bm.verts, bm.edges, bm.faces): seq.index_update()

# ---- face addresses -----------------------------------------------------------
def direction(f):
    n = f.normal
    if n.x < -.95: return 'rear'
    if n.x > .9: return 'front'
    if n.z > .9: return 'top'
    if n.z < -.9: return 'bottom'
    if abs(n.y) > .9: return 'side'
    return 'other'

class Tagger:
    def __init__(self, bm):
        self.bm = bm; self.layer = bm.faces.layers.int.new('addr'); self.names = ['base']
    def run(self, name, fn):
        before = set(self.bm.faces); out = fn()
        idx = len(self.names); self.names.append(name)
        for f in set(self.bm.faces) - before: f[self.layer] = idx
        return out
    def addresses(self, faces):
        groups = {}
        for f in faces:
            if not f.is_valid: continue
            key = (self.names[f[self.layer]], direction(f))
            groups.setdefault(key, []).append(f)
        out = {}
        for (a, d), fs in groups.items():
            fs.sort(key=lambda f: tuple(round(c, 3) for c in f.calc_center_bounds()))
            for k, f in enumerate(fs): out[f] = f'{a}.{d}.{k}'
        return out

def rear_extent(f):
    """Width (y) and height (z) of a rear face."""
    ys = [v.co.y for v in f.verts]; zs = [v.co.z for v in f.verts]
    return max(ys) - min(ys), max(zs) - min(zs)

def transform(bm, verts, cen, sx=1, sy=1, sz=1, move=(0, 0, 0)):
    bmesh.ops.scale(bm, vec=Vector((sx, sy, sz)), space=Matrix.Translation(-cen), verts=verts)
    bmesh.ops.translate(bm, vec=Vector(move), verts=verts)

def walls(f):
    """The side faces an extrusion made round its new top f (sg.extrude_face's list argument gets the top alone)."""
    return list(dict.fromkeys(g for e in f.edges for g in e.link_faces if g is not f))

def split_face(bm, face, axis, cuts, dist=0):
    """Cut a flat face with planes across axis (0 = x, 1 = y, 2 = z) at these coordinates -> its pieces, in order
    along the axis. Neighbours sharing a cut edge get a point on it (n-gons), as in add_engine. dist: a point that
    close to a plane counts as on it (bisect_plane): a cut through a corner then makes no zero-length edge."""
    n = face.normal.copy(); c0 = face.calc_center_bounds(); region = [face]
    for k in cuts:
        geom = list(dict.fromkeys(v for f in region for v in f.verts)) + list(dict.fromkeys(e for f in region for e in f.edges)) + region
        co = c0.copy(); co[axis] = k; no = Vector((0, 0, 0)); no[axis] = 1
        res = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=no, dist=dist)
        region = [g for g in res['geom'] if isinstance(g, bmesh.types.BMFace) and g.normal.dot(n) > .99
                  and abs(n.dot(g.calc_center_bounds() - c0)) < 1e-4]
    return sorted(region, key=lambda g: g.calc_center_bounds()[axis])

def is_hull_part(n): return n == 'base' or (n[0] in 'FR' and n[1:].isdigit())

# ---- measurements ---------------------------------------------------------------
def components(polys):
    """Group mesh polygons that share vertices -> list of polygon lists."""
    parent = {}
    def find(x):
        while parent.setdefault(x, x) != x: parent[x] = parent[parent[x]]; x = parent[x]
        return x
    for p in polys:
        vs = list(p.vertices)
        for v in vs[1:]: parent[find(vs[0])] = find(v)
    groups = {}
    for p in polys: groups.setdefault(find(p.vertices[0]), []).append(p)
    return list(groups.values())

def islands(me, mat=None):
    return len(components([p for p in me.polygons if mat is None or p.material_index == mat]))

def measure(ob):
    me = ob.data; d = ob.dimensions
    dg = bpy.context.evaluated_depsgraph_get(); ev = ob.evaluated_get(dg); em = ev.to_mesh()
    tris = sum(len(p.vertices) - 2 for p in em.polygons); ev.to_mesh_clear()
    return {'dims': [round(x, 3) for x in d], 'length_ratio': round(d.x / max(d.y, d.z), 2),
            'tris_beveled': tris, 'islands': islands(me),
            'nozzles': islands(me, int(sg.Material.exhaust_burn)) if any(p.material_index == sg.Material.exhaust_burn for p in me.polygons) else 0}

def revolve(bm, prof, zc, m, mats, yc=0):
    """A closed surface of revolution round the line (y, z) = (yc, zc): prof = [(x, r), ...] rings from back to front,
    m sides with a corner at the top (angles 2 pi j/m from +z towards +y: symmetric about y = yc). A ring of radius 0
    is a point (a cone's tip); an end ring with a radius gets a flat cap. mats[k]: material of the band from ring k to
    k + 1 (caps take the band next to them). -> its faces."""
    m = sides(m)
    Y = (lambda y: yc + y) if yc else (lambda y: y)       # yc 0: the same floats as before it was added
    rings = []
    for x, r in prof:
        rings.append([bm.verts.new((x, Y(0), zc))] if r == 0 else
                     [bm.verts.new((x, Y(r * math.sin(2 * math.pi * j / m)), zc + r * math.cos(2 * math.pi * j / m))) for j in range(m)])
    fs = []
    for k in range(len(rings) - 1):
        a, b = rings[k], rings[k + 1]
        for j in range(m):
            q = [a[j % len(a)], a[(j - 1) % len(a)], b[(j - 1) % len(b)], b[j % len(b)]]
            q = list(dict.fromkeys(q))                     # a point ring makes triangles
            f = bm.faces.new(q); f.material_index = mats[k]; fs.append(f)
    for ring, mat in ((rings[0], mats[0]), (rings[-1], mats[-1])):
        if len(ring) > 1: f = bm.faces.new(ring); f.material_index = mat; fs.append(f)
    bmesh.ops.recalc_face_normals(bm, faces=fs)
    return fs
