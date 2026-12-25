"""Weapon parts. Every mount records a socket (kind 'weapon', position, forward, weapon type) so a game
knows where each gun is and what it is. Weapons fire forward (+x).

Two mounts:
  mount()     on a top (or belly) hull face: cannon, laser, rail_cannon, rotary (turning guns), missile pod (or
              "launcher": torpedo tubes, vls cells), rocket pod, railgun
  tip_mount() on a wing tip face (fighters): fixed gun, laser or a missile on a rail

Turning guns are built in three pieces: a fixed ring on the hull, a head (the housing) that turns
about the mount's up axis, and the gun (barrels) that tips up and down in the head. The head and gun faces are
tagged in the face layer 'turret' (2t+1 head, 2t+2 gun for turret t of the list `turrets`), so the export can
cut them out into their own nodes.
"""
import math
import bmesh, spaceship_generator as sg
import paint
from geometry import mesh as topology
from mathutils import Vector, Matrix

ROT_X = Matrix.Rotation(math.pi / 2, 4, 'Y')   # turn a z-axis cone/cylinder to point along +x
ROT_Y = Matrix.Rotation(math.pi / 2, 4, 'X')   # ... or along y


class Kit:
    """Tiny helper that makes boxes and cylinders and remembers which verts it made."""
    def __init__(self, bm):
        self.bm = bm; self.made = []; self.mats = []   # (verts, material, part: None = fixed, 'head' or 'gun', turret)
        self.turret = None                              # number of the turning gun being built, if any

    def box(self, cen, sx, sy, sz, mat=None, part=None, *, lid=None):
        """Optional lid = (up sign, rim width, depth) on the deck-facing side."""
        res = bmesh.ops.create_cube(self.bm, size=1, matrix=Matrix.Translation(cen) @ Matrix.Diagonal((sx, sy, sz, 1)))
        if lid:
            z, rim, depth = lid
            self._recess(res['verts'], Vector((0, 0, z)), rim, depth, mat, sg.Material.hull_dark, part)
        else:
            self._keep(res['verts'], mat, part)

    def tube(self, cen, r, length, mat=None, segs=8, r2=None, axis='x', part=None, caps=True, *, mouth=None):
        """Cylinder (or cone, r2) along x, y or z. caps=False leaves both ends open.
        caps='front' omits a buried rear cap. A mouth = (rim width, depth,
        inner material) insets the forward cap."""
        if (mouth or caps == 'front') and (axis != 'x' or not caps):
            raise ValueError('A muzzle needs a capped, forward-facing tube')
        m = Matrix.Translation(cen) @ {'x': ROT_X, 'y': ROT_Y, 'z': Matrix.Identity(4)}[axis]
        res = bmesh.ops.create_cone(self.bm, cap_ends=bool(caps), segments=topology.sides(segs), radius1=r,
                                    radius2=r if r2 is None else r2, depth=length, matrix=m)
        if caps == 'front':
            faces = {f for v in res['verts'] for f in v.link_faces}
            self.bm.faces.remove(min(faces, key=lambda f: f.calc_center_median().x))
        if mouth:
            rim, depth, inner = mouth
            self._recess(res['verts'], Vector((1, 0, 0)), rim, depth, mat, inner, part)
        else:
            self._keep(res['verts'], mat, part)

    def _recess(self, verts, axis, rim, depth, mat, inner, part):
        """Sink one cap inside its rim. Keep the original envelope and the
        entire recess on the same moving part, even for a luminous lens."""
        faces = {f for v in verts for f in v.link_faces}
        cap = max(faces, key=lambda f: axis.dot(f.calc_center_median()))
        cap.normal = axis            # exactly: a computed one varies in its last bits with the cap's first corner (memory order)
        bmesh.ops.inset_individual(self.bm, faces=[cap], thickness=rim, depth=-depth, use_even_offset=True)
        self._keep([*verts, *cap.verts], mat, part)
        # More specific material overrides are applied last by finish().
        _, _, moving, turret = self.mats[-1]
        self.mats.append((set(cap.verts), inner, moving, turret))

    def block(self, cen, foot, top, h, z=1, unit=1.0, mat=None, part=None):
        """Box of height h with a smaller top: foot and top are (back x, front x, half width) from cen in units of
        unit, the top on the side z points to. Gives sloped fronts and sides (turret housings)."""
        res = bmesh.ops.create_cube(self.bm, size=1)
        for v in res['verts']:
            lv = top if v.co.z * z > 0 else foot
            v.co = cen + Vector(((lv[1] if v.co.x > 0 else lv[0]) * unit, math.copysign(lv[2] * unit, v.co.y), v.co.z * h))
        self._keep(res['verts'], mat, part)

    def beam(self, a, b, t, mat=None, part=None):
        """A square-section beam t thick from point a to point b (a truss member)."""
        d = b - a; up = 'Y' if abs(d.normalized().z) > .99 else 'Z'
        m = Matrix.Translation((a + b) / 2) @ d.to_track_quat('X', up).to_matrix().to_4x4() @ Matrix.Diagonal((d.length, t, t, 1))
        res = bmesh.ops.create_cube(self.bm, size=1, matrix=m)
        self._keep(res['verts'], mat, part)

    def sphere(self, cen, r, mat=None, segs=12, rings=8, part=None):
        res = bmesh.ops.create_uvsphere(self.bm, u_segments=topology.sides(segs), v_segments=topology.sides(rings), radius=r, matrix=Matrix.Translation(cen))
        self._keep(res['verts'], mat, part)

    def _keep(self, verts, mat, part=None):
        self.made.extend(verts); self.mats.append((set(verts), mat, part if self.turret is not None else None, self.turret))

    def finish(self, default=sg.Material.hull_dark, layer=None):
        """Paint the new faces: each piece its own material, the rest dark gun-metal. With a face layer, the moving
        pieces of turning gun t are marked 2t+1 (head) and 2t+2 (gun). The fixed ring gets -2t-2
        so the clearance test can distinguish its own joint from a neighbouring mount."""
        made = set(self.made)
        for g in self.bm.faces:
            vs = set(g.verts)
            if not vs & made: continue
            mat = default; tag = 0
            for piece, m, part, t in self.mats:
                if vs <= piece:
                    if m is not None: mat = m
                    if part: tag = 2 * t + (1 if part == 'head' else 2)
                    elif t is not None: tag = -2 * (t + 1)
            g.material_index = mat
            if layer is not None and tag: g[layer] = tag


