"""Fleet export: N ships per role -> one GLB each (ship mesh with its LOD meshes in MSFT_lod, convex collision,
engine/weapon sockets), real scale in metres, textures shrunk, plus fleet.json describing every ship."""
import os, re, json, math, time, random as R
import numpy as np
import bpy, bmesh, uvbox, rend, balance, arcs, roles, glb, paint, weapons, spaceship_generator as sg
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
from profiles import PROFILES, ROLES, FACTIONS
import catalog
import closeup
import credits
from geometry import mesh as topology
from geometry.blueprint import part as load_part
from geometry.markings import marking_frame
from validation.mesh import validate_export_mesh
AO_RADIUS = .06            # ambient occlusion reach, as a share of the ship's length
LOD_MIN_TRIS = 12          # a LOD level keeps at least a box's worth of triangles: fewer is a sliver, not a shape
TILE_M = 4.0               # metres per tile of the hull textures (plates ~0.3-1.5 m, windows ~0.1 m)
PX_PER_RAD = 1080 / (2 * math.tan(math.radians(37.5)))   # pixels per unit of size/distance: 1080 px tall, 75 deg field (Godot's camera)
CANOPY_FAR = (.04, .07, .1)   # cockpit glass in the far mesh: a dark tint over the hull texture (its own material is near black)
with open(os.path.join(paint.TEX, 'hull.json')) as _fh:   # far mesh of a ship with windows: its plain faces read the window
    FAR_UV = tuple(json.load(_fh)['far_uv'])              # texture here (textures/make_textures.py picks it), a plain panel
FAR_UV_SCALE = 4e-4        # between two window rows as bright as the plates' mean, their UVs shrunk to a few texels round it
BLINK = {'beacon': (1.2, .12), 'strobe': (1.5, .05)}   # lamps that blink (in a game's flares): period and time on, seconds
DECAL_DEPTH = (.05, 24, 2)   # decals clear the plating for a camera near plane of .05 m (Godot's default) and a 24-bit
                             # depth buffer (Godot's Compatibility renderer) by 2 depth steps, as far as LOD0 is drawn
DECAL_OFF = (.002, .003)     # ... but stand at least 2 mm and at most .3% of the ship's length off it
MARK_LOD = (2, 3, 4)         # markings in the LOD levels (mark_lods): kept while >= 2 px where a level takes over, 2 depth
                             # steps clear of its surface as far as they're >= 3 px (1 to its end), at most 4 px off it

def face_groups(me, pred, *, stacked=False):
    """Connected exhaust groups as (centre, top z, bottom z), aft to fore."""
    out = []
    for g in topology.components([p for p in me.polygons if pred(p)]):
        a = sum(p.area for p in g) or 1
        c = sum((p.center * p.area for p in g), Vector()) / a
        zs = [me.vertices[v].co.z for p in g for v in p.vertices]
        out.append((c, max(zs), min(zs)))
    return _order_exhausts(out, stacked)


def _order_exhausts(groups, stacked):
    """Keep engine socket numbers stable across bevels and mesh profiles."""
    # A bevel can offset coplanar nozzles by a fraction of a millimetre.
    # Measure from the aft edge of each bank, not an absolute X grid.
    ordered = []
    while groups:
        limit = min(c.x for c, _, _ in groups) + .001
        bank = [g for g in groups if g[0].x < limit]
        # Number stacked nozzles bottom-up. Preserve insertion order for
        # same-column ties on single-row engines.
        bank.sort(key=lambda g: (round(g[0].y, 3), g[0].z if stacked else 0))
        ordered.extend(bank)
        groups = [g for g in groups if g[0].x >= limit]
    return ordered


def expected_weapons(sp):
    """How many weapon sockets the recipe asked for: a row of `count` on the hull, or one per wing tip (two when mirrored)."""
    n = 0
    for p in sp['parts']:
        q = {**load_part(p['use']), **p}                 # a recipe's 'set' (e.g. count) overrides the part
        if q.get('kind') == 'turret': n += q.get('count', 1)
        if q.get('kind') == 'tipgun': n += 2 if sp.get('symmetry_y', True) else 1
        if q.get('kind') == 'prow' and q.get('weapon'): n += 1               # a split prow's spinal gun, on the centre line
        if q.get('kind') == 'boom': n += sum(q[k].get('count', 1) for k in ('top', 'bottom', 'front', 'gatling', 'rockets') if q.get(k))   # a corsair boom's guns (one side)
    return n

def sub_mesh(me, faces, name, merge=False):
    """A new mesh with only these faces of me (attributes and material slots kept). merge: join flat neighbours
    (same material) back into one face, e.g. the halves the mirror step cut a centred turret into."""
    bm = bmesh.new(); bm.from_mesh(me); keep = set(faces)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index not in keep], context='FACES')
    if merge: bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(.5), verts=bm.verts[:], edges=bm.edges[:], delimit={'MATERIAL'})
    topology.canonical_order(bm)
    m = bpy.data.meshes.new(name); bm.to_mesh(m); bm.free(); topology.orient_edges(m)
    for mat in me.materials: m.materials.append(mat)
    return m

def level_mesh(bm, mirrored, com, mats):
    """A turret piece rebuilt on its own (bmesh in build coordinates, freed here) -> mesh in the ship mesh's
    coordinates, mirrored for the mirrored copy of a turret."""
    if mirrored:
        bmesh.ops.scale(bm, vec=Vector((1, -1, 1)), verts=bm.verts[:]); bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    bmesh.ops.translate(bm, vec=-com, verts=bm.verts[:])
    m = bpy.data.meshes.new('level'); bm.to_mesh(m); bm.free()
    for mat in mats: m.materials.append(mat)
    return m

def copy_paint(src, dst):
    """Paint dst (a simpler copy of src) like src: every corner takes the colour (paint and occlusion, attribute 'Color')
    of the nearest corner of the nearest src face of the same material."""
    sc = src.color_attributes['Color'].data; V = src.vertices; trees = {}
    for mat in {p.material_index for p in src.polygons}:
        ps = [p for p in src.polygons if p.material_index == mat]
        trees[mat] = (BVHTree.FromPolygons([v.co for v in V], [p.vertices for p in ps]), ps)
    data = [1.0] * (4 * len(dst.loops))
    for p in dst.polygons:
        t, ps = trees.get(p.material_index) or next(iter(trees.values()))
        for li in p.loop_indices:
            co = dst.vertices[dst.loops[li].vertex_index].co
            near = ps[t.find_nearest(co.lerp(p.center, .2))[2]]
            best = min(near.loop_indices, key=lambda l: (V[src.loops[l].vertex_index].co - co).length_squared)
            data[4 * li:4 * li + 4] = sc[best].color
    ca = dst.color_attributes.new('Color', 'FLOAT_COLOR', 'CORNER'); ca.data.foreach_set('color', data)

