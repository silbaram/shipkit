"""Chamfer, panel seams, service details, plates and window placement."""
import bpy  # Blender registers bmesh and mathutils on import
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import spaceship_generator as sg
from .armour import flank_panels
from .blueprint import LOOKS
from .mesh import direction, is_hull_part, split_face, walls


DETAIL = {'grid': sg.add_grid_to_face, 'antenna': sg.add_surface_antenna_to_face,
          'sphere': sg.add_sphere_to_face, 'disc': sg.add_disc_to_face, 'cylinder': sg.add_cylinders_to_face}
SERVICE = ('vent', 'hatch', 'armour')
ORDER = ['engine', 'keel', *SERVICE, 'plates', 'grid', 'antenna', 'sphere', 'disc', 'cylinder']

SEAM = (.4, .6)     # sovereign cowl seams: the dark band's edges across a chamfer strip (cowl_seams)

FINISHED = ('nac@', 'tur@', 'brg@', 'gun@', 'cpt@', 'blt@', 'cgo@', 'hgr@', 'dck@', 'drl@', 'cut@', 'hpr@', 'prw@', 'bom@', 'bay@', 'rad@', 'lgt@', 'sensor@')
# parts that are finished pieces: no pods or detail grown on them

def chamfer(bm, T, amount, shoulders=()):
    """Cut the spine's long edges (those running along x between two side faces) at 45 degrees, amount = share of
    the neighbouring cross edges, so the hull's cross-section is an octagon, not a box. The bevel remakes every face
    next to a cut edge; each remade face takes the part name of the face it replaced (same facing, nearest centre).
    Returns (bare, thin): bare = the cut strips and small corner patches, where no part, pod or detail may grow;
    thin = pieces of faces that were too thin for detail before (rib rings), which get no pod or detail either, so the
    chamfer changes the outline, not how busy the hull is."""
    def longi(e):
        # A short, flared shoulder can turn more than 45 degrees. Stopping
        # both bevels at its ends folds their mitres over one another.
        # Only join lengthwise edges, never the ring between two stations.
        d = e.verts[1].co - e.verts[0].co
        if shoulders and abs(d.x) > 1e-6 and len(e.link_faces) == 2:
            a, b = e.link_faces
            if a[T.layer] == b[T.layer] and T.names[a[T.layer]] in shoulders:
                return True
        return (abs(d.x) > 1.5 * max(abs(d.y), abs(d.z)) and len(e.link_faces) == 2
                and all(abs(f.normal.x) < .7 for f in e.link_faces))
    edges = [e for e in bm.edges if longi(e)]
    if not edges: return set(), set()
    # walk faces in mesh order, not as a set: a set of faces goes by memory address, so a tie (two old faces as near)
    # would fall another way each run
    before = set(bm.faces)
    old = [(f.normal.copy(), f.calc_center_bounds(), f[T.layer], sg.get_aspect_ratio(f) > 3, f.calc_area()) for f in bm.faces]
    bmesh.ops.bevel(bm, geom=edges, offset=amount * 100, offset_type='PERCENT', segments=1, profile=.5,
                    affect='EDGES', clamp_overlap=True)
    made = [f for f in bm.faces if f not in before]; bare = set(); thin = set()
    for f in made:
        n, c = f.normal, f.calc_center_bounds()
        same = [o for o in old if o[0].dot(n) > .99]
        if same and direction(f) != 'other':
            src = min(same, key=lambda o: (o[1] - c).length); f[T.layer] = src[2]
            if f.calc_area() < .25 * src[4]: bare.add(f)
            elif src[3]: thin.add(f)
        else: bare.add(f)
    for f in [f for f in made if f in bare and direction(f) == 'other']:   # strips: named after their biggest flat neighbour
        nb = [g for e in f.edges for g in e.link_faces if direction(g) != 'other']
        if nb: f[T.layer] = max(nb, key=lambda g: g.calc_area())[T.layer]
    return bare, thin

