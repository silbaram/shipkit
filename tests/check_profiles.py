"""Check matching game/hi packs after build and verify. Run with the kit's bpy Python."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'shipkit'))
import arcs
import catalog


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def pack(root, profile):
    folder = root / profile
    rows = read(folder / 'fleet.json')
    by_name = {row['file']: row for row in rows}
    if not rows or len(rows) != len(by_name) or set(by_name) != {p.name for p in folder.glob('*.glb')}:
        raise ValueError(f'{folder}: empty, duplicate or inconsistent file list')
    for name, row in by_name.items():
        spec = read((folder / name).with_suffix('.spec.json'))
        if catalog.spec_profile(spec) != profile or row['seed'] != spec['seed']:
            raise ValueError(f'{folder / name}: inconsistent profile or seed')
        row['layout'] = {k: v for k, v in spec.items() if k not in ('bevel_limit', 'bevel_profile', 'bevel_segments')}
        if len(row['weapons']) != row['sockets']['weapon']:
            raise ValueError(f'{folder / name}: wrong weapon count')
        bad = arcs.problems(row['weapons'])
        if bad:
            raise ValueError(f"{folder / name}: {', '.join(bad)}")
    return by_name


def compare(root):
    game, hi = pack(root, 'game'), pack(root, 'hi')
    if game.keys() != hi.keys():
        raise ValueError(f'{root}: mismatched files {game.keys() ^ hi.keys()}')
    changes = []
    for name, a in game.items():
        b = hi[name]
        for key in ('role', 'look', 'seed', 'length_m', 'layout', 'sockets', 'parts'):
            if a[key] != b[key]:
                raise ValueError(f'{root / name}: {key} differs')
        for x, y in zip(a['weapons'], b['weapons'], strict=True):
            # Bevels can affect visibility, never the mechanical rotation limits.
            diff = {k for k in x.keys() | y.keys() if x.get(k) != y.get(k)}
            if diff:
                if x['mount'] != 'turret' or diff - {'arc', 'free_deg', 'forward_clear'}:
                    raise ValueError(f"{root / name}: {x['socket']} differs in {sorted(diff)}")
                changes.append((name, x['socket'], x['free_deg'], y['free_deg']))
    return len(game), changes


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('roots', type=Path, nargs='+', help='each folder contains game and hi')
    for root in parser.parse_args().roots:
        count, changes = compare(root)
        print(f'{root}: {count} ships, {len({c[0] for c in changes})} ships with {len(changes)} arc differences')
        for name, socket, game, hi in changes:
            print(f'  {name} {socket} game={game} hi={hi}')
