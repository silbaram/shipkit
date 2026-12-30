"""Read recipes and plan Shipkit selections without loading Blender or touching an output pack."""
import copy
import json
import os
import re
import random as R
from pathlib import Path
from profiles import FACTIONS, LOOK_OF, PROFILES, ROLES

from studio_i18n import tr

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO_DIR = Path('out') / 'studio'
REQUIRED = ['must', 'pod_rate', 'size', 'hull', 'nose', 'engines', 'slots']
LOOKS = ('regular', 'outlaw', 'sovereign')   # the three factions (design_system/): vanguard navy, corsairs, sovereign


def load_json(path, what):
    """Read a kit JSON file; a missing or broken file says which one and why."""
    try:
        with open(path, encoding='utf-8') as fh: return json.load(fh)
    except FileNotFoundError:
        raise SystemExit(f"{what} not found: {path}")
    except json.JSONDecodeError as e:
        raise SystemExit(f"{what} is not valid JSON: {path} (line {e.lineno}, column {e.colno}: {e.msg})")


def recipe(name):
    path = os.path.join(HERE, 'roles', name + '.json'); rc = load_json(path, f"role '{name}'")
    missing = [k for k in REQUIRED if k not in rc]
    if missing: raise SystemExit(f"role '{name}' ({path}) is missing: {', '.join(missing)}")
    return rc


def role_names():
    return sorted(f[:-5] for f in os.listdir(os.path.join(HERE, 'roles')) if f.endswith('.json'))


def recipe_for(name, lk, rc=None):
    """The recipe as a ship of look lk builds it: the recipe's "looks" entry for lk (any keys: hull, nose, anchors,
    slots, engines, style, marks, ...) over the shared keys, and only the slots whose "looks" list (if any) holds lk."""
    rc = rc or recipe(name); over = rc.get('looks', {}).get(lk) or {}
    out = {**rc, **{k: v for k, v in over.items() if k != 'share'}, 'look': lk}
    # A faction can tune a wing or a nacelle without losing the shared spine ranges.
    if rc.get('shape_ranges') and over.get('shape_ranges'):
        out['shape_ranges'] = {**rc['shape_ranges'], **over['shape_ranges']}
    out['slots'] = [sl for sl in out['slots'] if lk in sl.get('looks', LOOKS)]
    return out


# Each editable station has a finite kit of interchangeable parts. The active recipe
# further restricts that list, including the faction's slot overrides.
PART_GROUPS = {
    'miner': ('tip', ('drill_head', 'drill_long')),
    'fighter': ('R0', ('arm_canted_short', 'arm_canted', 'arm_canted_long')),
}


def part_choices(role, lk, variant=None):
    if variant is not None or role not in PART_GROUPS or (role == 'fighter' and lk != 'regular'):
        return ()
    at, group = PART_GROUPS[role]
    slots = recipe_for(role, lk)['slots']
    return tuple(name for name in group
                 if any(sl['at'] == at and sl.get('chance', 1) > 0 and name in sl['pick'] for sl in slots)
                 and (Path(HERE) / 'parts' / (name + '.json')).is_file())


def check_part(role, lk, variant, part):
    if part is not None and part not in part_choices(role, lk, variant):
        raise ValueError(tr('Part {2} is missing or unavailable for {0} ({1}).', role, lk, part))


def with_part(spec, part):
    """Copy the accepted layout, resolving the miner's tip against this particular hull and nose."""
    role = spec['role']
    check_part(role, spec['look'], spec.get('variant'), part)
    at, group = PART_GROUPS[role]
    if at == 'tip':
        def data(name):
            return load_json(Path(HERE) / 'parts' / (name + '.json'), name)
        hull, nose = data(spec['hull']), data(spec['nose'])
        at = 'F' + str(len(hull['spine']['front']) + len(nose['segments']) - 1)
    edited = copy.deepcopy(spec)
    matches = [p for p in edited['parts'] if p['at'] == at and p['use'] in group]
    if len(matches) != 1:
        raise ValueError(tr('Cannot identify a unique mount for this part. {0} / {1}', role, at))
    matches[0]['use'] = part
    edited['manual_part'] = part
    return edited