def split_turrets(me, res, symmetric):
    """Cut every turning gun's head and gun (barrels) out of the ship mesh, by the face attribute 'turret' (weapons.py),
    a mirrored ship's copies too. -> {weapon number in weapons_of order: (head mesh, gun mesh, turning point,
    tipping point, up, levels)}; points in the mesh's coordinates (build coordinates less the centre of mass).
    levels: (head, gun) meshes of the turret built again at detail 0-3 (weapons.build_turret), the LOD candidates;
    detail 0 is the shape before the hi profile's rounded bevel."""
    a = me.attributes.get('turret')
    if a is None or not res.get('turrets'): return {}
    tag = [d.value for d in a.data]; com = res['com']; out = {}; taken = []
    by_sock = {t['socket']: (n, t) for n, t in enumerate(res['turrets'])}
    for j, (si, mirrored) in enumerate(arcs.weapon_sources(res, symmetric)):
        if si not in by_sock: continue
        n, t = by_sock[si]
        def at(p):
            p = p.copy()
            if mirrored: p.y = -p.y
            return p - com
        side = 0 if abs(t['yaw'].y) < 1e-3 else (-1 if mirrored else 1) * (1 if t['yaw'].y > 0 else -1)
        pick = lambda v: [p.index for p in me.polygons if tag[p.index] == v and (side == 0 or (p.center.y + com.y) * side > 0)]
        head, gun = pick(2 * n + 1), pick(2 * n + 2)
        if not head or not gun: continue
        levels = [tuple(level_mesh(b, mirrored, com, me.materials) for b in weapons.build_turret(t, d)) for d in range(4)]
        out[j] = (sub_mesh(me, head, 'head', True), sub_mesh(me, gun, 'gun', True), at(t['yaw']), at(t['pitch']), t['up'], levels)
        taken += head + gun
    if taken:
        bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[i] for i in taken], context='FACES'); bm.to_mesh(me); bm.free()
    return out

SMOOTH_DEG = 50             # round cargo and lamps: shaded smooth, but edges sharper than this stay hard
ROUND = ('#pod', '#tank', '#cowl')   # round vessels and sealed transport pods

def smooth_round(me, names):
    """Round vessels (ROUND parts) and lamps ('lgt@') shaded smooth, edges sharper than SMOOTH_DEG hard (end caps, hex
    pods' corners, a lamp's base on its top); the rest of the ship stays flat-shaded. set_sharp_from_angle shades every
    face smooth (Blender 4.1+), so the flat faces are set after it: set before (until 2026-12), the whole ship was smooth
    across its bevels and chamfers (edges under SMOOTH_DEG), and the LOD levels, whose new edges Decimate leaves unmarked,
    almost wholly smooth, so the shading jumped at each LOD switch."""
    a = me.attributes['addr'].data
    sm = [any(t in names[a[p.index].value] for t in ROUND) or names[a[p.index].value].startswith('lgt@') for p in me.polygons]
    me.set_sharp_from_angle(angle=math.radians(SMOOTH_DEG)); me.polygons.foreach_set('use_smooth', sm)

def round_uv(me, names, scale):
    """Vessels (ROUND parts) wrapped round their own long axis (x) instead of box_uv's six patches: u = x, v = the arc
    round the axis at the vessel's mean radius, so plates run round a tank; faces looking along x (|n.x| > .7, the
    ends) keep box_uv. A vessel is an island of faces; its axis is where its faces' normals meet in y-z."""
    uv = me.uv_layers['UVMap'].data; a = me.attributes['addr'].data; vco = me.vertices
    sel = [p for p in me.polygons if any(t in names[a[p.index].value] for t in ROUND)]
    up = {}
    def root(v):
        while up.get(v, v) != v: v = up[v]
        return v
    for p in sel:
        r0 = root(p.vertices[0])
        for v in p.vertices[1:]:
            r = root(v)
            if r != r0: up[r] = r0
    islands = {}
    for p in sel: islands.setdefault(root(p.vertices[0]), []).append(p)
    for ps in islands.values():
        side = [p for p in ps if abs(p.normal.x) <= .7]
        if not side: continue
        A = [[0.0, 0.0], [0.0, 0.0]]; b = [0.0, 0.0]               # least squares: the point nearest every normal line
        for p in side:
            n = Vector((p.normal.y, p.normal.z)); w = p.area
            if n.length < 1e-6: continue
            n.normalize(); c = Vector((p.center.y, p.center.z))
            P = [[1 - n.x * n.x, -n.x * n.y], [-n.x * n.y, 1 - n.y * n.y]]
            for i in range(2):
                for j in range(2): A[i][j] += w * P[i][j]
                b[i] += w * (P[i][0] * c.x + P[i][1] * c.y)
        det = A[0][0] * A[1][1] - A[0][1] * A[1][0]
        if abs(det) < 1e-12: continue
        ay = (b[0] * A[1][1] - A[0][1] * b[1]) / det; az = (A[0][0] * b[1] - A[1][0] * b[0]) / det
        R = sum(math.hypot(vco[v].co.y - ay, vco[v].co.z - az) for p in side for v in p.vertices) / sum(len(p.vertices) for p in side)
        for p in side:
            t0 = math.atan2(p.center.y - ay, p.center.z - az)
            for li in p.loop_indices:
                co = vco[me.loops[li].vertex_index].co
                t = math.atan2(co.y - ay, co.z - az); t += 2 * math.pi * round((t0 - t) / (2 * math.pi))   # no wrap inside a face
                uv[li].uv = (co.x * scale, t * R * scale)

def lit_windows(me, slot):
    """Do the actual cabin UVs sample a lit pane? Thin plates can fall entirely between rows."""
    mat = me.materials[slot]
    shader = next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if not shader: return False
    links = shader.inputs['Emission Color'].links
    image = getattr(links[0].from_node, 'image', None) if links else None
    if not image or not me.uv_layers.active: return False
    w, h = image.size
    if not w or not h: return False
    # Sample inside the triangles, using Blender's bottom-up image coordinates.
    uv = me.uv_layers.active.data
    tris = [[uv[i].uv[:] for i in tri.loops] for tri in me.loop_triangles if tri.material_index == slot]
    if not tris: return False
    pixels = np.empty(w * h * 4, np.float32)
    image.pixels.foreach_get(pixels)
    weights = [(i, j, 16 - i - j) for i in range(1, 16) for j in range(1, 16 - i)]
    points = (np.array(weights) @ np.array(tris) / 16).reshape(-1, 2) % 1
    x, y = (points * [w, h]).astype(int).T
    return bool((pixels.reshape(h, w, 4)[y, x, :3] > .1).any())

def lamp_uv(me, names, com, beacon='red'):
    """UVs that box_uv can't give: each lamp lens (material paint.LIGHTS) onto its colour's cell of decals.png (nav:
    port red, starboard green, by side; stern white; beacons the recipe's colour), and every bridge window band
    (hull_lights of a 'brg@' part) shifted up or down onto the panoramic window row, whatever its height.
    Runs on the ship mesh before the 'addr' attribute goes. com: the build position of the mesh's origin."""
    uv = me.uv_layers['UVMap'].data; a = me.attributes['addr'].data
    for p in me.polygons:
        n = names[a[p.index].value]
        if p.material_index == paint.LIGHTS and not n.startswith('mrk@'):
            k = n.split('@')[1].split('/')[0] if n.startswith('lgt@') else 'stern'   # 'lgt@nav/boom': a part's nav lamp
            c = ('red' if p.center.y + com.y >= 0 else 'green') if k == 'nav' else 'white' if k == 'stern' else 'red' if k == 'sight' else beacon
            for li in p.loop_indices: uv[li].uv = paint.LAMP_UV[c]
        elif p.material_index == sg.Material.hull_lights and n.startswith('brg@'):
            vs = [uv[li].uv[1] for li in p.loop_indices]; vc = (min(vs) + max(vs)) / 2
            dv = math.floor(vc) + paint.WINDOW_ROW - vc
            for li in p.loop_indices: uv[li].uv[1] += dv
    cabins = [p for p in me.polygons if p.material_index == sg.Material.hull_lights]
    if cabins and not lit_windows(me, sg.Material.hull_lights):
        # Keep the 4 m tile scale. The first lit panoramic pane spans u=.031 to .207 (make_textures.windows).
        for side in (False, True):
            panels = [p for p in cabins if (p.normal.y > 0) == side]
            if not panels: continue
            panel = max(panels, key=lambda p: p.area)
            centre = sum((uv[i].uv for i in panel.loop_indices), Vector((0, 0))) / panel.loop_total
            shift = Vector((.12, paint.WINDOW_ROW)) - centre
            for p in panels:
                for i in p.loop_indices: uv[i].uv += shift

