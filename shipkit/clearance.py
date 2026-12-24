"""Mechanical clearance of turret heads and barrels on the assembled ship, in Blender build space."""
import math
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
import arcs

from motion import PITCHES, bearings, joint_hits


def _piece(me, faces):
    indices = dict.fromkeys(i for face in faces for i in face)
    local = {v: i for i, v in enumerate(indices)}
    return [me.vertices[i].co.copy() for i in indices], [[local[v] for v in f] for f in faces]


def sweep(me, res, symmetric, step=arcs.STEP, full=False):
    """Move each turret against the ship and all other turrets at rest. Ignore its own fixed pivot.
    Yaw is measured in the ship frame. Pitch uses the head's own frame, inverted on belly mounts.
    Return the first hit per pose, with enough information to reproduce it."""
    mounts = {t['socket']: (i, t) for i, t in enumerate(res['turrets'])}
    if not mounts: return []
    com = res['com']
    tags = me.attributes['turret'].data
    addr = me.attributes['addr'].data
    faces = []
    for p in me.polygons:
        name = res['names'][addr[p.index].value]
        if name.startswith('mrk@'): continue
        tag = tags[p.index].value
        if tag > 0: name = f'turret {(tag - 1) // 2} ' + ('head' if tag % 2 else 'gun')
        if tag < 0: name = f'turret {-tag // 2 - 1} ring'
        faces.append((tag, p.center.y + com.y, tuple(p.vertices), name))
    hits = []
    for j, (si, mirror) in enumerate(arcs.weapon_sources(res, symmetric)):
        if si not in mounts: continue
        index, t = mounts[si]
        yaw, pitch = t['yaw'].copy(), t['pitch'].copy()
        if mirror: yaw.y, pitch.y = -yaw.y, -pitch.y
        head, gun = 2 * index + 1, 2 * index + 2
        own = {head: [], gun: [], -gun: []}
        obstacles, names = [], []
        for tag, y, polygon, name in faces:
            if tag in own and (abs(yaw.y) < 1e-3 or yaw.y * y > 0):
                own[tag].append(polygon)
            else:
                obstacles.append(polygon)
                names.append(name)
        if not own[head] or not own[gun]: raise ValueError(f'missing turret {index} geometry')
        hull = BVHTree.FromPolygons(*_piece(me, obstacles))
        hv, hf = _piece(me, own[head])
        gv, gf = _piece(me, own[gun])
        yaw -= com
        pitch -= com
        tipped = {}
        for el in PITCHES:
            lift = Matrix.Rotation(-t['up'] * math.radians(el), 3, 'Y')
            tipped[el] = [pitch - yaw + lift @ (v - pitch) for v in gv]
        arc = res['arcs'][j]
        # Include the path back to rest, even across bearings that are blocked only for firing.
        ranges = arc['arc'] + [[-180, 180] if full else arc.get('traverse', [-180, 180])]
        head_points = [v - yaw for v in hv]
        for az in bearings(ranges, step):
            turn = Matrix.Rotation(math.radians(az), 3, 'Z')
            def test(points, polys, label, el):
                mesh = BVHTree.FromPolygons([yaw + turn @ v for v in points], polys)
                pairs = hull.overlap(mesh)
                if pairs:
                    hits.append((j, label, names[min(p[0] for p in pairs)], az, el))
            test(head_points, hf, 'head', 0)
            for el, points in tipped.items():
                test(points, gf, 'gun', el)
    return hits


def _stops(blocked):
    """Continuous interval containing rest, unwrapped in ship yaw. Leave a grid step by each stop."""
    left = min(a % 360 for a in blocked)
    right = min(-a % 360 for a in blocked)
    step = arcs.STEP
    return [-(math.ceil(right / step) - 2) * step, (math.ceil(left / step) - 2) * step]


def limit_arcs(me, res, symmetric):
    """Intersect firing arcs with the reachable range from rest. Retest all new midpoints."""
    res['contacts'] = []
    while True:
        hits = sweep(me, res, symmetric) or joint_hits(me, res, symmetric)
        if not hits: return []
        res['contacts'].extend(hits)
        for j in sorted({h[0] for h in hits}):
            arc = res['arcs'][j]
            blocked = {az for i, _, _, az, _ in res['contacts'] if i == j}
            low, high = _stops(blocked)
            if not low <= 0 <= high:
                _, piece, part, az, el = min((h for h in hits if h[0] == j), key=lambda h: abs(h[3]))
                return [f'weapon {j} {piece} intersects {part} near rest (yaw {az}, pitch {el})']
            free = {a: any(lo <= a <= hi or lo <= a + 360 <= hi for lo, hi in arc['arc'])
                    and any(low <= a + w <= high for w in (-360, 0, 360))
                    for a in range(-180, 180, arcs.STEP)}
            arc.update(arc=arcs.intervals(free), free_deg=sum(free.values()) * arcs.STEP,
                       forward_clear=free[0], traverse=[low, high])
