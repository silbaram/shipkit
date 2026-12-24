"""Build the same data-only star system for either Godot project, without NumPy."""
import math
import random

PLANETS = ('terran', 'gas', 'ice', 'desert', 'ocean', 'lava')
TEMPERATURES = (3200, 5700, 9800)
MOON_TYPES = ('rock', 'ice', 'volcanic')
MOON_VARIANTS = 4
CLEARANCE_M = 8000

# The nearer world sits lower in the chase view. Keep the sun and pilot framing fixed.
def default_layout():
    return _planetary_orbits({
        'version': 3, 'seed': None,
        'star': {'kind': 'star', 'direction': [0.85, 0.15, 0.10], 'distance_m': 150000,
                 'radius_m': 6000, 'temperature_k': 9800},
        'planets': [
            {'kind': 'gas', 'direction': [0.385, 0.125, -0.92], 'distance_m': 55000,
             'radius_m': 5000, 'ring': {'width': 1.0, 'opacity': 1.0, 'tint': [1, 1, 1]}, 'moons': []},
            {'kind': 'terran', 'direction': [-0.485, -0.092, -0.87], 'distance_m': 12000,
             'radius_m': 1800, 'moons': [
                 {'id': 'moon', 'kind': 'moon', 'offset_m': [2880, 1060, 815], 'radius_m': 350,
                  'period_s': 1200}]}
        ]
    })


def direction(yaw, elevation):
    return [round(c, 8) for c in (math.sin(yaw)*math.cos(elevation), math.sin(elevation),
                                  -math.cos(yaw)*math.cos(elevation))]


def position(body):
    return [v * body['distance_m'] / math.hypot(*body['direction']) for v in body['direction']]


def extent(body):
    """Conservative radius including the whole orbit of each satellite and the belt."""
    size = body['radius_m'] * (2.65 if 'ring' in body else 1.0)
    for moon in body.get('moons', []):
        orbit = moon['orbit_m'] if 'orbit_m' in moon else math.hypot(*moon['offset_m'])
        size = max(size, orbit + moon['radius_m'])
    return size


def fields(layout):
    """Only package the extra textures referenced by this particular system."""
    return [b['field'] for p in layout['planets'] for b in (p, *p['moons']) if 'field' in b]


def _unit(v):
    length = math.hypot(*v)
    return tuple(c/length for c in v)


def _sub(a, b):
    return tuple(x-y for x, y in zip(a, b))


def _dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def _cross(a, b):
    x, y, z = a
    u, v, w = b
    return (y*w-z*v, z*u-x*w, x*v-y*u)


def _fleet_gap(star, radial, tangent):
    # Minimise |star + radial*cos(t) + tangent*sin(t)| over the whole circle.
    projection = math.hypot(_dot(star, radial), _dot(star, tangent))
    return math.sqrt(max(0, _dot(star, star) + _dot(radial, radial) - 2*projection))


def _pair_gap(a, b, u, v):
    # For equal periods the separation is the length of d*cos(t) + e*sin(t).
    # Its squared minimum is the smaller eigenvalue of the 2x2 Gram matrix.
    d, e = _sub(a, u), _sub(b, v)
    x, y = _dot(d, d), _dot(e, e)
    return math.sqrt(max(0, (x+y-math.hypot(x-y, 2*_dot(d, e)))*0.5))


