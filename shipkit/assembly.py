"""Inspect fixed mount contacts on the tagged, assembled mesh, before export removes its addresses."""
from collections import defaultdict

import bpy
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
import closeup
import shipspec as S
from geometry.mesh import is_hull_part
from validation.design import design_problems


class Surface:
    def __init__(self, points, faces):
        self.ids = set(i for f in faces for i in f)
        local = {v: i for i, v in enumerate(sorted(self.ids))}
        self.points = [points[v] for v in local]
        self.faces = [[local[i] for i in f] for f in faces]
        self.bounds = [(min(axis), max(axis)) for axis in zip(*self.points)]
        self._tree = None

    def tree(self):
        if self._tree is None:
            self._tree = BVHTree.FromPolygons(self.points, self.faces)
        return self._tree

    def touches(self, other, tolerance):
        if not self.ids.isdisjoint(other.ids): return True
        if any(a > d + tolerance or c > b + tolerance
               for (a, b), (c, d) in zip(self.bounds, other.bounds)): return False
        if self.tree().overlap(other.tree()): return True
        # Coplanar feet on a deck need not share vertices or cut through it.
        return any(dst.tree().find_nearest(p, tolerance)[0] is not None
                   for src, dst in ((self, other), (other, self)) for p in src.points)


def detached(points, groups, tolerance):
    """Connected to the spine, directly or through another mount (e.g. a wing-tip pod)."""
    surfaces = {key: Surface(points, faces) for key, faces in groups.items()}
    queue = [surfaces.pop('hull')]
    while queue and surfaces:
        base = queue.pop()
        for key, group in list(surfaces.items()):
            if base.touches(group, tolerance):
                queue.append(surfaces.pop(key))
    return surfaces


def missing_surfaces(mesh, names, hull, length, scale):
    """Check that the fixed surfaces reconstructed from today's parts really occur in the input GLB.
    Export offsets markings and separates the moving pieces into their own nodes."""
    vertices = set(map(tuple, hull.reshape(-1, 3)))
    tree = KDTree(len(vertices))
    for i, v in enumerate(vertices): tree.insert(v, i)
    tree.balance()
    addr, turret, decal = (mesh.attributes[k].data for k in ('addr', 'turret', 'decal'))
    visited, missing = set(), set()
    for f in mesh.polygons:
        if turret[f.index].value > 0 or decal[f.index].value: continue
        name = names[addr[f.index].value]
        if name in missing: continue
        for j in f.vertices:
            if j in visited: continue
            visited.add(j)
            x, y, z = mesh.vertices[j].co * scale
            if tree.find((x, z, -y))[2] > length * 1e-5:
                missing.add(name)
                break
    return sorted(missing)


def inspect(spec, row, signatures, hull):
    ob, s, res = S.build(spec)
    res['arcs'] = row['weapons']
    issues = [('design', problem) for problem in design_problems(spec, ob, s, res, signatures)]
    finished = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh, scale = finished.data, spec['size'] / finished.dimensions.x
    mounts = mount_issues(spec, ob, res, signatures[s['look']][spec['role']])
    if spec.get('detail') == 'ultra':            # hull: its second level, which stands on the round build without bevels
        ob, _, res = S.build(closeup.round_spec(spec, res['com']))
        mesh = ob.data
    missing = missing_surfaces(mesh, res['names'], hull, spec['size'], scale)
    if missing: issues.append(('geometry', ', '.join(missing)))
    return issues + mounts


def mount_issues(spec, ob, res, required):
    """Check connections on an assembled ship before export or during the offline audit."""
    issues = []
    me = ob.data
    tags, axes = (me.attributes[k].data for k in ('addr', 'turret'))
    points = [v.co + res['com'] for v in me.vertices]
    groups = defaultdict(list)
    present = set()
    for face in me.polygons:
        tag = tags[face.index].value
        name = res['names'][tag]
        if name.endswith('#ore'): continue  # loose ore in the bin
        if name.startswith(('mrk@', 'lgt@')) and name != 'lgt@sight': continue
        axis = axes[face.index].value
        if axis > 0: continue  # the moving pieces attach through a pivot, check its fixed ring
        present.add(tag)
        if is_hull_part(name):
            key = 'hull'
        else:
            # Separate mirrored outboard mounts and each fixed turret ring.
            ys = [points[i].y for i in face.vertices]
            side = '+Y' if min(ys) >= 0 and max(ys) > 0 else '-Y' if max(ys) <= 0 and min(ys) < 0 else ''
            key = name + (f' ring{-axis // 2 - 1}' if axis else '') + ' ' + side
        groups[key].append(tuple(face.vertices))

    issues.extend(feature_issues(spec, res, required, present))
    for name in groups:
        if (name.startswith('bom@') and name.endswith('+Y')) or (name.startswith('bay@') and name.endswith('-Y')):
            issues.append(('side', name))
    for key in detached(points, groups, ob.dimensions.x * 1e-5):
        issues.append(('detached', key.strip()))
    return issues


def feature_issues(spec, res, required, present):
    """A declared signature part must have surviving fixed faces after mirroring and trimming."""
    issues = []
    offset = len(spec.get('wings', []))
    actual = []
    for i, part in enumerate(spec['parts'], offset):
        if present.intersection(res['installations'][i]):
            actual.append(part['use'])
    for prefix in required:
        requests = [p for p in spec['parts'] if p['use'].startswith(prefix)]
        if requests and not any(name.startswith(prefix) for name in actual):
            issues.append(('feature', ', '.join(p['use'] + '@' + p['at'] for p in requests)))
    mission = spec.get('variant')
    if mission in ('recon', 'survey', 'patrol') and 'sensor_array' not in actual:
        issues.append(('feature', 'sensor_array'))
    if mission == 'service' and 'ventral_keel' not in actual:
        issues.append(('feature', 'ventral_keel'))
    return issues