GLOW = sg.Material.glow_disc
HULL = sg.Material.hull


# detail levels of turning guns (0 = as built on the ship; 1-3 = the turret's LODs, export.py): sides per round piece
SIDES = {'trunnion': (8, 6, 4, 4), 'sleeve': (6, 4), 'barrel': (8, 6), 'brake': (6, 4), 'joined': (4, 4, 4, 3),
         'ring': (6, 4, 4, 3)}


def _ring_mat(w):
    """The fixed ring's material: sovereign turrets stand on a gold (trim) collar."""
    return paint.TRIM if w.get('look') == 'sovereign' else None


def _bearing(K, base, r, z, *, laser=False, mat=None):
    """Seat the wide end on the deck, including on an inverted mount.
    The fixed ring never moves or changes size between turret LODs."""
    mid, height, foot, crown, sides = (.15, .3, .9, .75, 10) if laser else (.17, .35, 1, .9, 12)
    if z < 0:
        foot, crown = crown, foot
    K.tube(base + Vector((0, 0, z * mid * r)), foot * r, height * r, segs=sides, r2=crown * r, axis='z', mat=mat)


def _cannon(K, base, r, z, w, d=0):
    """A ring on the hull; on it a low housing with a sloped front and sides, which turns; in its front a round
    trunnion with the barrels, which tips: each barrel a recoil sleeve, a slim tube and a muzzle brake.
    Detail d >= 2 (far LODs) joins each barrel into one plain tube. Faction looks (w['look']): corsair guns carry a
    shield plate on the housing's front; sovereign housings stand on a gold collar."""
    at = lambda x, y, h: base + Vector((x * r, y * r, z * h * r))
    _bearing(K, base, r, z, mat=_ring_mat(w))
    K.block(at(-.05, 0, .54), (-.9, .72, .66), (-.68, .3, .46), r * .52, z, r, part='head')   # housing, .28-.8 r
    nb = w.get('barrels', 2); gap = .42
    if w.get('look') == 'outlaw':                                                          # a slab of armour in front
        K.block(at(.41, 0, .535), (-.1, .15, gap * (nb - 1) / 2 + .42), (-.16, -.025, gap * (nb - 1) / 2 + .3), r * .51, z, r, part='head')
    K.tube(at(.45, 0, .55), r * .17, r * (gap * (nb - 1) + .36), segs=SIDES['trunnion'][d], axis='y', part='gun')
    for b in range(nb):
        y = (b - (nb - 1) / 2) * gap
        if d >= 2:
            K.tube(at(1.3, y, .55), r * .085, r * 1.5, segs=SIDES['joined'][d], part='gun'); continue
        K.tube(at(.8, y, .55), r * .1, r * .5, segs=SIDES['sleeve'][d], part='gun')            # recoil sleeve
        K.tube(at(1.5, y, .55), r * .065, r * 1.0, segs=SIDES['barrel'][d], part='gun', caps=False)   # barrel
        brake = w.get('look') == 'outlaw' and d == 0
        K.tube(at(1.98, y, .55), r * .095, r * .16, segs=SIDES['brake'][d], part='gun',
               mouth=(.027 * r, .045 * r, sg.Material.hull_dark) if brake else None)
    return at(0, 0, .85)


