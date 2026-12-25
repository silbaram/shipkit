"""Engine plates, glow and nozzle profiles."""
import math
import bpy  # Blender registers bmesh and mathutils on import
import bmesh
from mathutils import Vector
import spaceship_generator as sg
import paint
from . import mesh as topology
from .mesh import rear_extent


# ---- engines -----------------------------------------------------------------------
def add_engine(bm, face, cols=None, style='bell'):
    """Engine block on a rear face: cells, each a framed, sunk plate with a nozzle (add_nozzle, NOZZLES style).
    cols=None: random square grid like the original generator; cols=k: exactly k nozzles side by side (left-right);
    cols=[k, r]: k across, r rows (a nacelle's quad cluster). A corsair's ring cans (style 'ring') bunch up: an even
    row of 4 or more on a face not too flat goes in 2 rows."""
    if not face.is_valid: return
    rows = 1
    if isinstance(cols, (list, tuple)): cols, rows = cols
    elif style == 'ring' and cols and cols >= 4 and cols % 2 == 0:
        w, h = rear_extent(face)
        if h / w >= .3: cols, rows = cols // 2, 2
    if cols is None:
        cuts = sg.randint(1, int(4 - sg.get_aspect_ratio(face)))
        nb = {g for e in face.edges for g in e.link_faces if g is not face}     # split too, but not this face's cells
        res = bmesh.ops.subdivide_edges(bm, edges=face.edges[:], cuts=cuts, fractal=.02, use_grid_fill=True)
        cells = [g for g in res['geom'] if isinstance(g, bmesh.types.BMFace) and g not in nb]
    elif cols == 1 and rows == 1:
        cells = [face]
    else:                                   # cut the face into cols strips across y (and rows along z)
        n, c0 = face.normal.copy(), face.calc_center_bounds()
        ys = [v.co.y for v in face.verts]; zs = [v.co.z for v in face.verts]
        y0, y1, z0, z1 = min(ys), max(ys), min(zs), max(zs)
        def mine():
            return [f for f in bm.faces if f.is_valid and sg.is_rear_face(f)
                    and abs(n.dot(f.calc_center_bounds() - c0)) < 1e-4
                    and y0 - 1e-4 <= f.calc_center_bounds().y <= y1 + 1e-4
                    and z0 - 1e-4 <= f.calc_center_bounds().z <= z1 + 1e-4]
        for k in range(1, cols):
            cur = mine()                     # dict, not set: keeps the mesh order (a set goes by memory address)
            geom = list(dict.fromkeys(v for f in cur for v in f.verts)) + list(dict.fromkeys(e for f in cur for e in f.edges)) + cur
            bmesh.ops.bisect_plane(bm, geom=geom, plane_co=Vector((c0.x, y0 + (y1 - y0) * k / cols, c0.z)), plane_no=Vector((0, 1, 0)))
        for k in range(1, rows):
            cur = mine()
            geom = list(dict.fromkeys(v for f in cur for v in f.verts)) + list(dict.fromkeys(e for f in cur for e in f.edges)) + cur
            bmesh.ops.bisect_plane(bm, geom=geom, plane_co=Vector((c0.x, c0.y, z0 + (z1 - z0) * k / rows)), plane_no=Vector((0, 0, 1)))
        cells = mine()
    bell = sg.uniform(.8, 1.2)               # one engine block, one nozzle shape
    for c in cells:
        if not c.is_valid or not sg.is_rear_face(c): continue
        k = min(rear_extent(c)) * .07
        bmesh.ops.inset_individual(bm, faces=[c], thickness=k, depth=-k * .5, use_even_offset=True)   # a frame round a sunk plate
        c.material_index = sg.Material.hull_dark
        add_nozzle(bm, c, bell, style)