def family_for(name, lk, variant):
    """Validate a role/look request before the first output file is touched."""
    family = recipe(name).get('looks', {}).get(lk, {}).get('family')
    if not family: raise ValueError(f'{name} ({lk}) has no family')
    if variant != 'all' and variant not in family['variants']:
        raise ValueError(f"{name} ({lk}): --variant must be one of " + ', '.join([*family['variants'], 'all']))
    return family


def shares(rc):
    """Each look's share of a role's ships: the recipe's "looks" entries ("share", default 1), only those listed; a
    recipe without "looks" draws all three alike."""
    lw = rc.get('looks')
    if not lw: return {k: 1.0 for k in LOOKS}
    bad = [k for k in lw if k not in LOOKS]
    if bad: raise SystemExit(f"role '{rc.get('name')}': looks {bad}: use {', '.join(LOOKS)}")
    return {k: float((lw[k] or {}).get('share', 1)) for k in LOOKS if k in lw}


def look(name, seed, rc=None):
    """The ship's faction look (shipspec.LOOKS, paint.FACTIONS): 'regular' (vanguard navy: clean stealth plating),
    'outlaw' (corsairs: machinery, worn paint, a lopsided ordnance boom and engineering bay) or 'sovereign' (white and
    gold, smooth), before its parts, which follow it. Ship k of a role (a number seed) takes them in turn by the
    recipe's shares (smooth weighted round robin: with equal shares _01 regular, _02 outlaw, _03 sovereign, ...), so
    every pack of 3 per role shows each faction; any other seed draws by the shares from its own stream."""
    rc = rc or recipe(name); w = shares(rc)
    if isinstance(seed, int) and seed >= 0:
        # With equal weights the order repeats exactly. Direct seeds can be very large.
        if len(set(w.values())) == 1 and next(iter(w.values())) > 0:
            return tuple(w)[seed % len(w)]
        cur = {k: 0.0 for k in w}; tot = sum(w.values())
        for _ in range(seed + 1):
            for k in w: cur[k] += w[k]
            pick = max(w, key=lambda k: cur[k]); cur[pick] -= tot
        return pick
    v = R.Random(f'{name}|{seed}|look').random() * sum(w.values())
    for k, p in w.items():
        if v < p: return k
        v -= p
    return list(w)[-1]


def selection(role_text=None, faction=None, variant=None):
    """Resolve CLI or studio choices, including family defaults, before writing anything."""
    if role_text is None:
        names = ['frigate'] if variant is not None else ROLES.copy()
    else:
        names = [s.strip() for s in role_text.split(',') if s.strip()]
    known = role_names()
    unknown = [n for n in names if n not in known]
    if unknown or not names:
        raise ValueError(f"unknown role {', '.join(unknown) or '(none given)'}; known roles: {', '.join(known)}")
    if faction is not None and faction not in LOOK_OF:
        raise ValueError(f"unknown faction {faction}; choose from {', '.join(FACTIONS.values())}")
    lk = LOOK_OF.get(faction)
    if variant is not None:
        lk = lk or 'regular'
        for name in names:
            family_for(name, lk, variant)
    return names, lk


def stem(name, index):
    return f'{name}_{index + 1:02d}'


def reserve_folder(seed, parent=STUDIO_DIR):
    """Claim a fresh working directory for a CLI or desktop run, even across concurrent builds."""
    parent.mkdir(parents=True, exist_ok=True)
    number = 1
    while True:
        target = parent / (f'seed-{seed}' if number == 1 else f'seed-{seed}-{number}')
        try:
            target.mkdir()
            return target
        except FileExistsError:
            number += 1


