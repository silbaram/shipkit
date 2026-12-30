"""Describe changes using the exported sockets and the actual part assignments in the specs."""
from collections import Counter, defaultdict
import json

from preview_frame import HULL_FACTOR

from studio_i18n import Labels, tr

WEAPONS = Labels({
    'cannon': 'Cannon', 'laser': 'Laser', 'rocket': 'Rocket', 'missile': 'Missile launcher',
    'rotary': 'Gatling', 'rail_cannon': 'Rail cannon', 'railgun': 'Railgun',
    'prism_beam': 'Prism beam', 'torpedo': 'Torpedo',
})
POSITIONS = Labels({'wingtip': 'Wingtip', 'base': 'Hull', 'cutter': 'Cutter arm'})


def weapons(row):
    counts = Counter(w['type'] for w in row['weapons'])
    return '  ·  '.join(f'{WEAPONS.get(k, k)} ×{n}' for k, n in sorted(counts.items())) or tr('Unarmed')


def dimensions(before, after):
    """Finished model bounds in metres, including the wings and weapons."""
    lines = []
    for name, left, right in zip((tr('Length'), tr('Width'), tr('Height')), before['size_m'], after['size_m'], strict=True):
        delta = round(right - left, 2)
        suffix = f'({delta:+.2f} m)' if delta else tr('(same)')
        lines.append(f'{name}    {left:.2f} → {right:.2f} m    {suffix}')
    return '\n'.join(lines)


def mounts(spec):
    # Multiple parts can use one station. Ignore list order but retain duplicate parts and overrides.
    stations = defaultdict(list)
    for part in spec['parts']:
        stations[part['at']].append(part)
    return {k: sorted(parts, key=lambda p: json.dumps(p, sort_keys=True)) for k, parts in stations.items()}


def changes(before, after):
    a, b = mounts(before), mounts(after)
    return {k: (a.get(k, []), b.get(k, [])) for k in sorted(a.keys() | b.keys()) if a.get(k) != b.get(k)}


def change_text(diff):
    def names(parts):
        return ', '.join(p['use'] for p in parts) or tr('None')

    lines = []
    for key, (left, right) in diff.items():
        a, b = names(left), names(right)
        desc = f'{a}  →  {b}' if a != b else tr('{0}  ·  Settings changed', a)
        lines.append(f'{POSITIONS.get(key, key)}     {desc}')
    return '\n\n'.join(lines)


def frame_sizes(rows, pixels, actual, frame_m=None):
    """Use the same pixels per metre even when one camera had to zoom out."""
    if not actual:
        return [pixels] * len(rows)
    if frame_m is None:
        frame_m = [None] * len(rows)
    widths = [span or max(row['size_m']) * HULL_FACTOR
              for row, span in zip(rows, frame_m, strict=True)]
    largest = max(widths)
    return [max(1, round(pixels * (span / largest))) for span in widths]
