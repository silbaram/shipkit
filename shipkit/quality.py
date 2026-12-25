"""Audit local Shipkit packs. The primary pack owns the optional, fixed comparison cohort."""
from collections import Counter
import csv
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

import bpy
import assembly
import motion
import quality_metrics as metrics
from catalog import rebuild_args as command
from profiles import FACTIONS
from silhouettes import load_pack

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def differences(pack, row, single):
    file = row['file']
    files = [file, str(Path(file).with_suffix('.spec.json')), *row['textures']]
    diff = []
    for f in files:
        if not (pack / f).is_file() or not (single / f).is_file() or (pack / f).read_bytes() != (single / f).read_bytes():
            diff.append(f)
    [fresh] = read(single / 'fleet.json')
    diff.extend('fleet.json/' + k for k in sorted(row.keys() | fresh.keys())
                if k != 'seconds' and (k not in row or k not in fresh or row[k] != fresh[k]))
    return diff


def rebuild(pack, row, args):
    with tempfile.TemporaryDirectory(prefix='shipkit-single-') as folder:
        proc = subprocess.run([sys.executable, str(ROOT / 'shipkit.py'), *args, '--no-verify', '--out', folder],
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if proc.returncode:
            return ['build failed ' + proc.stdout.decode('utf8', 'replace')[-500:]]
        return differences(pack, row, Path(folder) / args[2])


def audit(pack, signatures, repeat, baseline=None):
    manifest = read(pack / 'fleet.json')
    if not manifest or len({m['file'] for m in manifest}) != len(manifest):
        raise ValueError(f'{pack}: empty pack or repeated file name')
    for m in manifest:
        if not re.fullmatch(r'[a-z0-9_]+\.glb', m['file']) or any(
                not re.fullmatch(r'textures/[\w.-]+\.(jpg|png)', f) for f in m['textures']):
            raise ValueError(f"{pack}: invalid pack path for {m['file']}")
    ships, masks = load_pack(pack)
    entries, geometry = {}, {}
    profile = None
    for row in manifest:
        path = pack / row['file']
        key = path.stem
        spec = read(path.with_suffix('.spec.json'))
        for k in ('role', 'seed', 'look', 'variant', 'family', 'family_seed', 'wear', 'manual_part'):
            if row.get(k) != spec.get(k): raise ValueError(f'{path}: manifest/spec mismatch in {k}')
        if FACTIONS[spec['look']] != row['faction'] or row['parts'] != [p['use'] for p in spec['parts']]:
            raise ValueError(f'{path}: mismatched faction or part list')
        args = command(row, spec)
        if profile is not None and profile != args[2]:
            raise ValueError(f'{path}: mixed output profiles')
        profile = args[2]
        digest, checks, issues, hull = motion.inspect(path, row)
        geometry[key] = digest
        if spec.get('detail') == 'ultra': hull = motion.hull_level(path, 1)   # LOD0's bevels are new
        issues.extend(assembly.inspect(spec, row, signatures, hull))
        repeated = key in repeat or 'all' in repeat
        if repeated:
            issues.extend(('rebuild', d) for d in rebuild(pack, row, args))
        entries[key] = dict(file=row['file'], seed=spec['seed'], faction=row['faction'], variant=spec.get('variant'),
                            command='python shipkit.py ' + ' '.join(args) + ' --out out/repro',
                            turret_pairs=checks, rebuilt=repeated, issues=issues)
    sample, pairs = metrics.snapshot(ships, masks, geometry, profile)
    metrics.compare(sample, pairs, baseline)
    for row in pairs:
        a, b = row['left'], row['right']
        if row['category'] == 'duplicate':
            entries[a]['issues'].append(('duplicate', entries[b]['file'] + ' · ' + entries[b]['seed']))
    return dict(pack=str(pack), sample=sample, baseline=baseline, pairs=pairs, ships=entries), masks


def run(args):
    from quality_report import page
    out = Path(args.out)
    packs = [Path(p) for p in [args.pack, *args.also]]
    ref = Path(args.baseline) if args.baseline else None
    if ref and ref.resolve() == (out / 'snapshot.json').resolve():
        raise ValueError('select another output folder to preserve your baseline')
    baseline = read(ref) if ref else None
    factions = read(ROOT / 'design_system/tokens/silhouettes.json')['factions']
    signatures = {v['shipkit_look']: v['required_part_prefixes'] for v in factions.values()}
    repeat = {s.strip().removesuffix('.glb') for s in args.rebuild.split(',') if s.strip()}
    reports, images = [], []
    for pack in packs:
        print(f'auditing {pack}', flush=True)
        data, masks = audit(pack, signatures, repeat, baseline if not reports else None)
        reports.append(data)
        images.append(masks)
        counts = Counter(p['status'] for p in data['pairs'])
        print(f"{len(data['ships'])} ships, {len(data['pairs'])} pairs, {dict(counts)}", flush=True)
    unknown = repeat - {'all'} - {key for data in reports for key in data['ships']}
    if unknown: raise ValueError('ship not found: ' + ', '.join(sorted(unknown)))
    out.mkdir(parents=True, exist_ok=True)
    (out / 'snapshot.json').write_text(metrics.encode(reports[0]['sample']), encoding='utf8')
    (out / 'quality.json').write_text(json.dumps(reports, ensure_ascii=False, indent=2), encoding='utf8')
    (out / 'index.html').write_text(page(reports, images), encoding='utf8')
    failed = 0
    with (out / 'issues.csv').open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f)
        writer.writerow(['pack', 'file', 'seed', 'faction', 'variant', 'check', 'location', 'command'])
        for data in reports:
            for s in data['ships'].values():
                for kind, detail in s['issues']:
                    failed += 1
                    writer.writerow([data['pack'], s['file'], s['seed'], s['faction'], s['variant'], kind, detail, s['command']])
                    print('FAIL', s['file'], s['seed'], kind, detail)
    print(f"quality: {failed} failures -> {out / 'index.html'}")
    return int(bool(failed))