def _laser(K, base, r, z, w, d=0):
    """A low ring; on it a flat plate with two cheeks, which turns; between the cheeks the gun, which tips: a drum
    with a capacitor block behind, a sleeve, a long barrel with glowing focus rings and a glowing tip.
    Detail d >= 2 (far LODs) joins sleeve and barrel into one plain tube."""
    at = lambda x, y, h: base + Vector((x * r, y * r, z * h * r))
    _bearing(K, base, r, z, laser=True, mat=_ring_mat(w))
    K.block(at(0, 0, .325), (-.62, .56, .56), (-.52, .44, .48), r * .11, z, r, part='head')  # plate, .27-.38 r
    for s in (-1, 1):
        K.block(at(.02, s * .45, .55), (-.38, .36, .105), (-.16, .14, .055), r * .36, z, r, part='head')
    K.tube(at(0, 0, .5), r * .16, r * .78, segs=SIDES['trunnion'][d], axis='y', part='gun')   # drum
    # The breech tilts down as the barrel lifts. Keep it inside the trunnion's deck clearance.
    K.box(at(-.2, 0, .5), r * .2, r * .4, r * .16, part='gun')                               # capacitor
    L = r * 2.4 * w.get('barrel', 1.0); x0 = .6; g = at(0, 0, .5)
    if d >= 2:
        K.tube(g + Vector((r * .1 + (r * (x0 - .1) + L) / 2, 0, 0)), r * .09, r * (x0 - .1) + L, segs=SIDES['joined'][d], part='gun')
    else:
        # The sleeve's back at .09 r is buried inside the pivot drum. Its
        # exposed end stays at .7 r, enclosing the open barrel.
        K.tube(at(.395, 0, .5), r * .12, r * .61, segs=SIDES['barrel'][d], part='gun',
               caps='front' if d == 0 else True)
        K.tube(g + Vector((r * x0 + L / 2, 0, 0)), r * .075, L, segs=SIDES['barrel'][d], part='gun', caps=False)
    for t in (.3, .6):
        K.tube(g + Vector((r * x0 + L * t, 0, 0)), r * .16, r * .1, segs=SIDES['ring'][d], mat=GLOW, part='gun')
    # Keep the original radius and reach, including when two guns pass each other.
    lens = (.033 * r, .04 * r, GLOW) if d == 0 and w.get('look') == 'sovereign' else None
    K.tube(g + Vector((r * x0 + L + r * .05, 0, 0)), r * .13, r * .1, segs=SIDES['ring'][d],
           mat=None if lens else GLOW, mouth=lens, part='gun')
    return at(0, 0, .8)