# nozzle profile, out from the plate: distance a + b * bell (the bell's exit), radius; in nozzle radii.
# collar, neck, bell, lip; inside: a dark liner wall, a step in to half the radius (both catch the baked occlusion),
# then the glowing core down to the throat (until 2026-12 the glow began at .68 of the radius: from behind, a flat
# disc filling the bell)
NOZZLE = [(-.15, 0, .74), (.18, 0, .74), (.3, 0, .58), (0, 1, 1.0), (0, 1, .86), (.04, .7, .78), (.04, .7, .5), (.4, 0, .32)]
NOZZLE_SEGS = 12
_ROUND = [(math.cos(t), math.sin(t)) for t in (math.pi / 2 + 2 * math.pi * i / NOZZLE_SEGS for i in range(NOZZLE_SEGS))]
_OCT = [(.62, 1.0), (-.62, 1.0), (-1.0, .62), (-1.0, -.62), (-.62, -1.0), (.62, -1.0), (1.0, -.62), (1.0, .62)]
# nozzle styles by faction look (LOOKS 'nozzle'): outline (corners as [y, z] in radii), profile (as NOZZLE), the ring
# the lip faces back from (index into the profile), and a kind per band (default: hull_dark; 'rim': hull;
# 'clamps': paired segments of hull; 'trim'; 'glow': exhaust_burn; 'plug': an outward-facing centre body).
# With no 'glow' band the last band and the throat glow.
# A last ring of radius 0 is a point (no throat face). Exhaust_burn is one island per nozzle (engine sockets and the
# nozzle count rely on it). 'bell': the round bell; 'square' (vanguard): a chamfered square duct, straight walls, a
# deep lip; 'ring' (corsair): a short fat can with a thick ring round its mouth; 'halo' (sovereign): a ring with a
# gold collar (trim), a glowing funnel round a dark centre cone: a ring of light (until 2026-12 the funnel glowed to
# the middle, nearly flat: a pastel disc).
NOZZLES = {
    'bell':   (_ROUND, NOZZLE, 3, {}),
    # Keep the glowing surfaces fixed: their area centres are the exported sockets.
    # A bevelled armour rim steps down into the straight, shadowed duct.
    'square': (_OCT, [(-.15, 0, .72), (.06, 0, .72), (-.10, .75, .90), (0, .75, .85),
                      (0, .75, .76), (.04, .55, .70), (.04, .55, .48), (.3, 0, .3)],
               3, {2: 'rim', 3: 'rim'}),
    # A waist under the segmented retaining collar, then a dished liner.
    'ring':   (_ROUND, [(-.15, 0, .78), (0, .38, .78), (.02, .38, .95), (.1, .5, .95),
                        (.1, .5, .72), (.12, .38, .68), (.12, .38, .46), (.4, 0, .3)],
               3, {2: 'clamps', 3: 'clamps'}),
    # The dark centre body has a raised shoulder inside the annular emitter.
    'halo':   (_ROUND, [(-.15, 0, .72), (.08, 0, .72), (.1, 0, .9), (0, .4, 1.0),
                        (0, .4, .93), (.02, .36, .84), (.1, 0, .46), (0, .26, .37), (.02, .3, 0)],
               3, {1: 'trim', 3: 'trim', 5: 'glow', 6: 'plug', 7: 'plug'}),
}

BUILT = []      # every nozzle of the ship being built: where it stands and its shape (shipspec.build -> resolved['nozzles'])

def outline(shape):
    """A round nozzle's outline with the ultra profile's extra sides; a square duct keeps its eight corners."""
    if shape is not _ROUND or topology.ROUND == 1: return shape, 1
    m = topology.sides(NOZZLE_SEGS)
    return [(math.cos(t), math.sin(t)) for t in (math.pi / 2 + 2 * math.pi * i / m for i in range(m))], topology.ROUND

def add_nozzle(bm, plate, bell, style='bell'):
    """Nozzle on a rear plate, a shell of its own whose open back sits in the hull (NOZZLES: the round bell, or a
    faction's square duct, ring can or halo): a collar, a neck, the bell or duct with a flat lip; inside, dark walls,
    then glowing walls down to a glowing throat. One exhaust_burn island per nozzle (engine sockets and the nozzle
    count rely on it). Oval on a long plate, at most 1.6:1."""
    shape, prof, lip, mats = NOZZLES.get(style, NOZZLES['bell']); shape, fine = outline(shape)
    n = plate.normal.copy(); c = plate.calc_center_bounds()
    w, h = rear_extent(plate); ry, rz = w * .43, h * .43
    ry, rz = min(ry, rz * 1.6), min(rz, ry * 1.6); R = min(ry, rz)
    Y = (Vector((0, 1, 0)) - n * n.y).normalized(); Z = Y.cross(n)
    BUILT.append({'c': c.copy(), 'n': n, 'Y': Y, 'Z': Z, 'ry': ry, 'rz': rz, 'R': R, 'bell': bell, 'style': style})
    rings = []
    for a, b, rad in prof:
        d = a + b * bell
        if rad == 0: rings.append([bm.verts.new(c + n * (d * R))] * len(shape)); continue   # a point: the plug's tip
        rings.append([bm.verts.new(c + n * (d * R) + Y * (cy * ry * rad) + Z * (cz * rz * rad)) for cy, cz in shape])
    faces = []; m = len(shape); glow = next((j for j, k in mats.items() if k == 'glow'), len(rings) - 2)
    for j in range(len(rings) - 1):
        a, b = rings[j], rings[j + 1]; inner = j >= lip
        for i in range(m):
            f = bm.faces.new((a[i], a[i - 1], b[i - 1]) if b[i] is b[i - 1] else (a[i], a[i - 1], b[i - 1], b[i]))
            mid = f.calc_center_bounds(); axis = c + n * n.dot(mid - c); out = (mid - axis).normalized()
            want = n if j == lip else ((out if mats.get(j) == 'plug' else -out) + n if inner else out)   # lip faces back,
            f.normal_update()                                    # inside walls in (and back), the plug out (and back)
            if f.normal.dot(want) < 0: f.normal_flip()
            band = mats.get(j)
            if j == glow: f.material_index = sg.Material.exhaust_burn
            elif band == 'trim': f.material_index = paint.TRIM
            elif band == 'rim' or (band == 'clamps' and ((i - 1) // fine + 1) % 3 != 2): f.material_index = sg.Material.hull
            else: f.material_index = sg.Material.hull_dark
            faces.append(f)
    if prof[-1][2]:
        throat = bm.faces.new(rings[-1]); throat.normal_update()
        if throat.normal.dot(n) < 0: throat.normal_flip()
        throat.material_index = sg.Material.exhaust_burn if glow == len(rings) - 2 else sg.Material.hull_dark
        faces.append(throat)
    tag = bm.faces.layers.int.get('addr')
    for f in faces: f[tag] = plate[tag]                                  # part of whatever the plate belongs to
    return faces
