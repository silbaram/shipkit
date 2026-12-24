"""Firing arcs: from each weapon socket, cast rays around it and see which directions the ship itself blocks.
Angles are degrees around the up axis: 0 = straight ahead (+X), +90 = left (+Y), -90 = right, 180 = behind.
A turning gun (cannon, laser on the hull) gets the yaw ranges it can fire in. A fixed weapon (railgun,
missile launcher, wing-tip gun) only needs a clear line ahead."""
import math
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

STEP = 5           # degrees between rays
FIXED_CONE = 4     # a fixed weapon must see this far either side of straight ahead
MIN_TURRET = 90    # a turning gun with less free arc than this counts as boxed in


def weapons_of(res, symmetric, with_launcher=False):
    """Weapon sockets as (type, position in build coords, mount, up[, launcher]), including mirrored copies."""
    out = []
    for i, mirrored in weapon_sources(res, symmetric):
        _, pos, fwd, kind, mnt, up, *extra = res['sockets'][i]
        if mirrored: pos = Vector((pos.x, -pos.y, pos.z))
        socket = (kind, pos, mnt, up)
        out.append(socket + (extra[0] if extra else None,) if with_launcher else socket)
    return out


def weapon_sources(res, symmetric):
    """For each entry of weapons_of, in the same order: (index into res['sockets'], whether it is the mirrored copy)."""
    out = []
    for i, x in enumerate(res['sockets']):
        if x[0] != 'weapon': continue
        out.append((i, False))
        if symmetric and x[1].y > 1e-3: out.append((i, True))
    return out


def tree(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    return BVHTree.FromObject(ob, dg)


def free_at(bvh, origin, yaw, pitch, reach, skip=()):
    """No ship face within reach that way; faces in skip (lamps: a shot goes past them) don't block."""
    a, p = math.radians(yaw), math.radians(pitch)
    d = Vector((math.cos(a) * math.cos(p), math.sin(a) * math.cos(p), math.sin(p)))
    while True:
        hit, _, i, dist = bvh.ray_cast(origin, d, reach)
        if hit is None: return True
        if i not in skip: return False
        origin = hit + d * 1e-4 * reach; reach -= dist + 1e-4 * reach


def lamp_faces(ob, names):
    """Indices of the faces a shot goes past, lamps (parts 'lgt@') and markings ('mrk@', flat on the hull), in ob's
    evaluated mesh, as BVHTree.FromObject numbers them."""
    me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data; a = me.attributes.get('addr')
    if a is None: return set()
    lamp = {i for i, n in enumerate(names) if n.startswith(('lgt@', 'mrk@'))}
    return {k for k, d in enumerate(a.data) if d.value in lamp} if lamp else set()


def intervals(free):
    """free: {yaw: bool} at STEP spacing from -180 -> list of [start, end] degree ranges, wrapping at 180."""
    yaws = sorted(free); runs = []; cur = None
    if all(free.values()): return [[-180, 180]]
    for y in yaws:
        if free[y]:
            if cur is None: cur = [y, y]
            else: cur[1] = y
        elif cur is not None: runs.append(cur); cur = None
    if cur is not None: runs.append(cur)
    if len(runs) > 1 and runs[0][0] == yaws[0] and runs[-1][1] == yaws[-1]:   # joins across 180
        last = runs.pop(); runs[0] = [last[0], runs[0][1] + 360]
    return runs


def measure(ob, weps, length, skip=()):
    """weps: (type, position in ob's local coords, mount, up[, launcher]). skip: faces that don't block."""
    bvh = tree(ob); reach = length * 3; eps = length * .004; out = []
    for kind, pos, mnt, up, *extra in weps:
        launcher = extra[0] if extra else None
        meta = {'launcher': launcher} if launcher else {}
        o = pos + Vector((0, 0, eps * (1 if up >= 0 else -1)))
        lift = 3 if up >= 0 else -3                                  # aim a touch up (or down, for belly guns)
        if mnt == 'turret':
            free = {y: free_at(bvh, o, y, lift, reach, skip) or free_at(bvh, o, y, 0, reach, skip) for y in range(-180, 180, STEP)}
            runs = intervals(free); deg = sum(b - a + STEP for a, b in runs)
            fwd = free[0]
        else:
            clear = True
            if launcher == 'vls':
                # The socket stays on the hatch. Check ejection and the turn into forward flight separately.
                dz = max(up * v[2] for v in ob.bound_box) - up * pos.z + 2 * eps
                clear = free_at(bvh, pos, 0, up * 90, dz, skip)
                o = pos + Vector((0, 0, up * dz))
                meta['lift'] = dz
            fwd = clear and all(free_at(bvh, o, y, 0, reach, skip) for y in (-FIXED_CONE, 0, FIXED_CONE))
            runs = [[-FIXED_CONE, FIXED_CONE]] if fwd else []; deg = 2 * FIXED_CONE if fwd else 0
        out.append({'type': kind, 'mount': mnt, 'arc': runs, 'free_deg': min(deg, 360), 'forward_clear': fwd, **meta})
    return out


def problems(arcs):
    bad = []
    for i, a in enumerate(arcs):
        if a['mount'] == 'fixed' and not a['forward_clear']: bad.append(f"{a['type']} #{i} blocked ahead")
        if a['mount'] == 'turret' and a['free_deg'] < MIN_TURRET: bad.append(f"{a['type']} #{i} arc {a['free_deg']}")
    return bad
