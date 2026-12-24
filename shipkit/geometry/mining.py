"""Mining drills and cutters."""
import math
import bpy  # Blender registers bmesh and mathutils on import
import bmesh
from mathutils import Matrix, Vector
import spaceship_generator as sg
import paint
from .mesh import rear_extent, revolve, transform


def add_drill(bm, face, w, T, a):
    """Mining head on the bow's front face (part kind 'drill', miners): a collar (hull paint) round the face, a dark
    bearing, then a stepped cone: `tiers` frustums, each step ringed with cutter teeth (and a row along the bigger
    tiers), ending in a point. Round about the face's centre line along x and built whole across y = 0 (corners and
    teeth at angles symmetric in y), so the mirror keeps it. size: the collar's radius as a share of half the face's
    smaller side; length: the head's length per radius (2 -> as long as the collar is wide); teeth: per step ring.
    Parts: 'drl@<a>#ring' (the collar), 'drl@<a>' (bearing, head and teeth: gunmetal)."""
    c = face.calc_center_bounds(); wy, hz = rear_extent(face)
    build_drill(bm, T, a, c.x, c.z, min(wy, hz) / 2 * w.get('size', .95), w.get('length', 1.0), w.get('tiers', 3), w.get('teeth', 8))

def build_drill(bm, T, a, x0, zc, R, Lf, nt, kt, yc=0, m=12, rows=2):
    """add_drill's collar and head round the line (y, z) = (yc, zc), from x0 forward: R the collar's radius, Lf the
    head's length per radius, nt tiers, kt teeth per step ring, m sides, rows: the first tiers that get a row of teeth
    along them too. Also the mining arms' small drills (add_cutter)."""
    Y = (lambda y: yc + y) if yc else (lambda y: y)
    T.run(f'drl@{a}#ring', lambda: revolve(bm, [(x0 - .1 * R, R), (x0 + .3 * R, R)], zc, m, [sg.Material.hull], yc))
    def head():
        X = lambda d: x0 + (.42 + (d - .42) * Lf) * R      # head lengths scale by `length`
        prof = [(x0 + .3 * R, .78 * R), (x0 + .42 * R, .78 * R)]; mats = [sg.Material.hull_dark, sg.Material.hull_dark]
        r0 = .96; d = .42; span = 1.3 / nt; steps = []
        for i in range(nt):                                # tier i: a frustum, then a step in to the next
            r1 = r0 * .84; prof += [(X(d), r0 * R), (X(d + span), r1 * R)]; mats += [sg.Material.hull, sg.Material.hull_dark]
            steps.append((X(d + span), r1, r0, d)); d += span; r0 = r1 * .8
        prof += [(X(d), r0 * R), (X(d + .38), 0)]; mats += [sg.Material.hull]
        revolve(bm, prof, zc, m, mats, yc)
        for i, (xs, r1, rt, d0) in enumerate(steps):      # teeth: round the step's outer edge, pointing forward
            ring = [(xs + .07 * R, (r1 * .86 if i + 1 < nt else r1 * .7) * R, math.pi / kt + 2 * math.pi * j / kt, (.15, .09, .12)) for j in range(kt)]
            if i < rows:                                   # and a row along the tier, half a step round
                ring += [(X(d0 + span * .5), (rt + r1) / 2 * R, 2 * math.pi * j / kt, (.13, .08, .13)) for j in range(kt)]
            for x, r, t, (sx, st, sr) in ring:
                o = Vector((x, Y(r * math.sin(t)), zc + r * math.cos(t)))
                bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(o) @ Matrix.Rotation(-t, 4, 'X') @ Matrix.Diagonal((sx * R, st * R, sr * R, 1)))
    T.run(f'drl@{a}', head)

def add_cutter(bm, face, w, T, a):
    """Mining arm head (part kind 'cutter', miners, on the tip of a short arm): a boom pod along x, its back tapered,
    and on its front a small drill (build_drill) beside the bow drill, so a miner cuts a wider face than its own bow (the
    miners all read as a box of gravel with a drill). radius: the pod's half size; length; shift_x: its centre ahead
    of the tip face (build units, as add_nacelle); size (drill radius per pod radius), head (drill length per
    radius), tiers, teeth: the drill, as add_drill; sides (8) and rows (0: one ring of teeth per step) keep it light,
    so the coarse LOD levels don't swallow it. Built on the +y arm; the mirror makes the other.
    Parts: 'cut@<a>' (the pod: hull paint), 'drl@<a>#ring' and 'drl@<a>' (the drill: collar, gunmetal head).
    beam (sovereign, design_system: an optical mining beam arm): no drill; 'cut@<a>#beam', a lens housing on the pod's
    front (revolve, `sides`): a gold collar (trim), a dark neck, a white flared housing and a glowing lens (glow_disc)."""
    n = face.normal.copy(); r = w.get('radius', .18); L = w.get('length', 1.0)
    c = face.calc_center_bounds() + n * r * .9 + Vector((w.get('shift_x', .4), 0, 0))   # just into the tip: no gap
    def pod():
        res = bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(c) @ Matrix.Diagonal((L, 2 * r, 2 * r, 1)))
        vs = set(res['verts']); rear = min([g for g in bm.faces if set(g.verts) <= vs], key=lambda g: g.normal.x)
        rear = sg.extrude_face(bm, rear, L * .12); transform(bm, rear.verts, rear.calc_center_bounds(), sy=.7, sz=.7)
    T.run('cut@' + a, pod)
    if w.get('beam'):        # sovereign optical mining beam: a gold collar, a dark neck, a white lens housing, a glowing lens
        R = r * w.get('size', .9); x0 = c.x + L / 2; M = sg.Material
        prof = [(x0 - .05 * R, .95 * R), (x0 + .25 * R, .95 * R), (x0 + .25 * R, .7 * R), (x0 + .5 * R, .7 * R),
                (x0 + 1.1 * R, R), (x0 + 1.2 * R, .85 * R), (x0 + 1.2 * R, .84 * R)]
        T.run(f'cut@{a}#beam', lambda: revolve(bm, prof, c.z, w.get('sides', 10),
                                               [paint.TRIM, paint.TRIM, M.hull_dark, M.hull, M.hull, M.glow_disc], c.y))
        return
    build_drill(bm, T, a, c.x + L / 2, c.z, r * w.get('size', .9), w.get('head', 1.1), w.get('tiers', 2), w.get('teeth', 6), yc=c.y,
           m=w.get('sides', 8), rows=w.get('rows', 0))