def decal_uv(me, res):
    """UVs of the markings (face attribute 'decal', shipspec.plan_marks/add_labels): each decal island (a quad, or two
    halves the mirror joined on the centre line) stretched over its cell of decals.png, by position: v up (world z;
    the nose on tops), u the reading direction seen from outside (shipspec._frame), so a mirrored copy reads the right
    way. A cell island whose shape is the cell's turned 90 degrees (a label add_labels laid across a top face) is
    mapped in the frame turned the same way (v, -u). Text (attribute -(line + 1)) takes its letters in reading order on
    each side, so the mirror's copy of a hull number reads forward too; a line marked 'flip' (a number on top, plan_marks)
    in the frame turned half round, so it reads from the front. Runs before the attributes go. -> number of decal faces"""
    d = me.attributes.get('decal')
    if d is None: return 0
    val = [x.value for x in d.data]; uv = me.uv_layers['UVMap'].data; V = me.vertices; cells = paint.DECALS['cells']
    names = list(cells); lines = [m for m in res.get('marks', []) if 'text' in m]; groups = {}
    def put(g, cell, u, v, box):
        u0, v0, u1, v1 = cell; a0, a1, b0, b1 = box
        for p in g:
            for li in p.loop_indices:
                co = V[me.loops[li].vertex_index].co
                uv[li].uv = (u0 + (co.dot(u) - a0) / (a1 - a0) * (u1 - u0), v0 + (co.dot(v) - b0) / (b1 - b0) * (v1 - v0))
    dec = [p for p in me.polygons if val[p.index] != 0]
    for g in topology.components(dec):
        n = sum((p.normal * p.area for p in g), Vector()).normalized(); u, v = marking_frame(n)
        pts = [V[i].co for p in g for i in p.vertices]; us = [c.dot(u) for c in pts]; vs = [c.dot(v) for c in pts]
        box = (min(us), max(us), min(vs), max(vs)); k = val[g[0].index]
        if k > 0:
            cell = cells[names[k - 1]]; ca = (cell[2] - cell[0]) / (cell[3] - cell[1]); ga = (box[1] - box[0]) / (box[3] - box[2])
            if (ca > 1.3 and ga < 1 / 1.3) or (ca < 1 / 1.3 and ga > 1.3):   # a label add_labels turned on a top face
                u, v = v, -u; box = (min(c.dot(u) for c in pts), max(c.dot(u) for c in pts), min(c.dot(v) for c in pts), max(c.dot(v) for c in pts))
            put(g, cell, u, v, box); continue
        side = 0 if abs(n.y) < .5 else (1 if n.y > 0 else -1)              # a side's number reads on its own
        groups.setdefault((-k - 1, side), []).append(((box[0] + box[1]) / 2, g, u, v, box))
    for (line, side), isl in sorted(groups.items()):
        m = lines[line]
        if m.get('flip'):                                                    # a top number that reads from the front
            isl = [(-c, g, -u, -v, (-b[1], -b[0], -b[3], -b[2])) for c, g, u, v, b in isl]
        if len(isl) != len(m['text']): raise SystemExit(f"marking {m['text']!r}: {len(isl)} letters built on side {side}")
        for ch, (_, g, u, v, box) in zip(m['text'], sorted(isl, key=lambda t: t[0])): put(g, cells[f"{m['style']}.{ch}"], u, v, box)
    return len(dec)

def decal_groups(me):
    """The markings one by one, as lists of me's polygon indices: a decal island alone (an emblem, a label, a hazard
    strip), but the letters of one text line on one side together, so a hull number stays whole. Reads the attribute
    'decal' (decal_uv), so it runs before the attributes go."""
    d = me.attributes.get('decal')
    if d is None: return []
    val = [x.value for x in d.data]; out = {}
    for g in topology.components([p for p in me.polygons if val[p.index] != 0]):
        k = val[g[0].index]; n = sum((p.normal * p.area for p in g), Vector()).normalized()
        key = (k, 0 if abs(n.y) < .5 else (1 if n.y > 0 else -1)) if k < 0 else ('item', g[0].index)
        out.setdefault(key, []).extend(p.index for p in g)
    return list(out.values())

def decal_lift(d):
    """How far a decal stands off the plating to win the depth test at d metres (DECAL_DEPTH): 2 depth steps."""
    return DECAL_DEPTH[2] * d ** 2 / (DECAL_DEPTH[0] * 2 ** DECAL_DEPTH[1])