def _indices(name, per_role, width, seed, only):
    if seed is not None:
        if type(seed) is not int or seed < 0:
            raise ValueError('--seed must be a non-negative integer')
        if only:
            raise ValueError('--seed cannot be combined with --only')
        return range(seed * width, (seed + 1) * width)
    if not only:
        return range(per_role * width)
    # quality --rebuild reproduces one file with --only, including for very
    # large seeds. Keep batch order and require the exact canonical filename.
    indices = set()
    for key in only:
        role, _, digits = key.rpartition('_')
        if role != name or not digits.isdecimal(): continue
        i = int(digits) - 1
        if 0 <= i < per_role * width and key == stem(name, i):
            indices.add(i)
    return sorted(indices)


def builds(name, per_role, variant=None, wear=False, look=None, *, seed=None, only=None):
    """File index, input seed and settings. Direct selection keeps the batch's file numbers."""
    settings = {'wear': True} if wear else {}
    if not variant:
        if look: settings['look'] = look
        for i in _indices(name, per_role, 1, seed, only):
            yield i, i, settings
        return
    look = look or 'regular'
    family = family_for(name, look, variant)
    variants = list(family['variants']) if variant == 'all' else [variant]
    for i in _indices(name, per_role, len(variants), seed, only):
        k, j = divmod(i, len(variants))
        yield i, k, dict(settings, look=look, family_seed=k, variant=variants[j])


def seed_plan(names, seed, lk=None, variant=None):
    """Describe one seed before assembly. The final retry suffix is only known after balancing."""
    if len(set(names)) != len(names):
        raise ValueError('choose each role only once with --seed')
    rows = []
    for name in names:
        for index, number, settings in builds(name, 1, variant, look=lk, seed=seed):
            faction = FACTIONS[settings.get('look') or look(name, number)]
            rows.append(dict(file=stem(name, index) + '.glb', role=name, seed=number,
                             faction=faction, variant=settings.get('variant')))
    return rows


def spec_profile(spec):
    return next((name for name, pf in PROFILES.items()
                 if all(pf.get(k) == spec.get(k) for k in ('bevel_segments', 'bevel_limit', 'bevel_profile', 'detail'))), None)


def rebuild_args(row, spec, *, direct=False):
    """Recover batch numbering for quality checks or safe --seed arguments for a Studio result."""
    role, file = row['role'], row['file']
    key = Path(file).stem
    match = re.fullmatch(re.escape(role) + r'_(\d+)', key)
    if not match or role not in role_names(): raise ValueError(f'unrecognised ship name: {file}')
    slot = int(match[1]) - 1
    seed = spec.get('family_seed', slot)
    if seed < 0 or not re.fullmatch(f'{role}-{seed}(r[0-9]+)?', spec['seed']):
        raise ValueError(f"{file}: invalid seed {spec['seed']}")
    profile = spec_profile(spec)
    if not profile: raise ValueError(f'{file}: unknown build profile')
    args = ['build', '--profile', profile, '--roles', role]
    part = spec.get('manual_part')
    if direct or part is not None:
        if slot != seed: raise ValueError(f'{file}: not a single-variant Studio output')
        args += ['--seed', str(seed), '--look', FACTIONS[spec['look']]]
    else:
        args += ['--per-role', str(seed + 1), '--look', FACTIONS[spec['look']], '--only', key]
    if 'variant' in spec:
        variant = spec['variant']
        variants = list(family_for(role, spec['look'], variant)['variants'])
        if slot != seed:
            if slot != seed * len(variants) + variants.index(variant):
                raise ValueError(f'{file}: inconsistent variant index')
            variant = 'all'
        args += ['--variant', variant]
    if part is not None:
        check_part(role, spec['look'], spec.get('variant'), part)
        args += ['--part', part]
    if spec.get('wear'): args.append('--wear')
    if row['textures_embedded']: args.append('--embed-textures')
    return args
