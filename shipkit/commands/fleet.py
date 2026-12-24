"""Fleet selection, profile isolation and pack verification."""
import csv
import json
import os
from pathlib import Path
import sys
import time

import catalog
from profiles import FACTIONS, LOOK_OF


def seed_output(seed, profile, out):
    """Reserve one root for both processes. Never reuse a previous studio run."""
    if out is None:
        return str(catalog.reserve_folder(seed))
    # Validate both destinations before starting either profile. Each writer
    # claims its own directory exclusively, including when invoked directly.
    root = Path(out)
    profiles = ('game', 'hi') if profile == 'both' else (profile,)
    for key in profiles:
        if (root.exists() and not root.is_dir()) or os.path.lexists(root / key):
            raise ValueError(f'output in use: {root / key}. Choose an unused --out folder or omit '
                             '--out to create a new folder under out/studio/')
    return str(root)


def prepare(a):
    """Validate the complete request before either profile writes any output."""
    direct = a.cmd == 'build' and a.seed is not None
    if direct and (a.only is not None or a.per_role is not None):
        raise ValueError('--seed cannot be combined with --only or --per-role')
    names, look = catalog.selection(a.roles, a.look, a.variant)
    if a.per_role is not None and a.per_role < 1:
        raise ValueError('--per-role must be at least 1')
    if len(set(names)) != len(names):
        raise ValueError('choose each role only once')
    if a.cmd == 'build' and a.only is not None:
        # Never turn an empty selection into a full pack replacement. Validate
        # the whole list before either profile opens an existing model.
        requested = [key.strip() for key in a.only.split(',')]
        selected = {catalog.stem(role, i) for role in names for i, _, _ in
                    catalog.builds(role, a.per_role or 3, a.variant, look=look, only=requested)}
        missing = [key or '(empty)' for key in requested if key not in selected]
        if missing:
            raise ValueError(f"--only names outside this batch: {', '.join(missing)}. "
                             'Check --roles, --variant and --per-role.')
    if direct:
        plan = catalog.seed_plan(names, a.seed, look, a.variant)
        if a.part is not None:
            if len(names) != 1 or a.no_balance:
                raise ValueError('--part requires one role and balance checks')
            catalog.check_part(names[0], LOOK_OF[plan[0]['faction']], a.variant, a.part)
        a.out = seed_output(a.seed, a.profile, a.out)
    elif a.cmd == 'build' and a.part is not None:
        raise ValueError('--part requires --seed and one --roles value')
    if a.cmd == 'build' and a.out is None:
        a.out = os.path.join('out', 'variants', a.variant) if a.variant else 'out'
        if a.variant and (names != ['frigate'] or look != 'regular'):
            a.out = os.path.join(a.out, FACTIONS[look], '-'.join(sorted(names)))
        if a.wear: a.out = os.path.join(a.out, 'wear')
    if a.per_role is None:
        a.per_role = 3
    if direct:
        profiles = 'game + hi' if a.profile == 'both' else a.profile
        print(f'[{profiles}] input seed {a.seed}, {len(plan)} ship(s) per profile -> {a.out}', flush=True)
        if a.profile != 'both':
            for row in plan:
                print(f"  {row['file']}  {row['faction']}  {row['variant'] or 'base'}", flush=True)
    return names, look


def build_both(a, names, run_build):
    """Run each profile in its own process, with no shared Blender scene."""
    direct = a.seed is not None
    rc = 0
    for p in ('game', 'hi'):
        args = ['--profile', p, '--roles', ','.join(names), '--out', a.out]
        args += ['--seed', str(a.seed)] if direct else ['--per-role', str(a.per_role)]
        if a.only: args += ['--only', a.only]
        if a.preview: args += ['--preview', a.preview]
        if a.no_verify: args.append('--no-verify')
        if a.no_balance: args.append('--no-balance')
        if a.embed_textures: args.append('--embed-textures')
        if a.look: args += ['--look', a.look]
        if a.variant: args += ['--variant', a.variant]
        if a.part: args += ['--part', a.part]
        if a.wear: args.append('--wear')
        rc |= run_build(args)
    return rc


def build(a, names, look):
    import export
    import checks
    direct = a.seed is not None
    out = os.path.join(a.out, a.profile)
    t0 = time.time()
    only = [x.strip() for x in (a.only or '').split(',') if x.strip()]
    man = export.export_fleet(out, a.profile, a.per_role, names, only, a.preview, check_balance=not a.no_balance,
                              embed_textures=a.embed_textures, look=look, variant=a.variant, wear=a.wear, seed=a.seed,
                              manual_part=a.part)
    if direct:
        for row in man:
            print(f"[{a.profile}] {row['file']}  input seed {a.seed}  final seed {row['seed']}")
    if not man:
        reason = (f"--only {a.only} names no ship in these roles and --per-role {a.per_role} "
                  f"(names look like {names[0]}_01)" if only else f"--per-role {a.per_role}")
        print(f"[{a.profile}] nothing built: {reason}", file=sys.stderr)
        return 1
    print(f"[{a.profile}] {len(man)} ships -> {out} in {time.time() - t0:.0f}s, "
          f"{min(m['mb'] for m in man)}-{max(m['mb'] for m in man)} MB")
    if not a.no_verify:
        if a.preview: print(f'[{a.profile}] verifying GLBs', flush=True)
        rows, bad = checks.verify_dir(out)
        print(f"[{a.profile}] verify: {len(rows) - len(bad)} of {len(rows)} ok")
        for r in bad: print('  FAIL', r['file'], r['bad'])
        return int(bool(bad))
    return 0


def check(a, names, look):
    import checks
    if a.contacts:
        os.makedirs(os.path.dirname(os.path.abspath(a.contacts)), exist_ok=True)
        with open(a.contacts, 'w', newline='', encoding='utf8') as f:
            contacts = csv.writer(f)
            contacts.writerow(('file', 'seed', 'weapon_index', 'moving', 'obstacle', 'yaw_deg', 'pitch_deg'))
            total, fails, st = checks.check_roles(a.per_role, names, contacts, a.variant, a.wear, look)
    else:
        total, fails, st = checks.check_roles(a.per_role, names, variant=a.variant, wear=a.wear, look=look)
    print(f'roles: {total - len(fails)} of {total} ok (odd ships allowed: {st["wild"]}, rebuilds: {st["rebuilt"]}, '
          f'fewer weapons than asked: {st["fewer_weapons"]}, under the tri target: {st["light"]})')
    for f in fails: print('  FAIL', f)
    return int(bool(fails))


def verify(folder):
    import checks
    rows, bad = checks.verify_dir(folder)
    for row in rows:
        print(json.dumps(row))
    print(f'verify: {len(rows) - len(bad)} of {len(rows)} ok')
    return int(bool(bad))
