"""Build deterministic sprite sheets from a single spec."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import credits

from .engine import run_script, require_images, output_folder, report_stage
from .spec import CATALOG, read
from .output import staged_output, destination
from .normals import write_normal_map

from studio_i18n import tr


def sheet_info(spec, outs):
    """What a game needs to play the sheets: one entry per size, smallest first."""
    t = spec["type"]
    ex = spec.get("export", {})
    frames, cols = int(ex.get("frames", 1)), int(ex.get("columns", 1))
    scale = float(CATALOG[t]["relative_scale"])
    sizes = []
    for px, path in outs:
        n = os.path.splitext(path)[0] + "_normal.png"
        sizes.append({"pixels": px, "cell": int(round(px * scale)),
                      "image": os.path.basename(path),
                      "normal_map": os.path.basename(n) if spec.get("normal_map") else None})
    return {"type": t, "seed": spec.get("seed", 0), "frames": frames, "columns": cols,
            "extended_seed": spec.get("extended_seed", False),
            "rows": -(-frames // cols), "fps": float(ex.get("fps", 10)),
            "relative_scale": scale, "loops": True, "sizes": sizes,
            "note": "frame i is at column i % columns, row i // columns; a full turn takes frames / fps seconds"}


def _draw(spec, temp, path):
    source = temp / 'planet.json'
    source.write_text(json.dumps(spec), encoding='utf8')
    run_script('render_spec.gd', source, path)
    if not path.is_file():
        raise ValueError(f'missing Godot output: {path}')


def sheet_path(spec_path, out_path, *, standalone=None):
    path = Path(out_path)
    path = output_folder(path.parent) / path.name
    if not path.suffix:
        path = path.with_suffix('.png')
    if path.suffix.lower() != '.png':
        raise ValueError('expected a PNG output path')
    meta = destination(path.parent, Path(path.stem + '.json'))
    if meta == Path(spec_path).resolve() or meta.name.casefold() in ('system.json', 'fleet.json', 'ships.json'):
        raise ValueError(f'choose a separate path for sheet metadata: {meta}')
    old = {}
    if meta.exists():
        old = json.loads(meta.read_text('utf-8-sig'))
        if not isinstance(old, dict) or not isinstance(old.get('sizes'), list):
            raise ValueError(f'not sheet metadata, choose another output: {meta}')
    if standalone is not None:
        _check_layout(standalone, path, old)
    return path


def _images(spec, path):
    px = spec.get('pixels', 100)
    if isinstance(px, list):
        return [(size, path.with_name(f'{path.stem}_{size}.png')) for size in sorted(px)]
    return [(px, path)]


def _check_layout(spec, path, old):
    """A standalone render cannot update the frame grid or resources in a Godot scene."""
    scene = destination(path.parent, Path(path.stem + '.tscn'))
    if not scene.exists():
        return
    new = sheet_info(spec, _images(spec, path))
    keys = ('frames', 'columns', 'fps', 'relative_scale', 'sizes')
    if any(old.get(key) != new[key] for key in keys):
        raise ValueError(tr('The sheet layout will change. Update the scene with pixel bundle or choose another name. {0}', scene))


def write_sheets(spec, path):
    """Write only finished images and metadata to a caller's staging folder."""
    if spec.get('normal_map'):
        require_images()
    images = _images(spec, path)
    with TemporaryDirectory(dir=path.parent) as folder:
        temp = Path(folder)
        for index, (size, sheet) in enumerate(images, 1):
            report_stage(tr('Rendering planet  {0}/{1}', index, len(images)))
            one = dict(spec, pixels=size)
            _draw(one, temp, sheet)
            if spec.get('normal_map'):
                report_stage(tr('Creating normal map  {0}/{1}', index, len(images)))
                normal = sheet.with_name(sheet.stem + '_normal.png')
                ring = None
                if one['type'] == 'Gas giant 2' and one.get('layers', {}).get('Ring', True):
                    # The ring noise rotates. Match both size and frame to the colour sheet.
                    ring = temp / f'ring_{size}.png'
                    _draw(dict(one, layers={'GasLayers': False}), temp, ring)
                write_normal_map(one, sheet, normal, ring)
    meta = sheet_info(spec, images)
    path.with_suffix('.json').write_text(json.dumps(meta, indent=2), encoding='utf8')
    return meta


def render(spec_path, out_path, *, verbose=True):
    spec = read(spec_path)
    path = sheet_path(spec_path, out_path, standalone=spec)
    with staged_output(path.parent, protect=[spec_path]) as stage:
        write_sheets(spec, stage / path.name)
        products = sorted(p.name for p in stage.iterdir())
        credits.write(stage, credits.parts('render'), existing=path.parent)
    if verbose:
        for name in products:
            print(path.parent / name)
    return 0
