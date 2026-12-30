"""Check a Shipkit GLB and the Godot project built by examples/projections/make.py."""
import argparse
import json
import math
from pathlib import Path
import sys
import tempfile

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'shipkit'))
from check_pixel_pack import verify
from pixels.engine import PROJECT, godot, run_script
from pixels.ships import shrink
from pixels.sprite_sheet import SpriteSheet
from pixels.stack_source import check_source
from studio_game import play


def check_grid_pixels(model, sheet):
    """A 45 degree camera must match a zero-azimuth camera four headings later."""
    assert sheet.directions == 32  # examples/projections/make.py
    slope = {'isometric': math.sqrt(1 / 3), 'dimetric': .5}[sheet.projection]
    with tempfile.TemporaryDirectory() as tmp:
        run_script('tools/ships/bake_ship.gd', model.resolve(), tmp, sheet.mpp, 32, 4, slope, 0, timeout=900)
        info = json.loads((Path(tmp) / 'info.json').read_text('utf8'))
        colors, normals, glow, _ = shrink(tmp, info, 16, True)
    for key, frames in [('image', colors), ('normal_map', normals), ('glow_map', glow)]:
        with Image.open(sheet.layers[key]) as image:
            for i in range(sheet.directions):
                x, y = sheet.origin(i)
                tile = image.crop((x, y, x + sheet.cell, y + sheet.cell))
                actual = np.asarray(tile.convert('RGBA'), dtype=np.int16)
                expected = frames[(i + 4) % sheet.directions]
                # Ignore invisible RGB. Allow subpixel rasterization and palette rounding.
                visible = (actual[..., 3] > 0) | (expected[..., 3] > 0)
                delta = np.abs(actual[visible] - expected[visible])
                label = (sheet.projection, key, i)
                assert np.count_nonzero(delta[:, 3]) <= 1 + len(delta) * .01, ('mask mismatch', *label)
                assert delta[:, :3].sum() <= 3 * (255 + 4 * len(delta)), ('RGB mismatch', *label)


def check(model, game, screenshot):
    fleet = json.loads(model.with_name('fleet.json').read_text('utf8'))
    row = next(item for item in fleet if item['file'] == model.name)
    frames = 0
    for view in ('top', 'oblique', 'isometric', 'dimetric'):
        folder = game / view
        sheet, meta = SpriteSheet.read_with_metadata(folder / (model.stem + '.json'))
        assert sheet.projection == view
        index = json.loads((folder / 'ships.json').read_text('utf8'))
        for key in ('projection', 'directions', 'squash', 'azimuth_deg', 'elevation_deg', 'metres_per_pixel'):
            assert index.get(key) == meta.get(key), (view, key)
        check_source(model, meta)
        print(view, end=' ')
        count, _ = verify(model.parent, folder, row)
        if view in ('isometric', 'dimetric'):
            check_grid_pixels(model, sheet)
        frames += count
    script = PROJECT / 'tools/tests/projection_check.gd'
    args = ['--position', '-32000,-32000', '--quit-after', '120', '-s', script]
    if screenshot:
        args.extend(['--', screenshot.resolve()])
    with tempfile.TemporaryDirectory() as tmp:
        logs = Path(tmp)
        play(godot(), game, extra=args, logs=logs)
        result = (logs / 'play.log').read_text('utf8')
        assert f'PROJECTIONS OK {frames} frames' in result, result
        print(result.strip())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('model', type=Path)
    parser.add_argument('game', type=Path)
    parser.add_argument('--screenshot', type=Path)
    args = parser.parse_args()
    check(args.model.resolve(), args.game.resolve(), args.screenshot)