def _rail_cannon(K, base, r, z, w, d=0):
    """Vanguard heavy turret: a ring, a low faceted housing (steep sloped front and sides, a raised rear block), which
    turns; in its front a trunnion with paired rail barrels (two flat rails each, glowing coils between), which tips.
    Detail d >= 2 joins each barrel's rails into one box, d 3 drops the coils."""
    at = lambda x, y, h: base + Vector((x * r, y * r, z * h * r))
    _bearing(K, base, r, z)
    K.block(at(-.05, 0, .54), (-.95, .8, .7), (-.6, .2, .4), r * .52, z, r, part='head')     # housing, .28-.8 r
    K.block(at(-.62, 0, .77), (-.32, .32, .42), (-.21, .2, .34), r * .32, z, r, part='head')
    if d == 0:
        # Side armour wraps the trunnion but stays inside the housing's
        # plan bounds. Its size also determines the in-game damage scale.
        for side in (-1, 1):
            K.block(at(-.06, side * .55, .55), (-.63, .62, .14), (-.4, .32, .06),
                    r * .4, z, r, part='head')
    nb = w.get('barrels', 2); gap = .46
    K.tube(at(.45, 0, .55), r * .17, r * (gap * (nb - 1) + .4), segs=SIDES['trunnion'][d], axis='y', part='gun')
    for b in range(nb):
        y = (b - (nb - 1) / 2) * gap
        if d >= 2:
            K.box(at(1.35, y, .55), r * 1.7, r * .2, r * .16, part='gun')
        else:
            for s in (-1, 1):
                K.box(at(1.35, y + s * .07, .55), r * 1.7, r * .05, r * .2, part='gun')       # rails
            K.box(at(.68, y, .55), r * .36, r * .26, r * .24, part='gun')                    # breech
        if d < 3:
            for t in (.95, 1.45):
                K.box(at(t, y, .55), r * .08, r * .12, r * .14, mat=GLOW, part='gun')       # coils
    return at(0, 0, .85)


def _rotary(K, base, r, z, w, d=0):
    """Corsair gatling turret: a ring, a squat box housing with an ammunition drum lying across its back (centred:
    turret pieces stay symmetric in y), which turns; in its front a trunnion with a six-barrel cluster round a spindle,
    a front shroud and a muzzle ring, which tips. Detail d >= 2 makes the cluster one fat tube."""
    at = lambda x, y, h: base + Vector((x * r, y * r, z * h * r))
    _bearing(K, base, r, z)
    K.block(at(-.1, 0, .54), (-.64, .62, .6), (-.44, .45, .5), r * .52, z, r, part='head')
    K.tube(at(-.72, 0, .56), r * .25, r * .9, segs=SIDES['trunnion'][d], axis='y', part='head')
    K.tube(at(.45, 0, .55), r * .17, r * .62, segs=SIDES['trunnion'][d], axis='y', part='gun')
    L = r * 1.5 * w.get('barrel', 1.0); g = at(0, 0, .55); x0 = .62
    K.tube(g + Vector((r * .62, 0, 0)), r * .26, r * .3, segs=SIDES['ring'][d], part='gun')        # shroud
    if d >= 2:
        K.tube(g + Vector((r * x0 + L / 2, 0, 0)), r * .2, L, segs=SIDES['joined'][d], part='gun')
    else:
        for k in range(6):
            a = 2 * math.pi * k / 6
            K.tube(g + Vector((r * x0 + L / 2, math.cos(a) * r * .14, math.sin(a) * r * .14 * z)), r * .05, L,
                   segs=SIDES['sleeve'][d], part='gun', caps=False)
        K.tube(g + Vector((r * x0 + L / 2, 0, 0)), r * .06, L * 1.02, segs=4, part='gun')             # spindle
    # Preserve the outer rim used by the clearance sweep. Sink its centre
    # behind the six tips. At LOD1 the square ring is too narrow for that
    # recess, so pull it back. Joined barrels keep a closed end.
    clamp = L - min(.06 * r, L * .28) if d == 1 else L * .97
    K.tube(g + Vector((r * x0 + clamp, 0, 0)), r * .23, r * (.08 if d == 1 else .1),
           segs=SIDES['ring'][d], part='gun', mouth=(.012 * r, .052 * r, sg.Material.hull_dark) if d == 0 else None)
    return at(0, 0, .85)


def _rocket(K, base, r, z, w):
    """Corsair rocket pod (fixed, unguided): a slab-sided box on a foot, its front a dense grid of short tubes,
    each with a dark mouth."""
    cols, rows = w.get('tubes', [4, 3])
    bx, by, bz = r * 1.3, r * (.3 * cols + .2), r * (.3 * rows + .2)
    c = base + Vector((0, 0, z * (bz / 2 + r * .12)))
    K.box(base + Vector((0, 0, z * r * .06)), bx * .6, by * .6, r * .12)            # foot
    K.box(c, bx, by, bz, mat=HULL)
    for i in range(cols):
        for j in range(rows):
            p = c + Vector((bx / 2 + r * .03, (i - (cols - 1) / 2) * r * .3, (j - (rows - 1) / 2) * r * .3))
            K.tube(p, r * .12, r * .08, segs=6, mat=HULL, mouth=(.032 * r, .054 * r, sg.Material.hull_dark))
    return c + Vector((0, 0, z * bz / 2))