def cowl_seams(bm, bare):
    """Sovereign (design_system 02: white ceramic cowls parting to show the obsidian inner frame): a thin hull_dark
    band (paint makes sovereign hull_dark obsidian) down the middle of the upper chamfer strips, one line along each
    shoulder (the belly is obsidian already). Painting whole strips dark read as broad dark slabs, not a seam. On a
    wide flat hull the strips face mostly up (direction 'top'): a strip is a slanted bare quad. The band runs over
    the cross edges between two strips (both cut at SEAM); a strip at the bow or stern keeps its outer end whole, so
    the caps (engines, prow) get no extra points. Returns the new faces (bare, like the strips)."""
    strips = [f for f in bm.faces if f in bare and len(f.verts) == 4 and abs(f.normal.x) < .5 and abs(f.normal.y) > .05
              and f.normal.z > .05]
    if not strips: return set()
    S = set(strips)
    def across(e): d = e.verts[1].co - e.verts[0].co; return abs(d.x) < .5 * d.length    # a cross edge (junction)
    pairs = list(dict.fromkeys(tuple(sorted(e.verts, key=lambda v: -v.co.z)) for f in strips for e in f.edges
                               if across(e) and len(e.link_faces) == 2 and all(g in S for g in e.link_faces)))
    cut = {}                                         # (upper point, lower point) -> the two new points, upper first
    for a, b in pairs:
        A, B = a.co.copy(), b.co.copy()
        v1 = bmesh.utils.edge_split(bm.edges.get((a, b)), a, SEAM[0])[1]
        v2 = bmesh.utils.edge_split(bm.edges.get((v1, b)), v1, (SEAM[1] - SEAM[0]) / (1 - SEAM[0]))[1]
        v1.co, v2.co = A.lerp(B, SEAM[0]), A.lerp(B, SEAM[1])
        cut[(a, b)] = [v1, v2]
    made = set()
    for f in strips:
        ends = [k for k in cut if k[0] in f.verts and k[1] in f.verts]
        if len(ends) != 2: continue
        (p, q) = ends; r = []
        for i in range(2): r += bmesh.ops.connect_verts(bm, verts=[cut[p][i], cut[q][i]])['edges']
        for e in r: made.update(e.link_faces)
        mid = [g for g in made if all(v in g.verts for v in cut[p] + cut[q])]
        for g in mid: g.material_index = sg.Material.hull_dark
    return made

def add_panel(bm, f):
    """Wing/fin skin: a recessed dark panel with a hull-coloured frame, so flat wings read as built, not cut."""
    if not f.is_valid: return
    w, h = sg.get_face_width_and_height(f); t = min(w, h) * .14
    bmesh.ops.inset_individual(bm, faces=[f], thickness=t, depth=-t * .3)
    f.material_index = sg.Material.hull_dark

def service_panels(bm, f, kind, look):
    """Recess into the existing skin. Even the outer lip stays within the original face."""
    short = min(e.calc_length() for e in f.edges)
    if kind == 'armour' and look in ('regular', 'outlaw'):
        xs = [v.co.x for v in f.verts]
        if max(xs) - min(xs) > 2 * short:
            return flank_panels(bm, f, short, look)
    margin = short * (.055 if look == 'sovereign' else .095)
    bmesh.ops.inset_individual(bm, faces=[f], thickness=margin, depth=-short * .04)
    for g in walls(f): g.material_index = sg.Material.hull_dark
    pieces = [f]
    if kind == 'vent':
        # Two paired grilles around a structural rib on Vanguard ships.
        xs = [v.co.x for v in f.verts]
        if look == 'regular':
            cuts = [min(xs) + (max(xs) - min(xs)) * t for t in (.18, .36, .64, .82)]
        else:
            count = {'outlaw': 3, 'sovereign': 2}.get(look, 4)
            cuts = [min(xs) + (max(xs) - min(xs)) * i / count for i in range(1, count)]
        pieces = split_face(bm, f, 0, cuts)
    for i, plate in enumerate(pieces):
        gap = min(margin * .45, min(e.calc_length() for e in plate.edges) * .2)
        rib = kind == 'vent' and look == 'regular' and i == 2
        depth = .04 if rib else .032
        bmesh.ops.inset_individual(bm, faces=[plate], thickness=gap, depth=short * depth)
        for g in walls(plate):
            g.material_index = sg.Material.hull if kind == 'vent' else sg.Material.hull_dark
        if kind == 'vent' and not rib: plate.material_index = sg.Material.hull_dark