def mark_lods(me, groups, lods, err, far_m, off, plated=0):
    """The markings in the LOD levels too (until 2026-12 LOD0 alone drew them: a hull number 3-23 px tall vanished
    where LOD1 took over). Level k is drawn from err[k] * PX_PER_RAD metres (its error looks 1 px tall there) to the
    next level or the far mesh. A marking (decal_groups) stays in it while it is MARK_LOD[0] px or more there, laid on
    the level's own surface: rays down its normal over each of its pieces (a 5 x 5 grid; plus the level's points over
    them, peaks between the rays) find the decimated plating, going on under the back of a part that stands over the
    marking (the room under it, a ceiling, as in LOD0). The decal stands 2 depth steps (decal_lift) above the
    highest point as far as it is MARK_LOD[1] px or more, and at least 1 step to the level's end; it may float at
    most MARK_LOD[2] px (at the level's start) off the lowest point and stays under the ceiling. In the first `plated`
    levels (an ultra ship's armour plates) a quarter of the rays may end lower: the seams between plates are narrow and
    deep, and a decal over one doesn't float. Else it goes, from this level on, as where a ray misses or finds the level's surface above it. Godot takes a level's surface only
    with fewer triangles than LOD0's, so each level's 'lights' surface (lamp lenses and its markings) keeps under
    LOD0's: the smallest markings go first. Levels that get markings are baked (Decimate applied). me: LOD0, its
    decals `off` metres off the plating; err: the levels' errors (metres).
    -> per level [markings, triangles, highest offset in metres]"""
    if not groups or not lods: return []
    V = me.vertices; P = me.polygons; info = []
    n0 = sum(len(p.vertices) - 2 for p in P if p.material_index == paint.LIGHTS)   # LOD0's 'lights' surface
    for g in groups:
        ps = [P[i] for i in g]; n = sum((p.normal * p.area for p in ps), Vector()).normalized(); u, v = marking_frame(n)
        h0 = V[ps[0].vertices[0]].co.dot(n) - off                  # the plating's plane under it
        size = 0.0; pts = []; boxes = []
        for isl in topology.components(ps):
            cs = [V[i].co for p in isl for i in p.vertices]
            a0, a1 = min(c.dot(u) for c in cs), max(c.dot(u) for c in cs); b0, b1 = min(c.dot(v) for c in cs), max(c.dot(v) for c in cs)
            size = max(size, min(a1 - a0, b1 - b0)); boxes.append((a0, a1, b0, b1))
            pts += [u * (a0 + s * (a1 - a0)) + v * (b0 + t * (b1 - b0)) + n * h0 for s in (.02, .26, .5, .74, .98) for t in (.02, .26, .5, .74, .98)]
        info.append((n, u, v, h0, size, pts, boxes, sum(len(p.vertices) - 2 for p in ps)))
    def surface(bvh, p, n, cap):
        """Height of the level's plating under p (on LOD0's plating plane, facing n) and of the ceiling over it, or None."""
        o = p + n * cap; hit, nrm, _, _ = bvh.ray_cast(o, -n, 2 * cap)
        for _ in range(4):                                         # the back of a part over the marking: on under it
            if hit is None or nrm.dot(n) > 0: break
            o = hit - n * 1e-4; hit, nrm, _, _ = bvh.ray_cast(o, -n, max((o - p).dot(n) + cap, 0.0))
        if hit is None or nrm.dot(n) <= 0: return None
        up, unrm, _, _ = bvh.ray_cast(hit + n * 1e-4, n)
        if up is not None and unrm.dot(n) > 0: return None          # under the level's surface: inside the hull
        return (hit - p).dot(n), (up - p).dot(n) if up is not None else math.inf
    dg = bpy.context.evaluated_depsgraph_get(); alive = list(range(len(groups))); out = []
    for k, lo in enumerate(lods):
        ds = err[k] * PX_PER_RAD; cap = MARK_LOD[2] * err[k]
        de = min(err[k + 1] * PX_PER_RAD if k + 1 < len(err) else math.inf, far_m or math.inf)
        if ds >= de: alive = []                                    # never drawn: the far mesh is there first
        alive = [g for g in alive if info[g][4] / ds * PX_PER_RAD >= MARK_LOD[0]]
        if not alive: out.append([0, 0, 0.0]); continue
        ev = lo.evaluated_get(dg); lm = ev.data; bvh = BVHTree.FromObject(lo, dg)
        kd = KDTree(len(lm.vertices))
        for i, x in enumerate(lm.vertices): kd.insert(x.co, i)
        kd.balance(); keep = []
        for gi in alive:
            n, u, v, h0, size, pts, boxes, tris = info[gi]
            hs = [surface(bvh, p, n, cap) for p in pts]
            if None in hs: continue
            top = max(h for h, _ in hs); low = sorted(h for h, _ in hs)[len(hs) // 4 if k < plated else 0]; ceil = min(c for _, c in hs)
            for a0, a1, b0, b1 in boxes:                           # the level's points over a piece: peaks between rays
                c = u * ((a0 + a1) / 2) + v * ((b0 + b1) / 2) + n * h0
                for co, _, _ in kd.find_range(c, math.hypot(a1 - a0, b1 - b0) / 2 + cap):
                    h = (co - c).dot(n)
                    if top < h <= cap and a0 <= co.dot(u) <= a1 and b0 <= co.dot(v) <= b1: top = h
            two = top + max(decal_lift(min(de, size * PX_PER_RAD / MARK_LOD[1])), DECAL_OFF[0])   # 2 steps while big
            one = top + max(decal_lift(de) / 2, DECAL_OFF[0])          # 1 step to the level's end
            most = low + cap                                           # the most it may float
            lift = two if two <= most else most if one <= most else None
            if lift is not None and lift < ceil: keep.append((gi, lift))
        lens = sum(len(p.vertices) - 2 for p in lm.polygons if p.material_index == paint.LIGHTS)
        while keep and lens + sum(info[g][7] for g, _ in keep) >= n0:  # under LOD0's surface, or Godot drops the level
            keep.remove(min(keep, key=lambda t: (info[t[0]][4], t[0])))
        alive = [g for g, _ in keep]
        if keep:                                                   # the level baked, its markings added
            m = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg); dm = me.copy()
            for g, lift in keep:
                for vi in dict.fromkeys(vi for i in groups[g] for vi in P[i].vertices): dm.vertices[vi].co = V[vi].co + info[g][0] * (lift - off)
            sub = sub_mesh(dm, [i for g, _ in keep for i in groups[g]], 'marks')
            bm = bmesh.new(); bm.from_mesh(m); bm.from_mesh(sub); bm.to_mesh(m); bm.free(); topology.orient_edges(m)
            for x in (dm, sub): bpy.data.meshes.remove(x)
            old = lo.data; name = old.name; lo.modifiers.clear(); lo.data = m; bpy.data.meshes.remove(old); m.name = name
        out.append([len(keep), sum(info[g][7] for g, _ in keep), round(max(l for _, l in keep), 4) if keep else 0.0])
    return out

def lights_of(res, s):
    """The ship's lamps as flare points for a game: [(light, colour, position, facing, lens size, blink)] in build
    coordinates, mirrored copies included (a nav lamp's copy is the green one). Every nav lamp gets a white strobe
    just in front of it; the two beacons blink in turn. blink: [period, time on, phase] seconds (BLINK; phases from
    the ship's seed, so a fleet doesn't flash in step), None = steady."""
    r = R.Random(f"{s['seed']}|lights"); pb = r.uniform(0, BLINK['beacon'][0]); ps = r.uniform(0, BLINK['strobe'][0])
    out = []
    for k, p, n, e in res.get('lights', []):          # 'nav1': a one-sided part's nav lamp (shipspec.add_lights), not mirrored
        for q, d in [(p, n)] + ([(Vector((p.x, -p.y, p.z)), Vector((n.x, -n.y, n.z)))] if s.get('symmetry_y') and p.y > 1e-3 and k != 'nav1' else []):
            if k in ('nav', 'nav1'): out.append(('nav', 'red' if q.y >= 0 else 'green', q, d, e, None))
            elif k == 'stern': out.append(('stern', 'white', q, d, e, None))
            else:
                ph = (pb + (BLINK['beacon'][0] / 2 if k == 'beacon_low' else 0)) % BLINK['beacon'][0]
                out.append(('beacon', s.get('beacon', 'red'), q, d, e, [*BLINK['beacon'], round(ph, 2)]))
    out += [('strobe', 'white', q + d * e * .5, d, e, [*BLINK['strobe'], round(ps, 2)]) for k, c, q, d, e, b in list(out) if k == 'nav']
    return out

def socket(name, loc, parent, forward):
    e = bpy.data.objects.new(name, None); e.empty_display_type = 'ARROWS'; e.empty_display_size = .5
    bpy.context.scene.collection.objects.link(e); e.parent = parent; e.location = loc
    e.rotation_euler = forward.to_track_quat('X', 'Z').to_euler(); return e


def lod_error(ob, lo, dg):
    """Largest gap in metres between the ship and one of its LOD meshes, both ways: from every vertex, edge middle and
    face centre of one to the surface of the other (vertices alone miss a big wing face the LOD dropped).
    A part the LOD dropped counts with its full size."""
    def points(o):
        me = o.evaluated_get(dg).data; co = [v.co for v in me.vertices]
        return co + [p.center for p in me.polygons] + [(co[a] + co[b]) / 2 for a, b in (e.vertices for e in me.edges)]
    gap = lambda t, o: max((t.find_nearest(p)[3] for p in points(o)), default=0.0)
    return max(gap(BVHTree.FromObject(ob, dg), lo), gap(BVHTree.FromObject(lo, dg), ob))

