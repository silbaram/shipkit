"""Balance check: does any part look out of proportion with the hull?
A role recipe may set "balance" limits and a "wild_rate" (share of ships allowed to break them), and "tris"
[target low, budget] (design_system/tokens/silhouettes.json game_lod0_tris_target): a ship over the budget is heavy.
build_role() rebuilds a ship with a new variant seed until it passes, so most ships look balanced."""
import re, random as R
import bpy, shipspec as S, roles, arcs, clearance
from profiles import PROFILES

from studio_i18n import tr

# per part kind; values are ratios to the hull (see measure)
DEFAULT_LIMITS = {
    'nac': {'cross': 0.6},                          # engine pods no thicker than ~60% of the hull
    'pod': {'down': 0.5, 'up': 0.6, 'side': 1.0},   # bumps must not hang far below, tower above or stick out sideways
}
WILD_RATE = 0.1
TRIES = 8

def measure(ob, names):
    """Per part: cross = thickness vs hull thickness, len = length vs hull length,
    down/up = how far below/above the hull box (in hull heights), side = how far past the hull side (in half widths)."""
    me = ob.data; a = me.attributes['addr'].data; V = me.vertices; groups = {}
    for p in me.polygons: groups.setdefault(names[a[p.index].value], set()).update(p.vertices)
    def box(vs):
        vs = list(vs); xs = [V[i].co.x for i in vs]; ys = [V[i].co.y for i in vs]; zs = [V[i].co.z for i in vs]
        return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)
    hb = box(set().union(*[v for n, v in groups.items() if re.fullmatch(r'[FR]\d+', n)]))
    HL, HW, HH = hb[1] - hb[0], hb[3] - hb[2], hb[5] - hb[4]
    parts = {}
    for n, vs in groups.items():
        if '@' in n: parts.setdefault(n.split('.')[0], set()).update(vs)
    out = {}
    for k, vs in parts.items():
        one = [i for i in vs if V[i].co.y >= -1e-4] or list(vs)       # one side of a mirrored pair
        b = box(one); y0 = 0 if b[2] < 0 < b[3] else b[2]
        out[k] = {'cross': round(max(b[3] - y0, b[5] - b[4]) / max(HW, HH), 2), 'len': round((b[1] - b[0]) / HL, 2),
                  'down': round(max(hb[4] - b[4], 0) / HH, 2), 'up': round(max(b[5] - hb[5], 0) / HH, 2),
                  'side': round(max(b[3] - hb[3], 0) / (HW / 2), 2)}
    return out

def problems(parts, limits):
    bad = []
    for k, m in parts.items():
        for key, lim in limits.get(k.split('@')[0], {}).items():
            if m[key] > lim: bad.append(f'{k} {key} {m[key]}>{lim}')
    return bad

def limits_for(rc):
    lim = {k: dict(v) for k, v in DEFAULT_LIMITS.items()}
    for k, v in rc.get('balance', {}).items(): lim.setdefault(k, {}).update(v)
    return lim

def game_tris(ob):
    """LOD0 triangles of the ship (hull, turrets at rest, markings) as the game profile exports it: its bevel (1 segment
    on the 'hull' group) whatever profile is being built, so a rebuild for the budget picks the same ship in every pack."""
    bv = ob.modifiers.get('Bevel'); pf = PROFILES['game']
    keep = (bv.segments, bv.limit_method, bv.vertex_group)
    bv.segments, bv.limit_method, bv.vertex_group = pf['bevel_segments'], pf['bevel_limit'], 'hull'
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = ev.to_mesh()
    n = sum(len(p.vertices) - 2 for p in me.polygons); ev.to_mesh_clear()
    bv.segments, bv.limit_method, bv.vertex_group = keep
    return n

def _try(role, seed, t, check, lim, extra, budget=None):
    """Build variant t of ship `seed` -> (sp, ob, s, res, bad, blocked, heavy, unlit). res['tris'] = game_tris; unlit:
    lamps on but no nav pair (design_system checklist 5; a corsair's boom hides much of its side)."""
    extra = extra or {}
    sp = roles.ship_from_role(role, seed if t == 0 else f'{seed}r{t}', extra.get('look'),
                              extra.get('variant'), extra.get('family_seed'))
    sp.update(extra)
    return evaluate(sp, check, lim, budget)


