"""Low-relief armour on the keel, flanks and decks around fixed launchers."""
import bpy  # register bmesh
import bmesh
import spaceship_generator as sg
from .mesh import split_face, walls


def _inset(bm, face, width, depth, material):
    bmesh.ops.inset_individual(bm, faces=[face], thickness=width, depth=depth, use_even_offset=True)
    for side in walls(face):
        side.material_index = material


def _plate(bm, face, unit, relief):
    """A recessed gasket, then a sloped rim returning at most to skin level."""
    # Keep both slopes below the high profile's bevel angle. A second
    # bevel at a T-junction can fold the long outer rim over the hull.
    depth = unit * .003
    _inset(bm, face, unit * .015, -depth, sg.Material.hull_dark)
    _inset(bm, face, unit * .041, depth * relief, sg.Material.hull)


def flank_panels(bm, face, unit, look):
    """Keep the joint away from the hull bevel. The smaller cover is aft
    on Vanguard hulls and forward on Corsair hulls."""
    _inset(bm, face, unit * .225, 0, sg.Material.hull)
    xs = [v.co.x for v in face.verts]
    share = .30 if look == 'regular' else .68
    aft, fore = split_face(bm, face, 0, [min(xs) + (max(xs) - min(xs)) * share])
    # Slide the ends on the existing edges so the seam follows the hull slope.
    seam = set(aft.verts).intersection(fore.verts)
    for v, plate in zip(sorted(seam, key=lambda v: v.co.z), (aft, fore)):
        edge = next(e for e in plate.edges if v in e.verts and e.other_vert(v) not in seam)
        v.co += (edge.other_vert(v).co - v.co).normalized() * (.085 * unit)
    cover, shield = (aft, fore) if look == 'regular' else (fore, aft)
    _plate(bm, cover, unit, .60)
    _plate(bm, shield, unit, .95)


def keel_panels(bm, face):
    """Short access cover aft, long tapered central shield between recessed cheeks."""
    unit = min(e.calc_length() for e in face.edges)
    _inset(bm, face, .055 * unit, 0, sg.Material.hull)
    xs = [v.co.x for v in face.verts]
    aft, fore = split_face(bm, face, 0, [min(xs) + .26 * (max(xs) - min(xs))])
    _plate(bm, aft, unit, .55)
    half = .27 * unit
    left, spine, right = split_face(bm, fore, 1, [-half, half])
    # Taper the shared seams along the deck, not just the plate's bevel.
    mid = spine.calc_center_bounds().x
    for v in spine.verts:
        if v.co.x > mid:
            v.co.y *= .54
    _plate(bm, left, unit, .45)
    _plate(bm, right, unit, .45)
    _plate(bm, spine, unit, 1)


def launcher_panels(bm, face, mount):
    """Keep the actual launcher footprint on its original plane. Only cut the
    surrounding deck if two side guards and two end covers fit inside it."""
    if not face.is_valid or len(face.verts) != 4 or face.normal.z < .99 or not mount:
        return False
    c = face.calc_center_bounds()
    unit = min(e.calc_length() for e in face.edges)
    if unit < .25 or abs(c.y) > 1e-5:
        return False
    # Use the narrower end of a tapered deck, not its bounding box.
    room_x = min(abs(v.co.x - c.x) for v in face.verts)
    room_y = min(abs(v.co.y) for v in face.verts)
    hx = max(abs(p.x - c.x) for p in mount) + unit * .065
    hy = max(abs(p.y) for p in mount) + unit * .065
    if min(room_x - hx, room_y - hy) < unit * .22:
        return False
    _inset(bm, face, unit * .05, 0, sg.Material.hull)
    starboard, lane, port = split_face(bm, face, 1, [-hy, hy])
    for guard in (port, starboard):
        # Slope the ends along the outer edge, even on a pitched deck.
        end = sorted(guard.verts, key=lambda v: abs(v.co.y))[-2:]
        a, b = sorted(end, key=lambda v: v.co.x)
        edge = b.co - a.co
        a.co += edge * .09
        b.co -= edge * .17
        _plate(bm, guard, unit, .95)
    aft, _, fore = split_face(bm, lane, 0, [c.x - hx, c.x + hx])
    _plate(bm, aft, unit, .45)
    _plate(bm, fore, unit, .7)
    return True
