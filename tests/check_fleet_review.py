"""Check the complete three-faction, ten-seed fleet and its review exports."""
import argparse
from collections import Counter
from contextlib import redirect_stdout
import csv
import json
import math
from pathlib import Path
import re
import subprocess
import sys

from PIL import Image

from check_pixel_pack import geometry, verify

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'shipkit'))
from profiles import FACTIONS, ROLES
from pixels.stack_source import read_model, signature
from quality_metrics import POLICY
from silhouettes import load_pack
from similarity import rank


def read(path):
    return json.loads(path.read_text('utf8'))


def roster(rows, faction, roles):
    expected = {f'{role}_{n + 1:02d}.glb': (role, n) for role in roles for n in range(10)}
    if len(rows) != len(expected) or {r['file'] for r in rows} != expected.keys():
        raise ValueError(f'{faction}: expected ten distinct files per role')
    for row in rows:
        role, n = expected[row['file']]
        if (row['faction'] != faction or row['role'] != role or row.get('variant')
                or not re.fullmatch(fr'{role}-{n}(r[1-9]\d*)?', row['seed'])):
            raise ValueError(f"{faction}: unexpected sample {row['file']} {row['seed']}")


def cohort(root):
    ships, masks, results = {}, {}, {}
    for faction in FACTIONS.values():
        folder = root / faction
        pack = folder / 'game'
        rows = read(pack / 'fleet.json')
        roster(rows, faction, ROLES)
        items, images = load_pack(pack)
        for row in rows:
            name = Path(row['file']).stem
            key = faction + '/' + name
            if items[name]['seed'] != row['seed'] or items[name].get('variant'):
                raise ValueError(f'{pack}: mismatched ship spec {name}')
            ships[key], masks[key] = items[name], images[name]
            results[key] = (folder, row)
    return ships, masks, results


HEADINGS = {'top': 4, 'oblique': 8}


def bake(root):
    """Use the normal CLI for each ten-ship group. A restarted review validates prior groups too."""
    for faction in FACTIONS.values():
        folder = root / faction
        for role in ROLES:
            ships = [folder / 'game' / f'{role}_{n:02d}.glb' for n in range(1, 11)]
            for mode in [*HEADINGS, 'stack']:
                dest = folder / 'views' / role / mode
                if (dest / 'ships.json').is_file():
                    continue
                if mode == 'stack':
                    args = ['stack-pack', *ships, '--cache', root / 'stack_cache']
                else:
                    args = ['ships', *ships, '--projection', mode, '--directions', str(HEADINGS[mode]),
                            '--supersample', '2']
                subprocess.run([sys.executable, ROOT / 'shipkit.py', 'pixel', *args, '--out', dest], check=True)


def check_stack(folder, model, source, faction):
    scene = (folder / model.with_suffix('.tscn').name).read_text('utf8')
    meta = json.loads(next(s.removeprefix('stack_data = ') for s in scene.splitlines()
                           if s.startswith('stack_data = ')))
    center, sockets, _ = geometry(model)
    if (meta['source_id'] != source or meta['faction'] != faction or meta['metres_per_pixel'] != .3
            or math.dist(center, meta['center_m']) >= .001 or sockets.keys() != meta['sockets_m'].keys()
            or any(math.dist(v, meta['sockets_m'][k]) >= .0001 for k, v in sockets.items())):
        raise ValueError(f'{model}: stack coordinates or source differ')
    width, height, depth = meta['size']
    columns = meta['columns']
    size = width * columns, height * math.ceil(depth / columns)
    if depth != len(meta['bounds']) or depth != len(meta['regions']):
        raise ValueError(f'{model}: incomplete slice geometry')
    for kind in ['slices', 'surface']:
        texture = f'{model.stem}_{kind}.png'
        with Image.open(folder / texture) as atlas:
            if f'path="{texture}"' not in scene or atlas.size != size:
                raise ValueError(f'{model}: inconsistent stack atlas {texture}')
            atlas.verify()
    return len(sockets), depth


def check_views(folder, row):
    pack = folder / 'game'
    model = pack / row['file']
    views = folder / 'views' / row['role']
    source = signature(*read_model(model))
    count = 0
    error = 0
    for mode, expected in HEADINGS.items():
        meta = read(views / mode / model.with_suffix('.json').name)
        if meta.get('source_id') != source or meta.get('projection', 'top') != mode:
            raise ValueError(f'{model}: stale {mode} sheet')
        with redirect_stdout(None):
            frames, offset = verify(pack, views / mode, row)
        if frames != expected or meta['metres_per_pixel'] != .3:
            raise ValueError(f'{model}: unexpected {mode} settings')
        count += frames
        error = max(error, offset)
    sockets, depth = check_stack(views / 'stack', model, source, row['faction'])
    return count, error, sockets, depth


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--bake', action='store_true', help='produce missing review exports and check all views')
    parser.add_argument('--views', action='store_true', help='also validate the 4/8-heading review exports')
    args = parser.parse_args()
    if not __debug__:
        parser.error('Run with assertions enabled for the pixel checks.')
    ships, masks, results = cohort(args.root)
    pairs = rank(ships, masks, POLICY['contour'], POLICY['equipment'])
    with (args.root / 'pairs.csv').open('w', newline='', encoding='utf-8-sig') as f:
        report = csv.DictWriter(f, fieldnames=list(pairs[0]))
        report.writeheader()
        report.writerows(pairs)
    print(len(ships), 'ships', len(pairs), 'pairs')
    for same in (True, False):
        group = [r for r in pairs if (ships[r['left']]['faction'] == ships[r['right']]['faction']) == same]
        print('same' if same else 'cross', len(group), Counter(r['category'] for r in group))
    print('candidates', Counter(r['role'] for r in pairs if r['category'] == 'candidate'), flush=True)
    if args.bake:
        bake(args.root)
    if args.views or args.bake:
        frames, errors, sockets, layers = zip(*(check_views(folder, row) for folder, row in results.values()))
        print(sum(frames), 'frames', sum(layers), 'layers', sum(sockets), 'sockets',
              'max sheet error', max(errors), 'px')


if __name__ == '__main__':
    main()