def gatling(K, p, R, Lb):
    """A fixed six-barrel gatling built forward (+x) from point p on a front face (the corsair fighter's starboard boom,
    design_system type2_corsair_fighter: the long rotary cluster reaching past the bow): a round collar on the face, the
    motor drum, a shroud ring, six barrels round a spindle reaching Lb past the drum, a clamp ring round their middle and
    a muzzle ring, the barrel tips standing out of it. R: the cluster's radius. -> the muzzle point (its socket)."""
    x = lambda dx, y=0.0, z=0.0: p + Vector((dx, y, z))
    K.tube(x(R * .25), R * 1.15, R * .5, segs=10)                                  # collar on the boom's front
    K.tube(x(R * 1.2), R * 1.05, R * 1.4, segs=8, mat=HULL)                        # motor drum
    x1 = R * 1.9
    K.tube(x(x1 + R * .1), R * .95, R * .2, segs=8)                                # shroud ring
    for k in range(6):
        a = 2 * math.pi * k / 6 + math.pi / 6
        K.tube(x(x1 + Lb / 2, math.cos(a) * R * .58, math.sin(a) * R * .58), R * .2, Lb, segs=6, caps=False)   # open barrels
    K.tube(x(x1 + Lb / 2), R * .22, Lb, segs=6, caps=False)                        # spindle
    K.tube(x(x1 + Lb * .45), R * .9, R * .18, segs=8)                              # clamp ring
    K.tube(x(x1 + Lb - R * .45), R * 1.1, R * .8, segs=8, caps=False)              # muzzle brake: an open drum round the tips
    return x(x1 + Lb + R * .15)


def rocket_box(K, p, sx, sy, sz, cols, rows):
    """A fixed rocket pod facing forward (the corsair fighter's boom, under its gatling): a box reaching sx forward from
    p (the middle of its back), its front a grid of round tube mouths. -> the middle of its front (its socket)."""
    c = p + Vector((sx / 2, 0, 0)); K.box(c, sx, sy, sz, mat=HULL)
    r = min(sy / cols, sz / rows) * .36
    K.box(c + Vector((sx / 2 + r * .02, 0, 0)), r * .04, sy * .96, sz * .96)                   # a dark face behind the mouths
    for i in range(cols):
        for j in range(rows):
            K.tube(c + Vector((sx / 2 + r * .15, (i - (cols - 1) / 2) * sy / cols, (j - (rows - 1) / 2) * sz / rows)), r, r * .3, segs=6, mat=HULL, caps=False)
    return c + Vector((sx / 2 + r * .6, 0, 0))


def _vls(K, base, r, z, w):
    """Vanguard vertical launch cells (fixed): a low flush armoured block, its top a grid of hatches each a raised
    frame round a dark lid."""
    cols, rows = w.get('tubes', [3, 2])
    bx, by, h = r * (.55 * cols + .3), r * (.55 * rows + .3), r * .3
    c = base + Vector((0, 0, z * h / 2))
    K.block(c, (-bx / 2 / r, bx / 2 / r, by / 2 / r), (-bx / 2 / r + .12, bx / 2 / r - .12, by / 2 / r - .12), h, z, r, mat=HULL)
    for i in range(cols):
        for j in range(rows):
            p = c + Vector(((i - (cols - 1) / 2) * r * .55, (j - (rows - 1) / 2) * r * .55, z * h / 2))
            K.box(p, r * .44, r * .44, r * .06, mat=HULL, lid=(z, r * .045, r * .022))
    return c + Vector((0, 0, z * (h / 2 + r * .1)))


def _missile(K, base, r, z, w):
    """Box launcher with a grid of tubes on its front; a missile nose sits in each tube."""
    cols, rows = w.get('tubes', [3, 2])
    bx, by, bz = r * 1.6, r * (.45 * cols + .3), r * (.45 * rows + .3)
    c = base + Vector((0, 0, z * (bz / 2 + r * .1)))
    K.box(base + Vector((0, 0, z * r * .05)), bx * .7, by * .7, r * .1)          # foot
    K.box(c, bx, by, bz, mat=HULL)
    for i in range(cols):
        for j in range(rows):
            y = (i - (cols - 1) / 2) * r * .45; zz = (j - (rows - 1) / 2) * r * .45
            p = c + Vector((bx / 2 + r * .06, y, zz))
            K.tube(p, r * .17, r * .14)                                        # tube rim
            K.tube(p + Vector((r * .1, 0, 0)), r * .11, r * .14, r2=0.0, mat=HULL)   # nose cone
    return c + Vector((0, 0, z * bz / 2))


