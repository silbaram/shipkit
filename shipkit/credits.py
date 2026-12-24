"""Assemble portable notices from local licenses. Never infer rights from a file name."""
from pathlib import Path
import sys

from file_publish import destination
from glb import read_document, shipkit_hull

ROOT = Path(__file__).resolve().parents[1]
NAME = 'CREDITS.txt'
SHIP_CREDIT = """Spaceships generated with Shipkit (https://github.com/silbaram/shipkit)
based on SpaceshipGenerator by Michael Davies (2016).
https://github.com/a1studmuffin/SpaceshipGenerator
Shipkit-generated ships and their adaptations: CC BY 3.0
https://creativecommons.org/licenses/by/3.0/
Shipkit adds hulls, fittings, materials and markings to the original generator."""


def document_origin(data):
    return 'shipkit' if shipkit_hull(data) else 'unmarked'


def origin(model):
    """Read only the GLB document when there is no conversion snapshot to reuse."""
    try:
        with Path(model).open('rb') as stream:
            return document_origin(read_document(stream))
    except (ValueError, RecursionError):
        return 'unknown'


def parts(kind, origins=()):
    """Sets can be combined across a scene without duplicating software notices."""
    result = set({
        'model': (),
        'render': ('pixels',),
        'bundle': ('pixels', 'godot'),
        'system': ('pixels', 'godot'),
        'backdrop': ('pixels', 'godot'),
        'ships': ('ships', 'pixels', 'godot'),
        'stack': ('stack', 'godot'),
        'project': ('sky', 'pixels', 'godot'),
        'custom-project': ('custom-sky', 'godot'),
    }[kind])
    if kind in ('model', 'ships', 'stack', 'project', 'custom-project'):
        for value in origins:
            result.add(value if value in ('shipkit', 'unmarked') else 'unknown')
    return result


def _license(path):
    return (ROOT / path).read_text(encoding='utf-8-sig').strip()


def text(items):
    blocks = ['Shipkit  |  Credits and license notices']
    if 'shipkit' in items:
        blocks.append(SHIP_CREDIT)
    elif 'unknown' in items:
        blocks.append('Original ship source unavailable. For Shipkit-generated ships only, use the following credit.\n'
                      + SHIP_CREDIT)
    if items.intersection(('unmarked', 'unknown')):
        blocks.append('Unidentified models and textures retain their original terms. Verify their source and '
                      'add the applicable notices before distribution. Conversion grants no new rights.')
    if 'ships' in items:
        blocks.append('Ship sprite sheets were rendered from 3D models in Shipkit.')
    if 'stack' in items:
        blocks.append('Ship slice stacks were converted from 3D models using ply2d.\n'
                      'https://github.com/danielwh2/ply2d\n' + _license('pixelplanets/tools/ships/ply2d-LICENSE.txt'))
    if 'pixels' in items:
        blocks.append('PixelPlanets by Deep-Fold\nhttps://github.com/Deep-Fold/PixelPlanets\n'
                      + _license('pixelplanets/LICENSE'))
    if 'sky' in items:
        blocks.append('Sky generator based on space-3d by Rye Terrell (Unlicense)\n'
                      'https://github.com/wwwtyro/space-3d\nhttps://unlicense.org/\n\n'
                      'webgl-noise\nhttps://github.com/ashima/webgl-noise\n'
                      + _license('licenses/webgl-noise-LICENSE.txt'))
    if 'custom-sky' in items:
        blocks.append('Custom backdrop. Check and include the notices for the supplied images.')
    if 'godot' in items:
        blocks.append('Godot Engine  |  https://godotengine.org/license/\n'
                      'For a game distributed with Godot, include the third-party notices for your engine build.')
    blocks.append('Shipkit software  |  https://github.com/silbaram/shipkit\n' + _license('LICENSE'))
    return '\n\n'.join(blocks) + '\n'


def write(folder, items, *, existing=None):
    """Use a separate notice if the destination already contains a different credit file."""
    folder = Path(folder)
    current = folder if existing is None else Path(existing)
    content = text(items).encode('utf8')
    number = 0
    while True:
        name = NAME if not number else 'Shipkit-' + (f'{number}-' if number > 1 else '') + NAME
        previous = destination(current, Path(name))
        if not previous.exists():
            with (folder / name).open('xb') as stream:
                stream.write(content)
            break
        if previous.stat().st_size == len(content) and previous.read_bytes() == content:
            break
        number += 1
    if number:
        print(f'Credits saved separately: {previous}', file=sys.stderr)
    return previous
