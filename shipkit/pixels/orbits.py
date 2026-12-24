"""Pure edits and orbit geometry shared by Studio and the 2D system command."""
import math

from .engine import asset_name
from .spec import CATALOG, NO_NORMALS, number, validate


CENTRE_TYPES = {"Star", "Black Hole"}


def check_tree(data):
    """Validate before constructing any path, rendering or following parent links."""
    if (not isinstance(data, dict) or not isinstance(data.get('centre'), dict)
            or not isinstance(data.get('bodies'), list)):
        raise ValueError('expected a PixelPlanets 2D system.json (centre, bodies)')
    centre = data['centre']
    parents = {}
    names = set()
    for item in [centre, *data['bodies']]:
        if not isinstance(item, dict):
            raise ValueError('invalid body')
        name = asset_name(item.get('name'))
        if name.casefold() in names:
            raise ValueError(f'duplicate name: {name}')
        names.add(name.casefold())
        errors, _ = validate(item.get('spec'))
        if errors:
            raise ValueError(f'{name}: {errors[0]}')
        kind = item['spec']['type']
        if item is centre:
            if name == 'StarLight':
                raise ValueError('StarLight is reserved for the centre light')
            if kind not in CENTRE_TYPES:
                raise ValueError('the centre must be Star or Black Hole')
            continue
        if kind in NO_NORMALS:
            raise ValueError('only planets, gas giants and asteroids go on an orbit')
        for key in ('orbit', 'period', 'phase', 'diameter'):
            value = item.get(key, 1 if key == 'diameter' else None)
            if not number(value) or (key in ('orbit', 'diameter') and not 0 < value < 1e38):
                raise ValueError(f'invalid {key}: {value}')
        parents[name] = asset_name(item.get('around'))
        if parents[name] == 'Orbit_' + name:
            raise ValueError('orbit node name conflicts with parent')
    for name in parents:
        seen = set()
        while name != centre['name']:
            if name in seen or name not in parents:
                raise ValueError(f'cyclic orbit or missing parent: {name}')
            seen.add(name)
            name = parents[name]


def ordered(data):
    """Parents first, even after moving an older planet under a newer one."""
    children = {}
    for body in data['bodies']:
        children.setdefault(body['around'], []).append(body)
    pending = [data['centre']]
    while pending:
        body = pending.pop()
        yield body
        pending.extend(reversed(children.get(body['name'], [])))


def create(name, spec):
    data = {'centre': {'name': name, 'spec': spec}, 'bodies': []}
    check_tree(data)
    return data


def period_for(radius):
    if not number(radius) or not 0 < radius < 1e38:
        raise ValueError('--orbit must be positive')
    return round(4 * (radius / 40) ** 1.5, 1)


def put(data, name, spec, orbit, *, around=None, period=None, phase=None, diameter=None):
    """Upsert as the CLI does, without mutating the original snapshot or the source spec."""
    bodies = data['bodies'].copy()
    old = next((b for b in bodies if b['name'] == name), None)
    settings = dict(spec)
    settings.setdefault('normal_map', settings['type'] not in NO_NORMALS)
    body = dict(old or {})
    body.update(name=name, spec=settings, orbit=orbit,
                around=around or body.get('around', data['centre']['name']))
    for key, value, default in (('period', period, period_for(orbit)),
                                ('phase', phase, (len(bodies) * 137.5) % 360),
                                ('diameter', diameter, None)):
        if value is not None:
            body[key] = value
        elif default is not None:
            body.setdefault(key, default)
    if old:
        bodies[bodies.index(old)] = body
    else:
        bodies.append(body)
    result = dict(data, bodies=bodies)
    check_tree(result)
    return result


def remove(data, name):
    bodies = data['bodies']
    if not any(b['name'] == name for b in bodies) or any(b['around'] == name for b in bodies):
        raise ValueError('choose an orbiting body without moons')
    result = dict(data, bodies=[b for b in bodies if b['name'] != name])
    check_tree(result)
    return result


def diameter(body):
    px = body['spec'].get('pixels', 100)
    return body.get('diameter', min(px) if isinstance(px, list) else px)


def extent(body):
    return diameter(body) * CATALOG[body['spec']['type']]['relative_scale'] / 2


def overlaps(data):
    """Conservative sprite footprints including halos and rings. Warn, never reject."""
    items = {b['name']: b for b in ordered(data)}
    siblings = {}
    for body in data['bodies']:
        parent = items[body['around']]
        reach = extent(parent) + extent(body)
        if body['orbit'] < reach:
            yield body['name'], parent['name'], reach
        group = siblings.setdefault(body['around'], [])
        for other in group:
            gap = extent(other) + extent(body)
            if abs(other['orbit'] - body['orbit']) < gap:
                yield body['name'], other['name'], gap
        group.append(body)


def positions(data, seconds):
    """orbit.gd uses screen coordinates and inherits translation only from each parent."""
    points = {data['centre']['name']: (0., 0.)}
    for body in ordered(data):
        if 'around' not in body or body is data['centre']:
            continue
        x, y = points[body['around']]
        angle = math.radians(body['phase'])
        period = body['period']
        if period:
            angle += math.tau * (math.fmod(seconds, period) / period)
        points[body['name']] = x + body['orbit'] * math.cos(angle), y + body['orbit'] * math.sin(angle)
    return points
