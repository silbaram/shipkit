"""LOD0 geometry and independent turret poses in exported glTF coordinates (+X bow, +Y up)."""
import hashlib
from itertools import combinations
import math

import bpy
from mathutils import Matrix, Quaternion
from mathutils.bvhtree import BVHTree
import numpy as np
import arcs
from glb import read
from silhouettes import triangles

PITCHES = (0, 15, 30, 45, 60, 75)  # positive away from the deck


def midpoints(angles):
    return [(a + b) / 2 for a, b in zip(angles, angles[1:])]


def bearings(ranges, step, refine=False):
    """Include rest, limits, halfway and intermediate bearings (also for arcs crossing 180)."""
    angles = {0}
    for a, b in ranges:
        grid = {a, b, (a + b) / 2, *range(a, b, step)}
        angles.update(grid)
        # Split the unwrapped interval. Interpolating wrapped angles can cross a stop.
        if refine: angles.update(midpoints(sorted(grid)))
    return sorted({(v + 180) % 360 - 180 for v in angles})


def rotation(node):
    if 'matrix' in node or 'scale' in node:
        raise ValueError(f"unexpected transform on {node['name']}")
    x, y, z, w = node.get('rotation', [0, 0, 0, 1])
    return np.array(Quaternion((w, x, y, z)).to_matrix())


def geometry_id(tris):
    """Exact triangle soup at rest. Ignore winding, material grouping, UV seams and node names."""
    points = np.array(tris, dtype='<f4', order='C', copy=True)
    points[points == 0] = 0  # canonicalise -0
    vertices = points.view('V12').reshape(-1, 3)
    vertices.sort(axis=1)
    faces = vertices.view('V36').ravel()
    faces.sort()
    return hashlib.sha256(faces).hexdigest()


class Turret:
    def __init__(self, mount, origin, head, gun, tip, up):
        self.socket = mount.get('socket')
        self.limits = [mount.get('traverse', [-180, 180])]
        self.origin = np.array(origin)
        self.pieces = [('head', 0, head @ up.T)]
        for pitch in (*PITCHES, *midpoints(PITCHES)):
            lift = np.array(Matrix.Rotation(math.radians(pitch), 3, 'Z'))
            self.pieces.append(('gun', pitch, (gun @ lift.T + tip) @ up.T))
        # Yaw preserves both distance to the pivot and height in ship space.
        self.radius = max(np.linalg.norm(p, axis=-1).max() for _, _, p in self.pieces)
        self.bottom = self.origin[1] + min(p[..., 1].min() for _, _, p in self.pieces)
        self.top = self.origin[1] + max(p[..., 1].max() for _, _, p in self.pieces)
        self.cache = {}

    def poses(self, refine=False):
        if refine in self.cache: return self.cache[refine]
        yaws = bearings(self.limits, arcs.STEP, refine)
        coarse = self.cache.get(False, {})
        poses = {}
        turns = np.array([np.array(Matrix.Rotation(math.radians(a), 3, 'Y')).T for a in yaws])
        for name, pitch, tris in self.pieces:
            if not refine and pitch not in PITCHES: continue
            verts, indices = np.unique(tris.reshape(-1, 3), axis=0, return_inverse=True)
            points = verts @ turns + self.origin
            faces = indices.reshape(-1, 3).tolist()
            for yaw, pos in zip(yaws, points):
                key = name, yaw, pitch
                poses[key] = coarse.get(key) or Pose(pos, faces)
        self.cache[refine] = poses
        return poses


class Pose:
    def __init__(self, points, faces):
        self.low, self.high = points.min(axis=0), points.max(axis=0)
        self.points, self.faces = points, faces
        self.tree = None

    def mesh(self):
        if self.tree is None:
            self.tree = BVHTree.FromPolygons(self.points.tolist(), self.faces, all_triangles=True)
        return self.tree


def collision(a, b, refine=True):
    """First reproducible surface intersection for this pair. AABB overlap alone is insufficient."""
    if np.linalg.norm(a.origin - b.origin) > a.radius + b.radius: return None
    if a.top < b.bottom or b.top < a.bottom: return None
    for fine in ((False, True) if refine else (False,)):
        left, right = a.poses(fine), b.poses(fine)
        # Cull poses outside the other turret's entire swept box before testing pose pairs.
        def bounds(poses):
            return np.array([p.low for p in poses.values()]), np.array([p.high for p in poses.values()])
        def within(lo, hi, other_lo, other_hi):
            return np.flatnonzero(((hi >= other_lo.min(axis=0)) & (lo <= other_hi.max(axis=0))).all(axis=1))
        al, ah = bounds(left)
        bl, bh = bounds(right)
        ai, bi = within(al, ah, bl, bh), within(bl, bh, al, ah)
        if not len(ai) or not len(bi): continue
        keys = list(left)
        other = list(right)
        low, high = bl[bi], bh[bi]
        for j in ai:
            first = keys[j]
            p = left[first]
            for i in np.flatnonzero(((p.high >= low) & (p.low <= high)).all(axis=1)):
                second = other[bi[i]]
                if fine and first in a.cache[False] and second in b.cache[False]: continue
                if p.mesh().overlap(right[second].mesh()):
                    return first, second
    return None


