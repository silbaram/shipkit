"""Compare like-for-like cohorts. Persist measurements, never meshes or paths."""
import json
import math
import statistics
from collections import defaultdict

from similarity import rank

POLICY = dict(version=1, pixels=48, contour=90, equipment=70, percentile=95)


def distribution(values):
    ordered = sorted(values)
    return [round(x, 3) for x in (statistics.median(ordered),
                                  ordered[math.ceil(len(ordered) * POLICY['percentile'] / 100) - 1],
                                  ordered[-1])]


def snapshot(ships, masks, geometry, profile='game'):
    roster = {}
    for k, ship in sorted(ships.items()):
        roster[k] = [ship.get(f) for f in ('role', 'faction', 'family', 'family_seed', 'variant', 'seed')]
    rows = rank(ships, masks, POLICY['contour'], POLICY['equipment'])
    groups = defaultdict(list)
    candidates = {}
    for row in rows:
        a, b = row['left'], row['right']
        if geometry[a] == geometry[b]:
            row['category'] = 'duplicate'
        if row['category'] == 'family': continue
        if row['category'] == 'candidate':
            candidates[a + ' ' + b] = [round(row[k], 3) for k in ('top', 'side', 'mounts')]
        fa, fb = ships[a]['faction'], ships[b]['faction']
        for group in ('all', 'same' if fa == fb else 'cross', '/'.join(sorted({fa, fb}))):
            groups[row['role'] + ' ' + group].append(row)
    stats = {key: [len(pairs), *distribution(p['top'] for p in pairs), *distribution(p['side'] for p in pairs)]
             for key, pairs in sorted(groups.items())}
    return dict(policy=dict(POLICY, profile=profile), roster=roster, stats=stats, candidates=dict(sorted(candidates.items()))), rows


def compare(sample, rows, baseline):
    if baseline is not None:
        if baseline['policy'] != sample['policy']:
            raise ValueError('baseline uses a different profile or similarity policy')
        a, b = baseline['roster'], sample['roster']
        drift = set(a) ^ set(b) | {k for k in a.keys() & b.keys() if a[k][:-1] != b[k][:-1]}
        if drift:
            raise ValueError('baseline roster mismatch: ' + ', '.join(sorted(drift)))
    old = baseline['candidates'] if baseline is not None else {}
    for row in rows:
        key = row['left'] + ' ' + row['right']
        status = row['category']
        if status == 'candidate' and baseline is not None:
            status = 'kept' if key in old else 'new'
        elif key in old and status != 'duplicate':
            status = 'resolved'
        row['status'] = status
        row['previous'] = old.get(key)


def encode(sample):
    # Compact but line-diffable, one sample, stratum or pair per line.
    lines = ['{', '  "policy": ' + json.dumps(sample['policy'])]
    for field in ('roster', 'stats', 'candidates'):
        entries = [f'    {json.dumps(k)}: {json.dumps(v)}' for k, v in sample[field].items()]
        lines[-1] += ','
        lines.extend(['  "' + field + '": {', ',\n'.join(entries), '  }'])
    return '\n'.join(lines + ['}', ''])
