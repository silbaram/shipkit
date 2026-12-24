"""Role recipes: pick a coherent set of parts for a ship type, then check the result against the recipe."""
import random as R
import paint
from geometry import blueprint
from geometry.streams import stream
from catalog import HERE, LOOKS, builds, family_for, look, recipe, recipe_for, role_names, shares

def hold_layout(sp, ranges):
    """Dimension the occupied cargo stations after choosing equipment. Each dimension has its own stream."""
    layout = {}
    for p in sp['parts']:
        name = p['use']
        if name not in ranges: continue
        key = name + '@' + p['at']
        def draw(k, bounds):
            return round(stream(sp['seed'], f'hold.{key}.{k}').uniform(*bounds), 3)
        fit = {}
        for prop, bounds in ranges[name].items():
            if isinstance(bounds[0], list):
                fit[prop] = [draw(f'{prop}.{i}', pair) for i, pair in enumerate(bounds)]
            else:
                fit[prop] = draw(prop, bounds)
        layout[key] = fit
    return layout


def ship_from_role(name, seed, lk=None, variant=None, family_seed=None):
    base = recipe(name); lk = lk or look(name, seed, base); rc = recipe_for(name, lk, base); r = R.Random(f'{name}|{seed}')
    if variant:
        family = rc['family']
        if family_seed is None: raise ValueError('variant requires a family seed')
        # A layout retry may change detailing, but never the platform, nose or physical size.
        r = R.Random(f"{name}|{family['id']}|{family_seed}")
        rc.update(hull=[family['hull']], engines=[family['engines']] * 2, nose=family.get('nose', rc['nose']),
                  slots=family['slots'] + family['variants'][variant])
    sp = {'seed': f'{name}-{seed}', 'role': name, 'hull': r.choice(rc['hull']), 'nose': r.choice(rc['nose']),
          'engines': r.randint(*rc['engines']), 'pod_rate': rc['pod_rate'], 'symmetry_y': True, 'parts': [],
          'colors': paint.faction_colors(lk, R.Random(f'{name}|{seed}|accent')),   # own stream: parts stay as they were
          'size': round(r.uniform(*rc['size']), 1), 'look': lk}
    sp['marks'] = marks(name, seed, base, lk)
    ranges = family.get('proportion_ranges') if variant else None
    ranges = ranges or rc.get('proportion_ranges')
    if ranges:
        # Keep the part draws independent of the proportions. A family shares the same cross-section.
        shape_seed = family_seed if variant else seed
        shape = R.Random(f'{name}|{shape_seed}|proportions')
        dims = blueprint.part(sp['hull'])['proportions']
        sp['proportions'] = [round(d * shape.uniform(lo, hi), 4)
                             for d, (lo, hi) in zip(dims, ranges, strict=True)]
    if variant:
        sp.update(family=family['id'], family_seed=family_seed, variant=variant)
        if 'chamfer' not in blueprint.part(sp['hull']):
            sp['chamfer'] = round(stream(f'{name}-{family_seed}', 'chamfer').uniform(*blueprint.LOOKS[lk]['chamfer']), 3)
        r = R.Random(f"{name}|{family_seed}|{variant}|equipment")
        options = R.Random(f"{name}|{family_seed}|{variant}|equipment-options")
    if 'style' in rc: sp['style'] = rc['style']
    for k in ('windows', 'lights', 'beacon', 'accent_zones', 'rough', 'machinery'):   # cabin windows on/off, lamps on/off, beacon colour (shipspec.add_lights), paint.paint's zones, the look's detail (shipspec.LOOKS)
        if k in rc: sp[k] = rc[k]
    spine = blueprint.part(sp['hull'])['spine']             # segments this hull and nose make: R0.. and F0..
    names = {'base'} | {f'R{i}' for i in range(len(spine['rear']))}   # base: the middle block the spine grows from
    names |= {f'F{i}' for i in range(len(spine['front']) + len(blueprint.part(sp['nose'])['segments']))}
    # named anchors ("main": "F0", "flank": ["base", "R1"]): the recipe's defaults, which a hull may remap to its own
    # segments, so one recipe fits hulls of different layouts
    nf = len(spine['front']) + len(blueprint.part(sp['nose'])['segments'])
    alias = {'tip': f'F{nf - 1}', **rc.get('anchors', {}), **blueprint.part(sp['hull']).get('anchors', {})}   # tip: the bow's last segment
    alias = {k: v if isinstance(v, list) else [v] for k, v in alias.items()}
    for sl in rc['slots']:
        at = [b for a in (sl['at'] if isinstance(sl['at'], list) else [sl['at']]) for b in alias.get(a, [a])]
        if variant and any(a not in names for a in at): raise ValueError(f"{name}/{variant}: missing anchor {sl['at']}")
        at = [a for a in dict.fromkeys(at) if a in names]
        if not at: continue                          # anchor not made by this hull, nose or wing
        if r.random() < (sl.get('chance', 1) if variant else sl['chance']):
            p = r.choice(sl['pick'])
            settings = sl.get('set', {})
            if variant and 'options' in sl:
                settings = {**settings, **options.choice(sl['options'])}
            for a in at: sp['parts'].append({'use': p, 'at': a, **settings})
            if blueprint.part(p).get('name'): names.add(blueprint.part(p)['name'])   # e.g. a wing makes a 'wingtip' anchor
    fixed_forward(sp)
    if not variant and rc.get('hold_ranges'):
        sp['hold_layout'] = hold_layout(sp, rc['hold_ranges'])
    if not variant and rc.get('shape_ranges'):
        # Keep dimensions out of the equipment list and independent of all other draws.
        sp['shape'] = {k: round(stream(sp['seed'], 'shape.' + k).uniform(*bounds), 3)
                       for k, bounds in rc['shape_ranges'].items()}
    return sp

