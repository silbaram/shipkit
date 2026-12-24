"""Resolve JSON parts, shape parameters and faction defaults before mesh construction."""
import os
import copy
import catalog
from .streams import stream, use


DEFAULT_STYLE = {   # same odds as the original generator
    'rear':   [['engine', .25], ['cylinder', .25], ['grid', .25], ['lights', .25]],
    'front':  [['antenna', .30], ['grid', .30], ['lights', .40]],
    'top':    [['antenna', .30], ['grid', .10], ['cylinder', .30], ['none', .30]],
    'bottom': [['disc', .25], ['grid', .50], ['none', .25]],
    'side':   [['grid', .60], ['lights', .40]],   # no spheres: they clash with the panelled hull; no decorative guns: real ones have sockets
}

# ---- fill in whatever the spec leaves out ------------------------------------

PARTS_DIR = os.path.join(catalog.HERE, 'parts')

_parts = {}
def part(name):
    if name not in _parts: _parts[name] = catalog.load_json(os.path.join(PARTS_DIR, name + '.json'), f"part '{name}'")
    return copy.deepcopy(_parts[name])

def fit_shape(q, at, shape):
    """Fit a fresh part to the ship. Both interchangeable drills keep their own base length."""
    if q.get('name') in ('wingtip', 'cutter') and 'span' in q:
        q['span'] *= shape.get('span', 1)
        # Twin arms use their forward angle instead of the hull-relative sweep.
        if 'cant_deg' in q:
            q['cant_deg'] += shape.get('cant_deg', 0)
        else:
            q['sweep'] = q.get('sweep', .6) + shape.get('sweep', 0)
        if 'lift' in shape:
            q['lift'] = q.get('lift', 0) + shape['lift']
    elif q.get('kind') == 'boom':
        q['out'] = q.get('out', .4) * shape.get('boom_gap', 1)
        q['shift_x'] = q.get('shift_x', .15) + shape.get('boom_shift', 0)
    elif q.get('kind') == 'nacelle' and at != 'wingtip':
        # Move a stern pod on its pylon without moving the hull stations or turrets.
        if 'engine_gap' in shape:
            q['engine_gap'] = shape['engine_gap']
        if 'engine_shift' in shape:
            q['shift_x'] = q.get('shift_x', 0) + shape['engine_shift']
    elif q.get('kind') == 'drill':
        q['length'] = q.get('length', 1) * shape.get('drill', 1)
    elif q.get('shape') == 'hopper':
        # Vary the space between bins along the spine, keeping the side walls aligned.
        length, width = q.get('cover', [.86, .8])
        q['cover'] = [length * shape.get('cover', 1), width]
        q['wall'] = q.get('wall', .3) * shape.get('wall', 1)


def assemble(spec):
    """Turn hull/nose/parts references into a plain spec. Overrides in the ship spec win."""
    s = copy.deepcopy(spec)
    if 'hull' in s:
        h = part(s.pop('hull'))
        s.setdefault('proportions', h['proportions']); s.setdefault('spine', copy.deepcopy(h['spine']))
        if 'chamfer' in h: s.setdefault('chamfer', h['chamfer'])      # e.g. a boxy cargo hull: flat sides to hold racks
    if 'nose' in s:
        nose = part(s.pop('nose'))['segments']; s['spine']['front'] = s['spine']['front'] + nose
        s['nose_segments'] = len(nose)
    shape = s.get('shape', {})
    for side in ('front', 'rear'):
        if side in shape:
            s['spine'][side] = [{**seg, 'len': seg['len'] * shape[side]} for seg in s['spine'][side]]
    out = []
    for p in s.pop('parts', []):
        fit = s.get('hold_layout', {}).get(p['use'] + '@' + p['at'], {})
        q = {**part(p['use']), **fit}
        if shape: fit_shape(q, p['at'], shape)
        q.update((k, v) for k, v in p.items() if k != 'use')
        out.append(q)
    if out: s['wings'] = s.get('wings', []) + out
    return s