def _planetary_orbits(layout):
    """Keep the opening frame. Lock overlapping radial bands to the same period."""
    star = position(layout['star'])
    planets = []
    for p in layout['planets']:
        radial = _sub(position(p), star)
        planets.append((math.hypot(*radial), extent(p), radial, p))
    groups = []
    for row in sorted(planets, key=lambda v: v[0]-v[1]):
        radius, size, _, _ = row
        if not groups or radius-size > outer+100:
            groups.append([])
            outer = radius+size
        groups[-1].append(row)
        outer = max(outer, radius+size)

    def candidates(radial, size):
        # Start perpendicular to the star-fleet plane so the starting point
        # is the closest approach. Try other tilts if two paths converge.
        side = _unit(_cross(star, radial))
        if side[1] < 0:
            side = tuple(-v for v in side)
        normal = _unit(_cross(radial, side))
        for step in range(12):
            delta = math.radians(((step+1)//2)*(15 if step%2 else -15))
            axis = tuple(x*math.cos(delta)+y*math.sin(delta) for x, y in zip(normal, side))
            tangent = _cross(axis, radial)
            if _fleet_gap(star, radial, tangent) >= CLEARANCE_M+size+5:
                yield axis, tangent
                yield tuple(-v for v in axis), tuple(-v for v in tangent)

    def assign(group, chosen):
        if len(chosen) == len(group):
            return True
        _, size, radial, p = group[len(chosen)]
        for axis, tangent in candidates(radial, size):
            if any(_pair_gap(radial, tangent, a, b) < size+r+5 for a, b, r in chosen):
                continue
            if assign(group, chosen + [(radial, tangent, size)]):
                p['orbit'] = {'axis': list(axis), 'period_s': period}
                return True
        return False

    for group in groups:
        radius = sum(row[0] for row in group)/len(group)
        period = round(108000*(radius/150000)**1.5)
        if not assign(group, []):
            raise ValueError('no safe planetary orbit for this layout')
    validate(layout)
    return layout


def _orbit_frame(planet, star, moon):
    # Same orientation as sky_system.gd: rotate the projected up axis about the
    # star direction and follow the circle from conjunction toward axis x sun.
    x, y, z = sun = _unit([a-b for a, b in zip(star, planet)])
    flat = math.hypot(x, z)
    inc = math.radians(moon['inclination_deg'])
    c, s = math.cos(inc), math.sin(inc)
    tangent = ((z*c-x*y*s)/flat, flat*s, (-x*c-z*y*s)/flat)
    return sun, tangent


def _on_orbit(center, frame, radius, phase):
    angle = math.radians(phase)
    c, s = radius*math.cos(angle), radius*math.sin(angle)
    return tuple(p + a*c + b*s for p, a, b in zip(center, *frame))


def _disc(center, radius):
    return _unit(center), math.asin(radius/math.hypot(*center))


def _gap(a, b):
    cosine = sum(x*y for x, y in zip(a[0], b[0]))
    return math.acos(max(-1, min(1, cosine))) - a[1] - b[1]


# Angular footprint of the hull and both wings at the initial chase distance.
_PILOT = [(direction(yaw, -0.31), 0.123) for yaw in (-0.137, 0.0, 0.137)]


def _framed_direction(index, azimuth, altitude, ratio):
    # Make room for the fighter without re-rolling the system. The flanking
    # worlds move outwards, the lower one downwards. Rear worlds are unaffected.
    for _ in range(10):
        disc = direction(azimuth, altitude), math.asin(ratio)
        if min(_gap(disc, piece) for piece in _PILOT) >= 0.011:
            break
        if index < 2:
            azimuth += math.copysign(0.02, azimuth)
        else:
            altitude -= 0.02
    return direction(azimuth, altitude)


def _opening_phases(layout):
    """Keep the actual orbits. Only move the start time if a disc is obscured."""
    star = position(layout['star'])
    occupied = [*_PILOT, _disc(star, layout['star']['radius_m'])]
    for p in layout['planets']:
        ring = p.get('ring')
        edge = 1.22 + 0.76*ring['width'] if ring else 1
        occupied.append(_disc(position(p), p['radius_m']*edge))
    for p in layout['planets']:
        center = position(p)
        for moon in p['moons']:
            frame = _orbit_frame(center, star, moon)
            best = -math.inf
            # Search both ways from the original phase. Prefer a 0.6 degree gap.
            for i in range(24):
                phase = moon['phase_deg'] + (i+1)//2 * (15 if i%2 else -15)
                pos = _on_orbit(center, frame, moon['orbit_m'], phase)
                disc = _disc(pos, moon['radius_m'])
                gap = min(_gap(disc, other) for other in occupied)
                if gap > best:
                    best, chosen, start = gap, disc, phase
                    if best >= 0.011:
                        break
            moon['phase_deg'] = start
            occupied.append(chosen)


def _satellite_fields(seed):
    # Up to ten moons. Cycle three materials and shuffle each bank without
    # replacement, so even two rocky moons have distinct craters.
    rng = random.Random('shipkit-moons/v2/' + seed)
    materials = rng.sample(MOON_TYPES, len(MOON_TYPES))
    maps = {k: rng.sample(range(MOON_VARIANTS), MOON_VARIANTS) for k in materials}
    for _ in range(MOON_VARIANTS):
        for k in materials:
            yield k, f'moon_{k}_{maps[k].pop()}'


def validate(layout):
    placed = []
    paths = []
    star = position(layout['star'])
    for body in [layout['star'], *layout['planets']]:
        center, size = position(body), extent(body)
        if body['distance_m'] - size < CLEARANCE_M:
            raise ValueError('orbit overlaps the fleet')
        if any(math.dist(center, p) < size + r for p, r in placed):
            raise ValueError('overlapping planet systems')
        placed.append((center, size))
        if body is not layout['star'] and layout['version'] >= 3:
            orbit = body.get('orbit', {})
            axis = orbit.get('axis', [])
            period = orbit.get('period_s', 0)
            radial = _sub(center, star)
            radius = math.hypot(*radial)
            if (len(axis) != 3 or not math.isclose(math.hypot(*axis), 1.0)
                    or not abs(_dot(axis, radial)) < 1e-5 or not 0 < period < math.inf):
                raise ValueError('invalid planetary orbit')
            tangent = _cross(axis, radial)
            if _fleet_gap(star, radial, tangent) < CLEARANCE_M+size:
                raise ValueError('planetary orbit overlaps the fleet')
            for a, b, r, t in paths:
                gap = _pair_gap(radial, tangent, a, b) if t == period else abs(radius-math.hypot(*a))
                if gap < size+r:
                    raise ValueError('overlapping planetary orbits')
            paths.append((radial, tangent, size, period))
        outer = body['radius_m'] * (2.65 if 'ring' in body else 1.0)
        for moon in body.get('moons', []):
            orbit = moon['orbit_m'] if 'orbit_m' in moon else math.hypot(*moon['offset_m'])
            if orbit - moon['radius_m'] <= outer or moon['period_s'] <= 0:
                raise ValueError('overlapping or invalid satellite orbit')
            outer = orbit + moon['radius_m']


def generate(seed=None):
    if seed is None:
        return default_layout()
    rng = random.Random('shipkit-system/v1/' + seed)
    # Keep the v1 draw order for star, planet kinds, rings and moon counts.
    # One prominent world, one smaller companion, then lower and rear views.
    framing = random.Random('shipkit-framing/v2/' + seed)
    prominent = framing.randrange(2)
    maps = _satellite_fields(seed)
    # Keep the order of the bodies and the RNG draws. Assign the near orbit
    # to the prominent world whichever side it occupies. This gives genuine
    # translational parallax, including for the moons and instanced belts.
    near = ((-0.54, -0.38), (-0.12, -0.015), (16500, 21200), (0.143, 0.158))
    far = ((0.32, 0.49), (0.035, 0.12), (43500, 55000), (0.078, 0.093))
    lanes = [near, far] if prominent == 0 else [far, near]
    lanes.extend([
        ((-0.61, 0.61), (-0.62, -0.48), (41000, 73000), (0.051, 0.096)),
        ((2.58, 3.50), (-0.36, 0.54), (63000, 99000), (0.051, 0.096)),
        ((-2.14, -1.28), (-0.54, 0.45), (35000, 80000), (0.051, 0.096)),
    ])
    side = rng.choice((-1, 1))
    star = dict(kind='star', direction=direction(rng.uniform(1.33, 1.95), rng.uniform(0.05, 0.33)),
                temperature_k=rng.choice(TEMPERATURES), distance_m=rng.randint(135000, 170000),
                radius_m=rng.randint(5200, 8300))
    kinds = rng.sample(PLANETS, rng.randint(2, len(lanes)))
    planets = []
    for i, kind in enumerate(kinds):
        yaw, elevation, dist, scale = lanes[i]
        distance = round(rng.uniform(*dist))
        radius = round(distance * rng.uniform(*scale))
        tilt = [rng.choice((-1, 1)) * rng.randint(14, 34), rng.randint(-27, 27)]
        azimuth = rng.uniform(*yaw) * (side if i < 3 else 1)
        altitude = rng.uniform(*elevation)
        planet = dict(kind=kind, direction=_framed_direction(i, azimuth, altitude, radius/distance),
                      distance_m=distance, radius_m=radius, tilt_deg=tilt, moons=[])
        if kind not in ('gas', 'terran'):
            planet['field'] = kind
        ringed = rng.random() < {'gas': 0.82, 'ice': 0.50, 'ocean': 0.15}.get(kind, 0.1)
        if ringed:
            planet['ring'] = dict(width=round(rng.uniform(0.68, 1.0), 3),
                                  opacity=round(rng.uniform(0.67, 1.05), 3),
                                  tint=rng.choice([[0.76, 0.96, 1.18], [1.09, 0.93, 0.8], [1, 1, 1]]))
        count = rng.randint(1 if i == 0 else 0, 2)
        for j in range(count):
            material, field = next(maps)
            orbit = round(radius * ((3.04 if ringed else 1.98) + 0.87*j + rng.uniform(0, 0.13)))
            # The plane contains the direction to the star, so every orbit has two conjunctions.
            planet['moons'].append(dict(id=f'{kind}_moon_{j+1}', kind='moon',
                material=material, field=field,
                radius_m=round(radius*rng.uniform(0.115, 0.205)), orbit_m=orbit,
                period_s=rng.randint(900, 1280) + j*680 + orbit//24,
                inclination_deg=rng.randint(-42, 42), phase_deg=180*j+rng.randint(-40, 40)))
        # Reserve the whole swept volume, not just the visible positions at t=0.
        envelope = math.ceil(extent(planet))
        planet['distance_m'] = max(distance, CLEARANCE_M + envelope + 200)
        for other in planets:
            required = envelope + math.ceil(extent(other)) + 200
            if math.dist(position(planet), position(other)) < required:
                planet['distance_m'] = other['distance_m'] + required
        planets.append(planet)
    result = dict(version=3, seed=seed, star=star, planets=planets)
    _opening_phases(result)
    return _planetary_orbits(result)