def screen_coverage(radius, err):
    """MSFT_screencoverage hint for other engines: share of a 1920x1080 screen the ship's bounding sphere covers when
    err is one pixel tall, i.e. where the LOD with that error can take over (pi*(r/err)^2 / (16/9 * 1080^2))."""
    return min(1.0, math.pi * (radius / err) ** 2 / (16 / 9 * 1080 ** 2))

def tri_n(o, dg=None):
    """Triangles of a mesh object as exported (modifiers applied)."""
    m = o.evaluated_get(dg or bpy.context.evaluated_depsgraph_get()).data if o.modifiers else o.data
    return sum(len(p.vertices) - 2 for p in m.polygons)

def make_lods(ob, ratios, symmetric=False, meshes=None, base=None):
    """LOD levels of a mesh object, parented to it with no offset (same coordinates), named <object>_LOD1.., and the
    error of each in its units (lod_error), each larger than the one before. The levels are copies of its mesh with a
    Decimate keeping each share (ratios) of the triangles, or the given meshes (simpler builds of a turret piece), at
    most len(ratios) of them. A level with no fewer triangles than the one before, or under LOD_MIN_TRIS, is dropped,
    so a small piece (a turret head of one box) has fewer levels than the ship, or none. Sets the object's extras
    lod_error_m and MSFT_screencoverage. base: the object to decimate and measure against instead of ob (the ship
    without its markings, which LOD0 alone draws). -> (LOD objects, errors)"""
    made = []; src = base or ob
    for i, m in enumerate(meshes if meshes is not None else ratios):
        lo = bpy.data.objects.new(f'{ob.name}_lodtmp{i}', m if meshes is not None else src.data.copy())
        bpy.context.scene.collection.objects.link(lo); lo.parent = ob; made.append(lo)
        if meshes is None:
            md = lo.modifiers.new('dec', 'DECIMATE'); md.ratio = m
            if symmetric: md.use_symmetry = True; md.symmetry_axis = 'Y'   # keep a mirrored shape mirrored
    if not made: return [], []
    dg = bpy.context.evaluated_depsgraph_get(); keep = []; fewest = tri_n(src, dg)
    for lo in made:
        n = tri_n(lo, dg)
        if LOD_MIN_TRIS <= n < fewest and len(keep) < len(ratios): keep.append(lo); fewest = n
        else: me = lo.data; bpy.data.objects.remove(lo); bpy.data.meshes.remove(me)
    err = []
    for k, lo in enumerate(keep):
        lo.name = lo.data.name = f'{ob.name}_LOD{k + 1}'
        err.append(round(max(lod_error(src, lo, dg), err[-1] + 1e-4 if err else 1e-4), 4))
    if err:
        ob['lod_error_m'] = err                                  # glTF extras, read by the Godot add-on
        ob['MSFT_screencoverage'] = [round(screen_coverage(ob.dimensions.length / 2, e), 6) for e in err] + [0.0]
    return keep, err

def merged(ob, pieces, name):
    """One mesh in ob's coordinates from mesh objects (modifiers applied) placed where they stand on ob: the ship and
    its turret heads and guns at rest, or their LOD levels. Material slots stay ob's."""
    dg = bpy.context.evaluated_depsgraph_get(); bm = bmesh.new(); inv = ob.matrix_world.inverted()
    for o in pieces:
        m = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); m.transform(inv @ o.matrix_world)
        bm.from_mesh(m); bpy.data.meshes.remove(m)
    # no canonical_order: the pieces already come in a fixed order (LOD levels are Decimate of a canonical mesh), and
    # a decimated level can hold two faces on the same points (a plate seen from both sides), which it can't remake
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); topology.orient_edges(me)
    for mat in ob.data.materials: me.materials.append(mat)
    return me

def make_far(ob, lods, err, heads, tlods, px_tall, base=None):
    """The far mesh: the whole ship, turrets standing at rest, as one mesh with two materials (hull; glow for engines
    and lights), so a far ship is two draw calls instead of one per material and per turret piece. It takes over at
    the distance where the ship's longest side is px_tall pixels (PX_PER_RAD). Each piece is its coarsest LOD level
    whose error is under one pixel there, measured at the ship's nearest point (as Godot measures LOD distance), so the
    switch shows the levels the ship itself would draw. Its own LOD levels are the same pieces at each coarser hull
    level (not a Decimate of the merged mesh, whose new normals made a far ship flicker in shading at the switch).
    Its first material is the window material (hull_lights) on a ship with windows (at LOD0: a low flush bridge's thin
    window band can vanish in the coarse levels the far mesh takes), else the hull material. Window faces
    keep their UVs, so they glow as the ship's own do; plain faces, dark panels and glass (a dark tint in the paint) read
    one flat plate of the window texture (FAR_UV, their UVs shrunk by FAR_UV_SCALE): the hull texture's mean, no
    window. With the hull material (until 2026-12) the lit windows (emission WINDOWS) went dark at the switch.
    Errors (its own and its levels') are measured against the whole ship at LOD0. base: the ship without its markings
    (LOD0 alone draws them).
    Returns (far object, parented to ob with no offset, switch distance, its error, its LOD objects, their errors)."""
    size = max(ob.dimensions); dist = size * PX_PER_RAD / px_tall
    px = (dist - ob.dimensions.length / 2) / PX_PER_RAD                 # metres per pixel at the nearest point
    def pick(o, levels, errors, t):
        for lo, e in zip(levels, errors):
            if e <= t: o = lo
        return o
    M = sg.Material; glow = (M.exhaust_burn, M.glow_disc, paint.LIGHTS)
    # A short exhaust can be collapsed out of the coarsest hull (freighter_19). Keep the
    # coarsest eligible hull with real luminous faces at every FAR level.
    dg = bpy.context.evaluated_depsgraph_get()
    lit = [(lo, e) for lo, e in zip(lods, err)
           if any(p.material_index in glow for p in lo.evaluated_get(dg).data.polygons)]
    win = any(p.material_index == M.hull_lights for p in (base or ob).data.polygons)   # the ship's, not the level's:
    def level(t, name):                                          # a small window band can vanish in a coarse level
        hull = next((lo for lo, e in reversed(lit) if e <= t), base or ob)
        me = merged(ob, [hull] + [pick(h, *tlods[h.name], t) for h in heads], name)
        ca = me.color_attributes['Color'].data
        for p in me.polygons:
            if p.material_index == paint.CANOPY:
                for li in p.loop_indices: c = ca[li].color; ca[li].color = (c[0] * CANOPY_FAR[0], c[1] * CANOPY_FAR[1], c[2] * CANOPY_FAR[2], 1)
        mi = [1 if p.material_index in glow else 0 for p in me.polygons]
        if win:                                                  # plain faces onto one plate of the window texture
            uv = me.uv_layers['UVMap'].data; co = [0.0] * (2 * len(uv)); uv.foreach_get('uv', co)
            for p in me.polygons:
                if not mi[p.index] and p.material_index != M.hull_lights:
                    for li in p.loop_indices:
                        co[2 * li] = FAR_UV[0] + FAR_UV_SCALE * co[2 * li]; co[2 * li + 1] = FAR_UV[1] + FAR_UV_SCALE * co[2 * li + 1]
            uv.foreach_set('uv', co)
        mats = [me.materials[M.hull_lights if win else M.hull], me.materials[M.exhaust_burn]]
        me.materials.clear()                                     # clear() resets the faces' indices: set them after
        for m in mats: me.materials.append(m)
        me.polygons.foreach_set('material_index', mi)
        me.color_attributes.active_color = me.color_attributes['Color']; me.color_attributes.render_color_index = me.color_attributes.find('Color')
        o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
    far = level(px, f'{ob.name}_FAR'); far.parent = ob
    made = [level(t, f'{ob.name}_FAR_lodtmp{k}') for k, t in enumerate(e for e in err if e > px)]
    full = bpy.data.objects.new('full', merged(ob, [base or ob] + heads, 'full')); bpy.context.scene.collection.objects.link(full)
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    e = round(lod_error(full, far, dg), 4); flods, ferr = [], []; fewest = tri_n(far, dg)
    for lo in made:
        n = tri_n(lo, dg)
        if LOD_MIN_TRIS <= n < fewest:
            lo.parent = far; lo.name = lo.data.name = f'{ob.name}_FAR_LOD{len(flods) + 1}'; flods.append(lo); fewest = n
            ferr.append(round(max(lod_error(full, lo, dg), (ferr[-1] if ferr else e) + 1e-4), 4))
        else: me = lo.data; bpy.data.objects.remove(lo); bpy.data.meshes.remove(me)
    fm = full.data; bpy.data.objects.remove(full); bpy.data.meshes.remove(fm)
    if ferr:
        far['lod_error_m'] = ferr
        far['MSFT_screencoverage'] = [round(screen_coverage(ob.dimensions.length / 2, x), 6) for x in ferr] + [0.0]
    return far, round(dist, 2), e, flods, ferr