def _torpedo(K, base, r, z, w, fx):
    """Torpedo launcher (weapon missile with "launcher": "torpedo", destroyers): tubes[0] long tubes side by side along
    x on a low saddle, a breech block across their backs, two clamp bands each, a dark muzzle ring and a torpedo nose
    in each mouth. 3.4 r long, at most .9 of the face, so it stays on its segment (the fore turret is on the next).
    A boxed pod of short tubes (_missile) read as a small crate from a few metres off. The socket is ahead of the
    noses, between the tubes."""
    n = w.get('tubes', [2, 1])[0]; tr = r * .36; gap = r * .08; L = min(r * 3.4, fx * .9)
    span = n * 2 * tr + (n - 1) * gap
    h = base + Vector((0, 0, z * (r * .12 + tr)))                                  # the tubes' axis
    K.box(base + Vector((0, 0, z * r * .06)), L * .8, span * .8, r * .12)           # saddle
    K.box(h + Vector((-L / 2 - r * .15, 0, 0)), r * .5, span + r * .1, 2.1 * tr)    # breech
    for i in range(n):
        p = h + Vector((0, (i - (n - 1) / 2) * (2 * tr + gap), 0))
        K.tube(p, tr, L, mat=HULL)                                                   # tube
        for k in (-.25, .2):
            K.tube(p + Vector((L * k, 0, 0)), tr * 1.1, r * .12)                     # clamp bands
        K.tube(p + Vector((L / 2 + r * .04, 0, 0)), tr * 1.12, r * .08)              # muzzle ring
        K.tube(p + Vector((L / 2 + r * .12, 0, 0)), tr * .72, r * .3, r2=0.0, mat=HULL)   # torpedo nose
    return h + Vector((L / 2 + r * .5, 0, 0))


def _railgun(K, base, r, z, w, fx):
    """Spinal gun: a long pair of rails over the hull, glowing coils between them, a heavy breech at the back."""
    L = fx * w.get('length', 1.3); h = base + Vector((0, 0, z * r * .55))
    K.box(base + Vector((-L * .1, 0, z * r * .2)), r * 2.0, r * 1.3, r * .4)       # mount
    K.box(h + Vector((-L * .12, 0, 0)), r * 1.4, r * 1.0, r * .7)                  # breech
    for s in (-1, 1):
        K.box(h + Vector((L / 2 - L * .05, s * r * .28, 0)), L, r * .14, r * .35)  # rails
    n = w.get('coils', 4)
    for k in range(n):
        K.box(h + Vector((L * (.12 + .7 * k / max(n - 1, 1)), 0, 0)), r * .14, r * .7, r * .55, mat=GLOW)
    K.box(h + Vector((L * .95, 0, 0)), r * .3, r * .85, r * .6)                    # muzzle block
    return h + Vector((0, 0, z * r * .35))


TYPES = {'cannon': _cannon, 'laser': _laser, 'missile': _missile, 'railgun': _railgun,
         'rail_cannon': _rail_cannon, 'rotary': _rotary, 'rocket': _rocket}
# turning guns: height of the head's turning point (the housing's foot) and of the gun's tipping point, in gun sizes r
PIVOTS = {'cannon': (.275, .55), 'laser': (.275, .5), 'rail_cannon': (.275, .55), 'rotary': (.275, .55)}
FIXED = ('railgun', 'missile', 'rocket', 'prism_beam')   # weapons that don't turn: launchers and spinal guns


def muzzle_reach(kind, w):
    """Furthest forward point in radii, including the longer of the detailed and joined LOD barrels."""
    if kind == 'laser': return max(.7, .7 + 2.4 * w.get('barrel', 1.0))
    if kind == 'rotary': return max(.77, .67 + 1.515 * w.get('barrel', 1.0))
    return 2.2 if kind == 'rail_cannon' else 2.06