def evaluate(sp, check, lim, budget):
    """Assemble this exact spec and measure it once, without choosing any more parts."""
    ob, s, res = S.build(sp)
    bad = problems(measure(ob, res['names']), lim) if check else []
    sockets = arcs.weapons_of(res, s.get('symmetry_y'), with_launcher=True)
    weps = [(k, p - res['com'], m, u, launcher) for k, p, m, u, launcher in sockets]
    res['arcs'] = arcs.measure(ob, weps, ob.dimensions.x, arcs.lamp_faces(ob, res['names']))
    blocked = clearance.limit_arcs(ob.data, res, s.get('symmetry_y'))
    if check: blocked += arcs.problems(res['arcs'])
    else: blocked = []
    res['tris'] = game_tris(ob)
    heavy = [f"{res['tris']} tris > {budget}"] if check and budget and res['tris'] > budget else []
    unlit = ['no nav lamps'] if check and s.get('lights', True) and not any(k in ('nav', 'nav1') for k, *_ in res['lights']) else []
    return sp, ob, s, res, bad, blocked, heavy, unlit


def edit_part(original, part):
    """Keep the original retry, colours and markings. An invalid edit never triggers another roll."""
    import assembly, catalog
    from validation import design
    spec, _, old_s, old_res, info = original
    edited = catalog.with_part(spec, part)
    recipe = roles.recipe_for(spec['role'], spec['look'])
    def weapons(res, s):
        return [(k, m) for k, _, m, _ in arcs.weapons_of(res, s.get('symmetry_y'))]
    expected = weapons(old_res, old_s)
    sp, ob, s, res, bad, blocked, heavy, unlit = evaluate(edited, True, limits_for(recipe), recipe['tris'][1])
    signatures = design.design_signatures()
    required = [*signatures[sp['look']][sp['role']], part]
    issues = roles.check(sp, S.measure(ob)) + design.design_problems(sp, ob, s, res, signatures)
    issues += [tr('Joint check {0} {1}', kind, key) for kind, key in assembly.mount_issues(sp, ob, res, required)]
    if weapons(res, s) != expected: issues.append(tr('The weapon layout has changed.'))
    issues += [tr('Firing arc ') + msg for msg in blocked] + [tr('Triangle budget ') + msg for msg in heavy] + unlit
    issues += [tr('Proportions ') + msg for msg in bad if not info['wild'] or msg not in info['bad']]
    if issues:
        raise ValueError(tr('Part swap failed · ') + ' / '.join(issues))
    return sp, ob, s, res, dict(info, wild=bool(bad), bad=bad, blocked=[], heavy=[], unlit=[])

def build_role(role, seed, check=True, extra=None):
    """Build ship `seed` of a role. Returns (spec, ob, s, res, info).
    info: wild, tries, bad (out of proportion), blocked (weapons that can't fire; see arcs.py), heavy (over the
    recipe's tri budget), unlit (no nav lamps). A ship that breaks a limit, has a blocked weapon, is heavy or unlit is
    rebuilt with a new variant seed. If every try fails, the try with the fewest problems is rebuilt and returned. res['arcs'] holds each
    weapon's firing arc, res['tris'] its game LOD0 triangles."""
    rc = roles.recipe(role)
    lk = (extra or {}).get('look') or roles.look(role, seed, rc)   # a rebuild (variant seed) keeps the ship's look
    rl = roles.recipe_for(role, lk, rc); lim = limits_for(rl); budget = (rl.get('tris') or [0, 0])[1]
    extra = {'look': lk, 'marks': roles.marks(role, seed, rc, lk), **(extra or {})}   # and its markings
    wild = R.Random(f'{role}|{seed}|wild').random() < rc.get('wild_rate', WILD_RATE)
    best = None                                                   # (problem count, try index)
    for t in range(TRIES):
        sp, ob, s, res, bad, blocked, heavy, unlit = _try(role, seed, t, check, lim, extra, budget)
        if not blocked and not heavy and not unlit and (not bad or wild):   # a gun that can't fire, a heavy or unlit ship is never "odd"
            return sp, ob, s, res, {'wild': wild and bool(bad), 'tries': t + 1, 'bad': bad, 'blocked': [], 'heavy': [], 'unlit': []}
        n = len(bad) + len(blocked) + len(heavy) + len(unlit)
        if best is None or n < best[0]: best = (n, t)
    sp, ob, s, res, bad, blocked, heavy, unlit = _try(role, seed, best[1], check, lim, extra, budget)   # same seed -> same ship
    return sp, ob, s, res, {'wild': False, 'tries': TRIES, 'bad': bad, 'blocked': blocked, 'heavy': heavy, 'unlit': unlit}