def marks(name, seed, rc=None, lk=None):
    """The ship's markings (shipspec.plan_marks), from its own stream so its parts stay as they were (a rebuild keeps
    the base seed's, balance.build_role), by faction (the recipe's "marks", its look's own over them):
      regular (vanguard): a hull number (prefix and digits, e.g. FF-214) in clean stencil, the fleet emblem (maybe beside
        the number), thin crimson or cobalt tactical stripes across the bow (accent 'stripes');
      outlaw (corsair): worn paint, an odd number or none, an outlaw emblem or none, often kill tallies, a burnt-orange
        slash on the bow (accent 'slash'), hazard stripes only here and there;
      sovereign: a short clean number (SX-01, 01), a ring-and-wing emblem, a fine gold line along the sides (accent
        'line'), few labels, no hazard stripes.
    labels: each flat face's chance of a small stencil label; hazard: a label's chance of being hazard stripes."""
    base = rc or recipe(name); lk = lk or look(name, seed, base); rc = recipe_for(name, lk, base)
    r = R.Random(f'{name}|{seed}|marks'); m = rc.get('marks', {})
    num = lambda n: str(r.randint(1, 9)) + ''.join(str(r.randrange(10)) for _ in range(n - 1))
    if lk == 'outlaw':
        pre = ''.join(r.choice('ABCDEFGHJKLMNPRSTVXZ') for _ in range(r.randint(1, 2))) if r.random() < .4 else ''
        n = (pre + '-' if pre else '') + num(r.randint(2, 4))
        out = {'style': 'worn', 'number': n if r.random() < .75 else None, 'emblem': f'outlaw.{r.randrange(6)}' if r.random() < .75 else None,
               'side_emblem': False, 'tally': r.random() < m.get('tally', .45), 'labels': m.get('labels', .1), 'hazard': max(m.get('hazard', 0), .15),
               'accent': m.get('accent', 'slash')}
        if m.get('number_at'): out.update(number=num(m.get('digits', 2)), number_at=m['number_at'])   # a short number, always
        if m.get('band'): out['band'] = m['band']
        return out
    pre = r.choice(m['prefix']) if m.get('prefix') else ''
    if lk == 'sovereign':
        n = (pre + '-' if pre else '') + '0' + str(r.randint(1, 9)) if r.random() < .6 else (pre + '-' if pre else '') + num(2)
        return {'style': 'clean', 'number': n, 'emblem': f"sovereign.{r.randrange(4)}", 'side_emblem': False,
                'tally': False, 'labels': m.get('labels', .1) * .5, 'hazard': 0, 'accent': m.get('accent', 'line')}
    return {'style': 'clean', 'number': (pre + '-' if pre else '') + num(m.get('digits', 3)),
            'emblem': f"navy.{r.choice(m.get('emblems', [0]))}", 'side_emblem': r.random() < m.get('side_emblem', .5),
            'tally': False, 'labels': m.get('labels', .1), 'hazard': m.get('hazard', 0), 'accent': m.get('accent', 'stripes')}

FIXED_AHEAD = ('railgun', 'prism_beam')      # spinal guns: nothing may stand over the hull in front of them

def fixed_forward(sp):
    """A spinal gun (railgun, prism beam) can't turn, so nothing may sit on top of the hull in front of it: swap it
    with any top weapon on a segment further forward (front segments count up towards the nose)."""
    def top(p):
        q = blueprint.part(p['use']); return q.get('kind') == 'turret' and q.get('face') != 'bottom' and p['at'][0] == 'F'
    for p in sp['parts']:
        q = blueprint.part(p['use'])
        if q.get('kind') != 'turret' or q.get('weapon') not in FIXED_AHEAD or p['at'][0] != 'F': continue
        ahead = [o for o in sp['parts'] if o is not p and top(o) and int(o['at'][1:]) > int(p['at'][1:])]
        if ahead:
            o = max(ahead, key=lambda o: int(o['at'][1:])); p['at'], o['at'] = o['at'], p['at']

def check(sp, m):
    """Recipe rules: parts it must have or must not have, and one nozzle per engine."""
    rc = recipe_for(sp['role'], sp.get('look') or 'regular'); used = [p['use'] for p in sp['parts']]; bad = []
    for h in rc['must']['has']:
        if not any(u.startswith(h) for u in used): bad.append('missing ' + h)
    for n in rc['must']['not']:
        if any(u.startswith(n) for u in used): bad.append('forbidden ' + n)
    want = expected_engines(sp)
    if m['nozzles'] != want: bad.append(f'nozzles {m["nozzles"]}!={want}')
    return bad

def expected_engines(sp):
    """Nozzles a ship should have: the rear cap's, plus each engine pod's (part kind nacelle: "nozzles", 1 or
    [across, rows]), mirrored to two."""
    def per(q):
        k = q.get('nozzles', 1); return k[0] * k[1] if isinstance(k, list) else k
    return sp['engines'] + 2 * sum(per(q) for p in sp['parts'] for q in [blueprint.part(p['use'])] if q.get('kind') == 'nacelle')