def mount(bm, face, w, up, sockets, turrets=None, H=None, skip=()):
    """Weapons in a row along x on a hull face. w['weapon'] picks the type (cannon by default).
    Gun size follows the face and H, the bare hull's height (shipspec.build), so parts built earlier don't change it
    (without H: the height of everything built so far). skip: points the pedestal check ignores (superstructures).
    A turning gun also goes into turrets: socket index, weapon, up, and where the head turns and the gun tips."""
    c = face.calc_center_bounds(); xs = [v.co.x for v in face.verts]; ys = [v.co.y for v in face.verts]
    fx, fy = max(xs) - min(xs), max(ys) - min(ys); n = w.get('count', 2); z = 1 if up else -1
    kind = w.get('weapon', 'cannon')
    if H is None: zs_all = [v.co.z for v in bm.verts]; H = max(zs_all) - min(zs_all)
    rmin = max(fy * .2, H * .16)
    n = min(n, max(1, int(fx / (2.4 * rmin)))) if rmin > 0 else n
    r = max(min(fx / (n * 2.4), fy * .3), rmin) * w.get('size', 1.0)
    offset = 0
    if kind in PIVOTS:
        # Reserve each barrel AND the following turret's back on their own segments. The ring
        # extends one radius aft. Apply this after the recipe size multiplier, also for a single gun.
        reach = muzzle_reach(kind, w)
        pitch = fx / n
        r = min(r, pitch / (1.1 + reach), fy * .46)
        offset = min(0, pitch / 2 - (reach + .05) * r)
    elif w.get('launcher') == 'vls':
        cols, rows = w.get('tubes', [3, 2])
        r = min(r, .9 * fx / (.55 * cols + .3), .9 * fy / (.55 * rows + .3), H * .24)
    K = Kit(bm); hull = [v for v in bm.verts if v not in skip]; layer = bm.faces.layers.int.get('turret')
    def raised(base, reach):
        """If the hull in front of the gun stands higher than this face, put the gun on a pedestal
        level with it, so it doesn't fire into the next hull step."""
        near = [v.co.z for v in hull if base.x - r <= v.co.x <= base.x + reach and abs(v.co.y - c.y) < r]
        if not near: return base
        zt = max(near) if up else min(near)
        if (zt - base.z) * z > r * .1:
            K.box(Vector((base.x, base.y, (base.z + zt) / 2)), r * 1.7, r * 1.5, abs(zt - base.z), mat=HULL)
            return Vector((base.x, base.y, zt))
        return base
    for k in range(n):
        x = min(xs) + fx * (k + .5) / n + offset; base = Vector((x, c.y, c.z))
        if kind in PIVOTS:
            # Seat on the local deck plane, even on tapered hulls. A shallow bevelled shoe
            # spans the slope underneath the ring instead of leaving the downhill edge floating.
            slope = -face.normal.x / face.normal.z
            rise = abs(slope) * r
            base.z += slope * (x - c.x) + z * rise
            if rise > .002 * r:
                K.tube(base - Vector((0, 0, z * rise)), r * 1.03, 2 * rise + .02 * r,
                       segs=12, axis='z', mat=HULL)
        mnt = 'fixed' if kind in FIXED or w.get('fixed') else 'turret'    # guns turn (unless the part says fixed: fighters), launchers and spinal guns don't
        if kind == 'railgun':
            b = Vector((min(xs) + fx * .35, c.y, c.z))
            top = _railgun(K, raised(b, fx * w.get('length', 1.3)), r, z, w, fx)
        else:
            # A turret's barrel already fits its own deck. A VLS lifts vertically out of the hatch.
            # Only forward launchers need a pedestal to see over the next hull step.
            if kind not in PIVOTS and w.get('launcher') != 'vls':
                base = raised(base, r * 3.5)
            turning = mnt == 'turret' and turrets is not None and layer is not None and kind in PIVOTS
            if turning:
                K.turret = len(turrets); yaw, tip = PIVOTS[kind]
                turrets.append({'socket': len(sockets), 'weapon': kind, 'up': z, 'args': (kind, base.copy(), r, z, dict(w)),
                                'yaw': base + Vector((0, 0, z * r * yaw)), 'pitch': base + Vector((0, 0, z * r * tip))})
            launch = {'torpedo': lambda: _torpedo(K, base, r, z, w, fx), 'vls': lambda: _vls(K, base, r, z, w)}.get(w.get('launcher'))
            top = launch() if launch else TYPES[kind](K, base, r, z, w); K.turret = None
        sockets.append(('weapon', top, Vector((1, 0, 0)), kind, mnt, z, w.get('launcher')))
    K.finish(layer=layer)
    return K.made