def complete(spec):
    import paint
    s = assemble(spec); sd = s.setdefault('seed', 'ship')
    if 'proportions' not in s:
        r = use(sd, 'body'); s['proportions'] = [round(r.uniform(.75, 2), 3) for _ in range(3)]
    sp = s.setdefault('spine', {})
    for side in ('front', 'rear'):
        if side in sp: continue
        r = use(sd, f'spine.{side}')
        L = round(r.uniform(.3, 1), 3); n = r.randrange(3, 6); segs = []
        for i in range(n):
            r = use(sd, f'spine.{side}.{i}'); seg = {'len': L}
            if r.random() > .1:
                seg['extra'] = r.random() > .75
                if r.random() > .5:
                    sy, sz = r.uniform(1.2, 1.5), r.uniform(1.2, 1.5)
                    if i == n - 1 or r.random() > .5: sy, sz = 1 / sy, 1 / sz
                    seg['scale'] = [round(sy, 3), round(sz, 3)]
                if r.random() > .5:
                    o = r.uniform(.1, .4); seg['offset_z'] = round(-o if r.random() > .5 else o, 3)
                if r.random() > .5:
                    seg['rot_y'] = -5 if r.random() > .5 else 5
            else:
                seg['ribs'] = [r.randint(2, 4), round(r.uniform(.75, .95), 3)]
            segs.append(seg)
        sp[side] = segs
    s.setdefault('pod_rate', .15)
    if s.get('look') not in LOOKS: raise SystemExit(f"spec look {s['look']!r}: use 'regular', 'outlaw', 'sovereign' or leave it out")
    if 'chamfer' not in s: s['chamfer'] = round(use(sd, 'chamfer').uniform(*LOOKS[s.get('look')]['chamfer']), 3)
    s['style'] = {**DEFAULT_STYLE, **s.get('style', {})}   # partial style tables override only their directions
    r = use(sd, 'finish')
    s.setdefault('symmetry_y', r.random() > .5)
    s.setdefault('bevel', round(r.uniform(5, 20), 2))
    if 'colors' not in s:
        r = use(sd, 'colors')
        s['colors'] = {'hull': [round(r.random(), 3), round(r.uniform(.05, .5), 3), round(r.uniform(0, .25), 3)],
                       'glow': [round(r.random(), 3), round(r.uniform(.5, 1), 3)]}
    if 'accent' not in s['colors']:
        s['colors']['accent'] = use(sd, 'accent').choice(paint.ACCENTS)
    if 'marks' not in s:                       # plain specs: a number and the fleet emblem (role ships: roles.marks)
        r = stream(sd, 'marks'); worn = s.get('look') == 'outlaw'
        s['marks'] = {'style': 'worn' if worn else 'clean', 'number': ''.join(str(r.randrange(10)) for _ in range(3)),
                      'emblem': f'outlaw.{r.randrange(6)}' if worn else 'navy.0', 'labels': .1}
    mk = s['marks']
    if mk:
        if mk.get('style', 'clean') not in ('clean', 'worn'): raise SystemExit(f"spec marks.style {mk['style']!r}: use 'clean' or 'worn'")
        bad = [c for c in (mk.get('number') or '') if f"clean.{c}" not in paint.DECALS['cells']]
        if bad: raise SystemExit(f"spec marks.number {mk['number']!r}: no stencil for {''.join(bad)!r} (use {paint.DECALS['chars']})")
        if mk.get('emblem') and mk['emblem'] not in paint.DECALS['cells']: raise SystemExit(f"spec marks.emblem {mk['emblem']!r}: use navy.0-7, outlaw.0-5 or sovereign.0-3")
        if mk.get('accent') not in (None, 'stripes', 'slash', 'line', 'band'): raise SystemExit(f"spec marks.accent {mk['accent']!r}: use 'stripes', 'slash', 'line', 'band' or leave it out")
        if mk.get('number_at') not in (None, 'side', 'top'): raise SystemExit(f"spec marks.number_at {mk['number_at']!r}: use 'side' or 'top'")
        b = mk.get('band')
        if b is not None and not (isinstance(b, dict) and all(0 < x < 1 for x in b.get('at', [.5])) and 0 < b.get('width', .05) < .5):
            raise SystemExit(f"spec marks.band {b!r}: use {{at: [shares of the length from the nose], width: share, tilt: degrees}}")
        mk.setdefault('style', 'clean')
    return s

LOOKS = {   # spec 'look' (role ships draw one, roles.look; the three factions of design_system/): share of plates built
            # as machinery (add_plates), what a picked 'grid' becomes, the chance an undetailed top/side/bottom face gets
            # one more (rough), the chamfer range (share of the cross edge), the nozzle style (NOZZLES), detail swaps
            # (a picked category -> another, after the draws: the streams stay; a front antenna that becomes none is a
            # window band); paint, weapons and marks read it too.
            # No faction gets the box grid (egg-crate rows; they also doubled LOD errors): plating, machinery in it, nor
            # antenna spikes (design_system bans masts and antenna spires; the owner: thin spikes read as masts).
    None:        {'machinery': .28, 'grid': 'grid', 'rough': 0, 'chamfer': (.15, .3), 'nozzle': 'bell', 'swap': {}},
    'regular':   {'machinery': .08, 'grid': 'plates', 'rough': 0, 'chamfer': (.18, .28), 'nozzle': 'square',   # vanguard:
                  'swap': {'antenna': 'none', 'sphere': 'none'}},                                              # flush plating
    'outlaw':    {'machinery': .35, 'grid': 'plates', 'rough': .35, 'chamfer': (.14, .22), 'nozzle': 'ring',  # corsairs:
                  'swap': {'antenna': 'cylinder'}},                                                            # machinery
    'sovereign': {'machinery': .04, 'grid': 'plates', 'rough': 0, 'chamfer': (.24, .34), 'nozzle': 'halo',     # sovereign:
                  'swap': {'antenna': 'none', 'sphere': 'none', 'cylinder': 'none'}},                          # white cowls
}

def pick(r, table):
    v = r.random(); acc = 0
    for cat, p in table:
        acc += p
        if v < acc: return cat
    return table[-1][0]