def pivots(t, mirror):
    """A turret's yaw and pitch points in glTF axes, build coordinates, and its frame (belly mounts hang upside down)."""
    at = lambda v: np.array([v.x, v.z, v.y if mirror else -v.y])
    return at(t['yaw']), at(t['pitch']), np.diag([1, t['up'], t['up']])


def joint_hits(me, res, symmetric):
    """Use the same test during assembly. Keep the gun nearer rest free to move."""
    if not res['turrets']: return []
    sources = {t['socket']: (i, t) for i, t in enumerate(res['turrets'])}
    mounts = [(j, *sources[si], mirror) for j, (si, mirror) in enumerate(arcs.weapon_sources(res, symmetric))
              if si in sources]
    if len(mounts) < 2: return []
    tags = me.attributes['turret'].data
    faces = {}
    for tri in me.loop_triangles:
        tag = tags[tri.polygon_index].value
        if tag > 0: faces.setdefault(tag, []).append(tuple(tri.vertices))
    verts = np.empty(len(me.vertices) * 3, dtype=np.float32)
    me.vertices.foreach_get('co', verts)
    # Blender X,Y,Z -> glTF X,Z,-Y. Move the centre of mass back to the assembly origin.
    points = (verts.reshape(-1, 3) + np.array(res['com']))[:, [0, 2, 1]] * [1, 1, -1]
    moving = {}
    for j, i, t, mirror in mounts:
        yaw, pitch, up = pivots(t, mirror)
        def local(tag, origin):
            tris = points[faces[tag]]
            if abs(yaw[2]) >= 1e-3:
                tris = tris[tris[:, :, 2].mean(axis=1) * yaw[2] > 0]
            return (tris - origin) @ up
        moving[j] = Turret(res['arcs'][j], yaw, local(2 * i + 1, yaw), local(2 * i + 2, pitch), (pitch - yaw) @ up, up)
    hits = []
    for a, b in combinations(moving, 2):
        hit = collision(moving[a], moving[b])
        if hit:
            k = int(abs(hit[1][1]) > abs(hit[0][1]))
            name, az, el = hit[k]
            other, y, p = hit[1 - k]
            hits.append(((a, b)[k], name, f'weapon {(b, a)[k]} {other} yaw={y} pitch={p}', az, el))
    return hits


def hull_level(path, level):
    """The triangles of one of a ship's hull LODs, in the ship's own coordinates."""
    js, data = read(path)
    return triangles(js, data, next(n for n in js['nodes'] if n['name'] == f'{path.stem}_LOD{level}'))


def inspect(path, row, refine=True):
    js, data = read(path)
    nodes = {n['name']: n for n in js['nodes']}
    root = nodes[path.stem]
    if any(k in root for k in ('translation', 'rotation', 'matrix', 'scale')):
        raise ValueError(f'{path}: expected an untransformed ship')
    heads = {js['nodes'][i]['name'] for i in root.get('children', []) if js['nodes'][i]['name'].startswith('turret_')}
    if heads != {w['turret'] for w in row['weapons'] if 'turret' in w}:
        raise ValueError(f'{path}: turret list differs from GLB')
    hull = triangles(js, data, root)
    pieces = [hull]
    mounts = []
    for w in row['weapons']:
        if 'turret' not in w: continue
        head = nodes[w['turret']]
        gun = nodes[w['turret'] + '_gun']
        socket = nodes[w['socket']]
        if socket.get('extras', {}).get('traverse') != w.get('traverse'):
            raise ValueError(f"{path}: traverse mismatch on {w['socket']}")
        t = Turret(w, head.get('translation', [0, 0, 0]), triangles(js, data, head),
                   triangles(js, data, gun) @ rotation(gun).T, gun.get('translation', [0, 0, 0]), rotation(head))
        mounts.append(t)
        pieces.extend(v + t.origin for _, pitch, v in t.pieces if pitch == 0)
    pairs = list(combinations(mounts, 2))
    issues = []
    for a, b in pairs:
        hit = collision(a, b, refine)
        if hit:
            detail = ' / '.join(f'{t.socket} {name} yaw={y} pitch={el}'
                                for t, (name, y, el) in zip((a, b), hit))
            issues.append(('collision', detail))
    return geometry_id(np.concatenate(pieces)), len(pairs), issues, hull