def build_turret(t, d):
    """Turning gun t (an entry of mount()'s turrets) built again at detail d (SIDES), alone in a bmesh of its own:
    -> (head bmesh, gun bmesh) in build coordinates, material indices as on the ship. export.py makes the turret's
    LODs from these, so far away a barrel stays a tube with fewer sides instead of a flattened strip."""
    kind, base, r, z, w = t['args']
    bm = bmesh.new(); layer = bm.faces.layers.int.new('turret'); K = Kit(bm); K.turret = 0
    TYPES[kind](K, base, r, z, w, d); K.turret = None; K.finish(layer=layer)
    out = []
    for part in (1, 2):                                   # 1 head, 2 gun; the ring (0) stays with the hull
        b = bm.copy(); lay = b.faces.layers.int.get('turret')
        bmesh.ops.delete(b, geom=[f for f in b.faces if f[lay] != part], context='FACES')
        b.faces.layers.int.remove(lay); out.append(b)
    bm.free()
    return out


def tip_mount(bm, face, w, sockets):
    """Fixed gun or missile on a wing tip. The wing tip face points sideways (normal ~ +y).
    Its socket sits just past the muzzle (or the missile's nose), where a shot starts.
    drop lowers a gun on a forward-raked pylon, in multiples of the pod sizing unit h."""
    c = face.calc_center_bounds(); n = face.normal.copy()
    xs = [v.co.x for v in face.verts]; zs = [v.co.z for v in face.verts]
    chord = max(xs) - min(xs); th = max(zs) - min(zs)
    kind = w.get('weapon', 'cannon'); s = w.get('size', 1.0)
    h = max(th * 2.6, chord * .3) * s; K = Kit(bm)
    pc = c + n * (h * (.16 if kind == 'missile' else .38))       # seat the rail or pod slightly inside the tip
    if kind == 'missile':
        K.box(pc + Vector((0, 0, -h * .1)), chord * .7, h * .35, h * .25)                 # rail
        m = pc + Vector((chord * .05, 0, -h * .55))
        Lm = chord * .95
        K.tube(m, h * .32, Lm, mat=HULL)                                                   # body
        K.tube(m + Vector((Lm / 2 + h * .25, 0, 0)), h * .32, h * .5, r2=0.0, mat=HULL)     # nose
        for a in (0, 1):                                                                   # tail fins
            K.box(m + Vector((-Lm / 2 + h * .15, 0, 0)), h * .3, h * (1.1 if a else .12), h * (.12 if a else 1.1))
        K.tube(m + Vector((-Lm / 2 - h * .05, 0, 0)), h * .2, h * .1, mat=GLOW)            # motor
        top = m + Vector((Lm / 2 + h * .55, 0, 0))                                         # just past the nose
    else:
        if w.get('drop'):
            drop = w['drop'] * h
            # The wide upper shoe overlaps the wing. Sink the lower foot into the gun housing.
            seat = c + n * (h * .21)
            K.block(seat + Vector((0, 0, -drop / 2)), (-.16 * chord, .42 * chord, h * .17),
                    (-.36 * chord, .34 * chord, h * .28), drop + th * .6, mat=HULL)
            pc += Vector((chord * .14, 0, -drop))
        K.box(pc, chord * .9, h * .8, h * .8)                                              # gun pod
        K.box(pc + Vector((chord * .45, 0, 0)), chord * .2, h * .6, h * .6)               # tapered front
        L = chord * w.get('barrel', .8); br = h * (.16 if kind == 'laser' else .2)
        mz = pc + Vector((chord * .55 + L / 2, 0, 0))
        if kind == 'cannon' and w.get('look') == 'regular':
            # A paired gauss barrel with one fixed hardpoint on each outrigger.
            for side in (-1, 1):
                p = mz + Vector((0, side * h * .15, 0))
                K.tube(p, h * .082, L)
                K.tube(p + Vector((L * .32, 0, 0)), h * .11, h * .12, mat=GLOW)
        elif kind == 'laser':
            K.tube(mz, br, L)
            K.tube(mz + Vector((-L * .2, 0, 0)), br * 1.8, h * .12, mat=GLOW)
            K.tube(mz + Vector((L / 2 + h * .04, 0, 0)), br * 1.4, h * .08, mat=GLOW)
        else:
            K.tube(mz, br, L)
            K.tube(mz + Vector((L / 2 - h * .1, 0, 0)), br * 1.5, h * .2)                  # muzzle brake
        top = mz + Vector((L / 2 + h * .15, 0, 0))                                         # just past the muzzle
    sockets.append(('weapon', top, Vector((1, 0, 0)), kind, 'fixed', 1))
    K.finish()
    return K.made