def add_plates(bm, f, machinery=LOOKS[None]['machinery']):
    """Armour plating (detail 'plates', big ships): a flush frame, then plates across the face's long axis: 22% sunk as
    dark vents, some sunk trays of small blocks (machinery: the old 'grid' busyness, in patches), the rest
    raised a little with a bevelled rim (machinery: that share of the plates, by the ship's look). Low relief, so a big hull reads as built from plates instead of rows of boxes
    ('grid') over whole faces. Works on n-gons (neighbours' detail may have split this face's edges)."""
    if not f.is_valid or len(f.verts) < 4: return
    n = f.normal.copy()
    cands = sorted([Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))], key=lambda c: abs(c.dot(n)))[:2]
    axes = [(c - n * c.dot(n)).normalized() for c in cands]           # the face's own two directions
    def ext(g, ax): d = [v.co.dot(ax) for v in g.verts]; return min(d), max(d)
    (a0, a1), (b0, b1) = ext(f, axes[0]), ext(f, axes[1])
    ax, bx = (axes[0], axes[1]) if a1 - a0 >= b1 - b0 else (axes[1], axes[0])
    L, S = max(a1 - a0, b1 - b0), min(a1 - a0, b1 - b0)
    if S < 1e-4: return
    bmesh.ops.inset_individual(bm, faces=[f], thickness=S * .07, depth=0)   # f is now the inner face
    lo, hi = ext(f, ax)
    k = max(2, min(6, round(L / S * sg.uniform(1.1, 1.8))))
    cells = _cut(bm, [f], ax, [lo + (hi - lo) * (i + sg.uniform(-.2, .2)) / k for i in range(1, k)])  # plates a little uneven
    cells.sort(key=lambda g: g.calc_center_bounds().dot(ax))          # draws in a fixed order
    gap = S * .025
    def shrink(top, p0, p1, q0, q1, by):                               # bevelled rim: the top `by` in all round
        c = top.calc_center_bounds()
        fa, fb = max(.5, 1 - 2 * by / max(p1 - p0, 1e-6)), max(.5, 1 - 2 * by / max(q1 - q0, 1e-6))
        for v in top.verts:
            d = v.co - c; v.co = c + ax * (d.dot(ax) * fa) + bx * (d.dot(bx) * fb) + n * d.dot(n)
    for g in cells:
        (p0, p1), (q0, q1) = ext(g, ax), ext(g, bx); r = sg.random()
        if r < .22:                                                    # vent: a sunk dark panel
            bmesh.ops.inset_individual(bm, faces=[g], thickness=min(p1 - p0, q1 - q0) * .18, depth=-S * .03)
            g.material_index = sg.Material.hull_dark; continue
        if r < .22 + machinery:                                        # machinery: a sunk tray of small blocks
            bmesh.ops.inset_individual(bm, faces=[g], thickness=gap, depth=-S * .015)
            (p0, p1), (q0, q1) = ext(g, ax), ext(g, bx); c = S * sg.uniform(.2, .3)
            na, nb = max(1, min(4, round((p1 - p0) / c))), max(2, min(5, round((q1 - q0) / c)))
            # Set the grid count before widening the shoulder: the seeded block
            # heights and the following plates must consume the same draws.
            # A steep tray wall gets bevelled at the grid's T-junctions and can
            # fold the surrounding frame over the edge of the belly.
            if n.z < -.99 and g.calc_center_bounds().x < 0:
                shrink(g, p0, p1, q0, q1, S * .048)
                (p0, p1), (q0, q1) = ext(g, ax), ext(g, bx)
            sub = _cut(bm, [g], ax, [p0 + (p1 - p0) * i / na for i in range(1, na)])
            sub = _cut(bm, sub, bx, [q0 + (q1 - q0) * j / nb for j in range(1, nb)])
            sub.sort(key=lambda h: (round(h.calc_center_bounds().dot(ax), 5), h.calc_center_bounds().dot(bx)))
            for h in sub:
                lit = sg.random() > .5; (a0, a1), (b0, b1) = ext(h, ax), ext(h, bx)
                top = sg.extrude_face(bm, h, S * sg.uniform(.015, .07)); shrink(top, a0, a1, b0, b1, min(a1 - a0, b1 - b0) * .1)
                if lit and abs(n.z) < .707: top.material_index = sg.Material.hull_lights   # as 'grid': lit tops on sides
            continue
        top = sg.extrude_face(bm, g, S * sg.uniform(.03, .09)); shrink(top, p0, p1, q0, q1, gap)
DETAIL['plates'] = add_plates

def _cut(bm, cells, ax, ds):
    """Cut faces with planes across direction ax at distances ds (along ax) -> all the pieces."""
    for d in ds:
        geom = list(dict.fromkeys(x for g in cells for x in (g, *g.edges, *g.verts)))
        res = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=ax * d, plane_no=ax)
        cells = [g for g in res['geom'] if isinstance(g, bmesh.types.BMFace)]
    return cells

def on_edges(co, edges, tol=.012):
    """Is the point on one of the segments? (detail jitters hull edges by up to ~.007 build units)"""
    from mathutils.geometry import intersect_point_line
    for a, b in edges:
        p, t = intersect_point_line(co, a, b)
        if -.001 <= t <= 1.001 and (p - co).length < tol: return True
    return False

def ensure_windows(bm, names):
    """A glass visor replaces the bridge windows. If no other windows survived, light an exposed side panel."""
    M = sg.Material
    if any(f.material_index == M.hull_lights for f in bm.faces): return
    tag = bm.faces.layers.int['addr']
    bm.faces.ensure_lookup_table()
    tree = BVHTree.FromBMesh(bm)
    width = max(abs(v.co.y) for v in bm.verts) * 3
    options = [f for f in bm.faces if f.material_index == M.hull and abs(f.normal.y) > .7
               and (is_hull_part(names[f[tag]]) or names[f[tag]].startswith(('blt@', 'brg@', 'pod@', 'nac@')))]
    for f in sorted(options, key=lambda f: -f.calc_area()):
        c = f.calc_center_median()
        n = Vector((0, 1 if f.normal.y > 0 else -1, 0))
        if tree.ray_cast(c + n * width, -n)[2] != f.index: continue
        f.material_index = M.hull_lights
        # Match the other side if that panel is also exposed (a boom or bay may cover it).
        hit, _, i, _ = tree.ray_cast(Vector((c.x, -n.y * width, c.z)), n)
        if hit is not None and abs(hit.y + c.y) < 1e-5 and bm.faces[i] in options:
            bm.faces[i].material_index = M.hull_lights
        return
