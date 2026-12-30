"""Compare a Shipkit fleet with its pixel ships export. Requires NumPy and Pillow."""
import argparse
from itertools import product
import json
import math
from pathlib import Path
import struct

import numpy as np
from PIL import Image


def transform(node):
    if 'matrix' in node:
        return np.array(node['matrix']).reshape(4, 4).T
    x, y, z, w = node.get('rotation', [0, 0, 0, 1])
    result = np.eye(4)
    rotation = np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
                         [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
                         [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
    result[:3, :3] = rotation @ np.diag(node.get('scale', [1, 1, 1]))
    result[:3, 3] = node.get('translation', [0, 0, 0])
    return result


def geometry(model):
    raw = model.read_bytes()
    data = json.loads(raw[20:20+struct.unpack_from('<I', raw, 12)[0]])
    points, bounds = {}, []

    def visit(index, parent):
        node = data['nodes'][index]
        matrix = parent @ transform(node)
        name = node['name']
        if name.startswith('socket_'):
            points[name] = matrix[:3, 3]
        if ('mesh' in node and 'colonly' not in name and '_LOD' not in name
                and '_FAR' not in name and not name.endswith('-col')):
            for part in data['meshes'][node['mesh']]['primitives']:
                pos = data['accessors'][part['attributes']['POSITION']]
                for corner in product(*zip(pos['min'], pos['max'])):
                    bounds.append((matrix @ [*corner, 1])[:3])
        for child in node.get('children', []):
            visit(child, matrix)

    for node in data['scenes'][data.get('scene', 0)]['nodes']:
        visit(node, np.eye(4))
    center = (np.min(bounds, 0) + np.max(bounds, 0)) * .5
    return center, points, [v['uri'] for v in data.get('images', []) if 'uri' in v]


def top_view(model):
    center, points, _ = geometry(model)
    return {key: (point - center)[[0, 2]] for key, point in points.items()}


def check_rotary(mask, socket):
    """The Corsair barrel is the only feature this far forward on its side."""
    x, y = socket
    assert y > 0
    h, w = mask.shape
    ys, xs = np.nonzero(mask)
    xs, ys = xs + .5 - w / 2, ys + .5 - h / 2
    assert np.any((abs(ys - y) < 2) & (xs > x - 3)), 'missing rotary barrel'
    assert not np.any((abs(ys + y) < 1.5) & (xs > x - 1.5)), 'mirrored rotary barrel'


def check_projected(model, meta):
    center, points, _ = geometry(model)
    assert np.allclose(center, meta['center_m'], atol=.0001)
    frames = meta['sockets_by_frame_px']
    assert len(frames) == meta['directions']
    k, offset = {'oblique': (.68, 0), 'isometric': (math.sqrt(1/3), math.pi/4),
                 'dimetric': (.5, math.pi/4)}[meta['projection']]
    assert math.isclose(meta['squash'], k)
    if offset:
        assert meta['azimuth_deg'] == 45
        assert math.isclose(meta['elevation_deg'], math.degrees(math.asin(k)))
        assert frames[0] == meta['sockets_px']
    error = 0
    for i, sockets in enumerate(frames):
        assert sockets.keys() == points.keys()
        a = i * math.tau / len(frames) + offset
        camera = np.array([[math.cos(a), 0, -math.sin(a)],
                           [k*math.sin(a), -math.sqrt(1-k*k), k*math.cos(a)]])
        for key, pos in points.items():
            expected = camera @ (pos - center) / meta['metres_per_pixel']
            error = max(error, np.max(np.abs(expected - sockets[key])))
    assert error <= .01, (model, error)
    return error


def verify(pack, sprites, row):
    model = pack / row['file']
    meta = json.loads((sprites / model.with_suffix('.json').name).read_text('utf8'))
    cell, count = meta['cell'], meta['directions']
    rows, cols = meta['rows'], meta['columns']

    def frames(key):
        with Image.open(sprites / meta[key]) as sheet:
            assert sheet.size == (cols * cell, rows * cell), model
            tiles = np.array(sheet).reshape(rows, cell, cols, cell, 4).transpose(0, 2, 1, 3, 4)
            return tiles.reshape(-1, cell, cell, 4)[:count]

    color = frames('image')
    mask = color[..., 3] > 0
    assert np.all(mask.any(axis=(1, 2))), f'empty frame {model}'
    assert not mask[:, [0, -1]].any() and not mask[:, :, [0, -1]].any(), f'clipping {model}'
    assert np.array_equal(color[..., 3], frames('normal_map')[..., 3]), f'normal alpha {model}'
    glow = frames('glow_map')[..., 3] > 0
    assert not (glow & ~mask).any(), f'glow outside hull {model}'
    positions = top_view(model)
    assert positions.keys() == meta['sockets_px'].keys(), model
    assert len(positions) == sum(row['sockets'].values()), model
    if meta.get('projection', 'top') != 'top':
        error = check_projected(model, meta)
    else:
        error = max((math.dist(meta['sockets_px'][k], v / meta['metres_per_pixel'])
                     for k, v in positions.items()), default=0)
        assert error < .008, (model, error)
        if model.stem == 'fighter_02' and 'socket_rotary_0' in positions and count % 4 == 0:
            point = positions['socket_rotary_0'] / meta['metres_per_pixel']
            check_rotary(mask[0], point)
            check_rotary(np.rot90(mask[count // 4]), point)
    print(model.stem, 'headings', count, 'chroma', np.ptp(color[mask, :3], axis=1).max(),
          'min glow', glow.sum(axis=(1, 2)).min(), 'sockets', len(positions), 'error px', round(error, 6))
    return count, error


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pack', type=Path)
    parser.add_argument('sprites', type=Path)
    args = parser.parse_args()
    fleet = json.loads((args.pack / 'fleet.json').read_text('utf8'))
    counts, errors = zip(*(verify(args.pack, args.sprites, row) for row in fleet))
    print(len(fleet), 'ships,', sum(counts), 'headings, max socket error', max(errors), 'px')