def kit_textures(d):
    """Texture files a build wrote in d/textures (named <name>_<6 hex of md5>.jpg/.png), as URIs relative to d."""
    t = os.path.join(d, 'textures'); pat = re.compile(r'\w+_[0-9a-f]{6}\.(?:jpg|png)')
    return [f'textures/{f}' for f in sorted(os.listdir(t)) if pat.fullmatch(f)] if os.path.isdir(t) else []


def ship_files(d):
    """Files a build wrote per ship in folder d -> {ship name: [paths]}: its GLB, spec and preview pictures.
    Only names made from the kit's roles count (fighter_01.glb, fighter_01.spec.json, preview_fighter_01_persp.png)."""
    ship = rf"((?:{'|'.join(map(re.escape, roles.role_names()))})_\d{{2,}})"
    pat = re.compile(rf"{ship}(?:\.glb|\.spec\.json)|preview_{ship}_\w+\.png")
    out = {}
    for f in sorted(os.listdir(d)):
        m = pat.fullmatch(f)
        if m: out.setdefault(m.group(1) or m.group(2), []).append(os.path.join(d, f))
    return out

def export_fleet(out, profile='game', per_role=3, role_list=ROLES, only=None, preview=False, check_balance=True, embed_textures=False,
                 look=None, variant=None, wear=False, *, seed=None, manual_part=None):
    """Build per_role ships of each role with one profile and write GLBs + fleet.json into out.
    Without `only` this is the whole pack: fleet.json lists just these ships, and files of other ships in out
    (GLB, spec, previews of e.g. fighter_04 from a bigger earlier build) are removed, so verify sees one pack.
    With `only`, just those ships are rebuilt and their entries replace the old ones in fleet.json.
    A direct seed uses a new profile directory and the same indices as a full batch.
    Textures go to out/textures/, shared by the ships; embed_textures keeps them inside each GLB instead.
    look: 'regular', 'outlaw' or 'sovereign' for every ship (default: each ship's own, roles.look).
    Returns the entries built in this run; writes nothing when that is none."""
    pf = PROFILES[profile]; TEX = pf['texture_px']; IMGFMT = pf['image_format']; OUT = out
    manifest = []
    for role in role_list:
        for k, number, settings in catalog.builds(role, per_role, variant, wear, look, seed=seed, only=only):
            name = catalog.stem(role, k)
            t0 = time.time()
            if not manifest:
                os.makedirs(OUT, exist_ok=seed is None)
            finish = {k: pf[k] for k in ('bevel_segments', 'bevel_limit', 'bevel_profile', 'detail') if k in pf}
            original = balance.build_role(role, number, check=check_balance, extra={**finish, **settings})
            if manual_part: original = balance.edit_part(original, manual_part)
            rich = None
            if pf.get('detail') == 'ultra': original, rich = closeup.prepare(original)   # its close-up levels, put on at the end
            sp, ob, s, res, bal = original
            del original
            dg = bpy.context.evaluated_depsgraph_get()            # bake bevel so LODs, UVs and sockets see the final shape
            me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); ob.modifiers.clear(); ob.data = me
            ob.vertex_groups.clear()
            bm = bmesh.new(); bm.from_mesh(me); topology.canonical_order(bm); bm.to_mesh(me); bm.free(); topology.orient_edges(me)   # the bevel's order varies too
            smooth_round(me, res['names'])                         # round tanks and lamps shaded smooth
            if s.get('wear'): paint.weather(me, res['names'], s)
            if any(c != c for v in me.vertices for c in v.co):   # NaN: the bevel met a zero-area face
                raise SystemExit(f'{name}: the bevel made points with no position (NaN); a part likely leaves zero-area faces')
            L = ob.dimensions.x                                    # the whole ship, turrets included
            tur = split_turrets(me, res, s.get('symmetry_y'))      # turning guns: own meshes, own nodes (below)
            parts = [m for t in tur.values() for m in t[:2]]
            paint.occlusion(me, AO_RADIUS * L)                     # darken seams and greeble bases (into the paint, COLOR_0)
            for hm, gm, *_ in tur.values():                        # the hull without heads (they turn); heads under the hull's
                paint.occlusion(hm, AO_RADIUS * L, others=[me, gm]); paint.occlusion(gm, AO_RADIUS * L, others=[me, hm])
            for hm, gm, *_, lv in tur.values():                    # turret LOD candidates: the same paint and occlusion
                for lh, lg in lv: copy_paint(hm, lh); copy_paint(gm, lg)
            parts += [m for t in tur.values() for pair in t[5] for m in pair]
            f = sp['size'] / L; bpy.context.view_layer.objects.active = ob
            for m in [me] + parts:
                uvbox.box_uv(m, scale=f / TILE_M)                  # one texture tile per TILE_M metres on every ship: same panel size in a fleet
                if m is me:
                    round_uv(me, res['names'], f / TILE_M)         # plates round the tanks
                    if tur:
                        # The bearings stay on the hull after split_turrets.
                        tags = me.attributes['turret'].data
                        rings = (p for p in me.polygons if tags[p.index].value < 0)
                        uvbox.plain_panel(me, FAR_UV, faces=rings)
                    lamp_uv(me, res['names'], res['com'], s.get('beacon', 'red'))   # lamp colours, bridge windows
                    decal_uv(me, res)                              # markings onto their stencils
                    dpolys = [p.index for p in me.polygons if me.attributes['decal'].data[p.index].value != 0]
                    dgroups = decal_groups(me)                     # one marking each: kept or dropped whole in the LODs
                for a in [a for a in m.attributes if a.name in ('addr', 'turret', 'decal', 'band')]: m.attributes.remove(a)
                m.color_attributes.active_color = m.color_attributes['Color']
                m.color_attributes.render_color_index = m.color_attributes.find('Color')
            ob.scale = (f, f, f); bpy.ops.object.transform_apply(scale=True)
            for m in parts: m.transform(Matrix.Scale(f, 4))
            bpy.context.view_layer.update()
            ob.name = name; me.name = name
            ob['shipkit'] = 1                                      # glTF extras: a shipkit ship (format 1: metres, nose +X), for the Godot add-on
            ob['shipkit_faction'] = FACTIONS.get(sp['look'], 'neutral')
            stacked = any(isinstance(w.get('nozzles'), list) and w['nozzles'][1] > 1
                          for w in s.get('wings', []) if w.get('kind') == 'nacelle')
            eng = face_groups(me, lambda p: p.material_index == sg.Material.exhaust_burn, stacked=stacked)
            socks = []
            for i, (c, zt, zb) in enumerate(eng): socks.append(socket(f'socket_engine_{i}', c, ob, Vector((-1, 0, 0))))
            weps = arcs.weapons_of(res, s.get('symmetry_y'))      # (type, position, mount, up), mirrored copies included
            seen = {}; wlist = []; heads = []; tlist = []; at_rest = []; levels = {}
            for j, ((kind, pos, mnt, up), arc) in enumerate(zip(weps, res.get('arcs') or [{}] * len(weps))):
                i = seen[kind] = seen.get(kind, -1) + 1             # socket_<type>_<n>, numbered per type
                loc, parent = (pos - res['com']) * f, ob
                if j in tur:                                       # ship > turret_<type>_<n> (turns) > ..._gun (tips) > socket
                    hm, gm, yaw, tip, tu, lv = tur[j]
                    turn = Matrix.Rotation(math.pi, 4, 'X') if tu < 0 else Matrix.Identity(4)   # a belly turret hangs upside down
                    Mh, Mg = Matrix.Translation(yaw * f) @ turn, Matrix.Translation(tip * f) @ turn
                    at_rest += [v.co.copy() for m in (hm, gm) for v in m.vertices]
                    for a, b in [(hm, gm)] + lv: a.transform(Mh.inverted()); b.transform(Mg.inverted())
                    hm.name = f'turret_{kind}_{i}'; gm.name = f'turret_{kind}_{i}_gun'
                    ho = bpy.data.objects.new(hm.name, hm); go = bpy.data.objects.new(gm.name, gm)
                    for o in (ho, go): bpy.context.scene.collection.objects.link(o)
                    ho.parent = ob; ho.matrix_basis = Mh; go.parent = ho; go.matrix_basis = Mh.inverted() @ Mg
                    ho['socket'] = f'socket_{kind}_{i}'; ho['weapon'] = kind; ho['up'] = 1 if up >= 0 else -1
                    loc, parent = Mg.inverted() @ loc, go; heads += [ho, go]; levels[ho.name] = lv
                    tlist.append({'node': ho.name, 'gun': go.name, 'socket': f'socket_{kind}_{i}',
                                  'tris': sum(len(p.vertices) - 2 for m in (hm, gm) for p in m.polygons), **({'at': j} if rich else {})})
                e = socket(f'socket_{kind}_{i}', loc, parent, Vector((1, 0, 0)))
                e['weapon'] = kind; e['mount'] = mnt; e['up'] = 1 if up >= 0 else -1
                if arc:
                    e['free_deg'] = arc['free_deg']; e['arc'] = [float(v) for r in arc['arc'] for v in r]
                if 'traverse' in arc: e['traverse'] = [float(v) for v in arc['traverse']]
                if arc.get('launcher'): e['launcher'] = arc['launcher']
                if 'lift' in arc: e['launch_lift_m'] = round(arc['lift'] * f, 5)
                socks.append(e)
                wlist.append({'socket': e.name, 'type': kind, 'mount': mnt, 'up': 1 if up >= 0 else -1,
                              **({'turret': f'turret_{kind}_{i}'} if j in tur else {}),
                              **{k: arc[k] for k in ('arc', 'free_deg', 'forward_clear', 'traverse') if k in arc},
                              **{k: e[k] for k in ('launcher', 'launch_lift_m') if k in e}})
            llist = []                                             # lamps: sockets for a game's flares (lights_of)
            for i, (k, c, q, d, e, b) in enumerate(lights_of(res, s)):
                o = socket(f'socket_light_{i}', (q - res['com']) * f, ob, d)
                o['light'] = k; o['color'] = list(paint.LAMP_RGB[c]); o['size_m'] = round(e * f, 3)
                if b: o['blink'] = b
                socks.append(o)
                llist.append({'socket': o.name, 'light': k, 'color': c, 'size_m': round(e * f, 3), **({'blink': b} if b else {})})
            keep = set(dpolys)                                     # the ship without its markings: LODs, far mesh, collision
            bo = bpy.data.objects.new(f'{name}_base', sub_mesh(me, [p.index for p in me.polygons if p.index not in keep], f'{name}_base'))
            bpy.context.scene.collection.objects.link(bo); bo.parent = ob
            lods, err = make_lods(ob, pf['lods'], s.get('symmetry_y') and not res.get('asym'), base=bo)   # the hull's levels, error in metres (a corsair with a boom: not mirrored)
            off = 0.0
            if dpolys:                                             # decals: off the plating enough for LOD0's distances
                d1 = (err[0] if err else 0) * PX_PER_RAD
                off = min(max(decal_lift(d1), DECAL_OFF[0]), DECAL_OFF[1] * ob.dimensions.x)
                move = {}
                for i in dpolys:
                    p = me.polygons[i]
                    for vi in p.vertices: move[vi] = p.normal.copy()
                dv = off - res['mark_off'] * f
                for vi, nrm in move.items(): me.vertices[vi].co += nrm * dv
                me.update()
            tlods = {}                                             # turret heads and guns: levels of their own (they turn)
            for t in tlist:                                        # rebuilt with fewer sides: a barrel stays a tube
                for k, o in enumerate((bpy.data.objects[t['node']], bpy.data.objects[t['gun']])):
                    tlods[o.name] = make_lods(o, pf['lods'], meshes=[pair[k] for pair in levels[t['node']]])
            for t in tlist:
                t['lod_tris'] = {k: [tri_n(lo) for lo in tlods[t[n]][0]] for k, n in (('head', 'node'), ('gun', 'gun'))}
                t['lod_error_m'] = {k: tlods[t[n]][1] for k, n in (('head', 'node'), ('gun', 'gun'))}
            tl = [lo for v in tlods.values() for lo in v[0]]
            far = []                                               # the far mesh: whole ship, two materials (make_far)
            if pf.get('far_px'):
                bpy.context.view_layer.update()
                fo, fd, fe, fl, fle = make_far(ob, lods, err, heads, tlods, pf['far_px'], base=bo)
                far = [fo] + fl
                ob['far_node'] = fo.name; ob['far_m'] = fd              # glTF extras: the Godot add-on shows it from fd metres
            # Keep hull-sized seams off the rotating armour and barrels. The
            # merged FAR meshes already have their own texture projection.
            for piece in heads + tl:
                uvbox.plain_panel(piece.data, FAR_UV)
            shown = me, dgroups
            if rich:                                               # ultra: two richer levels before all this
                up = closeup.apply(ob, bo, rich, tlist, tlods, lods, err, (fo, fe, fl, fle), dgroups if dpolys else [], off)
                lods, err, tlods, (fe, fle), off = up['lods'], up['err'], up['tlods'], up['far'], up['offset']
                shown = up['marks']; tl = [lo for v in tlods.values() for lo in v[0]]
                for t in tlist:
                    t['lod_tris'] = {k: [tri_n(lo) for lo in tlods[t[n]][0]] for k, n in (('head', 'node'), ('gun', 'gun'))}
                    t['lod_error_m'] = {k: tlods[t[n]][1] for k, n in (('head', 'node'), ('gun', 'gun'))}
            mlods = mark_lods(*shown, lods, err, fd if far else None, off, plated=int(bool(rich))) if dpolys else []   # markings in the levels too
            mtris = sum(len(shown[0].polygons[i].vertices) - 2 for g in shown[1] for i in g) if dpolys else 0
            bm = bmesh.new()                                       # hull of the points alone, so no ship face is left inside it
            for co in [v.co for v in bo.data.vertices] + at_rest: bm.verts.new(co)   # turrets as they stand, no markings
            bm_me = bo.data; bpy.data.objects.remove(bo); bpy.data.meshes.remove(bm_me)
            bmesh.ops.convex_hull(bm, input=bm.verts[:])
            for v in [v for v in bm.verts if not v.link_faces]: bm.verts.remove(v)   # points inside the hull or on its faces
            bmesh.ops.triangulate(bm, faces=bm.faces[:])           # shape only: no UVs, no materials
            cm = bpy.data.meshes.new(f'{name}_col'); bm.to_mesh(cm); bm.free()
            col = bpy.data.objects.new(f'{name}-convcolonly', cm); bpy.context.scene.collection.objects.link(col); col.parent = ob
            if preview:
                print(f'[{profile}] rendering {name}', flush=True)
                for o in [col] + lods + tl + far: o.hide_render = True
                # Blender can resolve a relative render path from the drive root instead of the CLI's cwd.
                studio = preview == 'studio'
                rend.render(ob, os.path.abspath(f'{OUT}/preview_{name}'), views=('persp',),
                            res=480 if studio else 300, samples=16, transparent=studio)
            for img in bpy.data.images:                            # 2048-4096 px kit textures -> TEX px
                if img.size[0] > TEX: img.scale(TEX, TEX)
            bpy.ops.object.select_all(action='DESELECT')
            for o in [ob, col] + heads + tl:
                validate_export_mesh(o.data)
            for o in lods + far:
                # A live Decimate still holds an unmodified copy of the source mesh.
                validate_export_mesh(o.data, reduced=not o.modifiers)
            for o in [ob, col] + lods + socks + heads + tl + far: o.select_set(True)
            path = f'{OUT}/{name}.glb'
            bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_apply=True, export_format='GLB', export_image_format=IMGFMT, export_image_quality=pf.get('jpeg_quality', 75), export_extras=True)
            # no tangents on purpose: they add ~50% to the file, and engines (Godot included) make them on import
            if far: glb.off_scene(path, ob.name, [fo.name])        # out of the scene: only the add-on shows it, far away
            glb.lods_to_msft(path, {o.name: [lo.name for lo in v] for o, v in [(ob, lods)] + [(h, tlods[h.name][0]) for h in heads] + [(o, fl) for o in far[:1]] if v})
            glb.colors_to_bytes(path)                              # paint as RGBA bytes: a third of the exporter's floats
            tex = [] if embed_textures else glb.images_out(path, name)   # textures/, one file per content, shared by ships
            dg = bpy.context.evaluated_depsgraph_get()
            tri = lambda o: tri_n(o, dg)
            # The collision hull includes resting guns but excludes the profile-dependent decal lift.
            length_m = round(col.dimensions.x, 2)
            entry = {'file': f'{name}.glb', 'role': role, 'seed': sp['seed'], 'look': sp['look'], 'faction': FACTIONS.get(sp['look']), 'length_m': length_m,
                     'size_m': [length_m, round(ob.dimensions.y, 2), round(ob.dimensions.z, 2)], 'parts': [p['use'] for p in sp['parts']],
                     'paint': {'hull': s['colors']['hull'], 'accent': s['colors']['accent'], 'zones': res['paint']},
                     'tris': {'LOD0': tri(ob), **{f'LOD{i + 1}': tri(lo) for i, lo in enumerate(lods)}, 'COL': len(cm.polygons)}, 'turrets': tlist, 'lod_error_m': err, 'textures': tex, 'textures_embedded': embed_textures,
                     'sockets': {'engine': len(eng), 'weapon': len(weps), 'light': len(llist)}, 'weapons': wlist, 'weapons_asked': expected_weapons(sp),
                     'lights': llist,
                     'markings': {**({k: s['marks'].get(k) for k in ('number', 'emblem', 'style')} if s.get('marks') else {}),
                                  'built': {k: res['marks_built'].count(k) for k in dict.fromkeys(res['marks_built'])},
                                  'tris': mtris, 'offset_m': round(off, 4),
                                  'items': len(dgroups) if dpolys else 0, 'lods': mlods},
                     'expected_engines': roles.expected_engines(sp),
                     **({'far': {'node': fo.name, 'distance_m': fd, 'px': pf['far_px'], 'tris': tri(fo), 'error_m': fe,
                                 'lod_tris': [tri(lo) for lo in fl], 'lod_error_m': fle}} if far else {}),
                     'balance': bal, 'mb': round(os.path.getsize(path) / 2**20, 2), 'seconds': round(time.time() - t0, 1)}
            for field in ('family', 'family_seed', 'variant', 'wear', 'manual_part'):
                if field in sp: entry[field] = sp[field]
            manifest.append(entry); print(json.dumps(entry))
            with open(f'{OUT}/{name}.spec.json', 'w') as fh: json.dump(sp, fh, indent=1)
    if not manifest: return manifest
    credits.write(OUT, credits.parts('model', ['shipkit']))
    path = f'{OUT}/fleet.json'; done = {m['file'] for m in manifest}
    old = [m for m in catalog.load_json(path, 'fleet.json') if m['file'] not in done] if only and os.path.exists(path) else []
    order = lambda m: (role_list.index(m['role']) if m['role'] in role_list else len(role_list), m['file'])
    with open(path, 'w', encoding='utf-8') as fh: json.dump(sorted(old + manifest, key=order), fh, indent=1, ensure_ascii=False)
    if not only and seed is None:                              # a full build is the whole pack: files of ships it didn't make go
        made = {m['file'][:-len('.glb')] for m in manifest}; gone = []
        for ship, files in ship_files(OUT).items():
            if ship in made: continue
            for f in files: os.remove(f)
            gone.append(ship)
        if gone: print(f"[{profile}] removed old ships not in this build: {', '.join(gone)}")
        used = {t for m in manifest for t in m['textures']}
        old_tex = [t for t in kit_textures(OUT) if t not in used]
        for t in old_tex: os.remove(os.path.join(OUT, t))
        if old_tex: print(f"[{profile}] removed textures no ship uses: {', '.join(old_tex)}")
        tdir = os.path.join(OUT, 'textures')
        if old_tex and os.path.isdir(tdir) and not os.listdir(tdir): os.rmdir(tdir)
    return manifest
