"""Select the runtime files for one completed 2D result. Never copy the whole workspace."""
import json
import math
from pathlib import Path
import shutil

import credits
from ship_projections import PROJECTIONS
from . import systems
from .engine import PROJECT, asset_name, report_stage
from .output import destination
from .sprite_sheet import PlanetSheet, SpriteSheet, sheet_image

from studio_i18n import tr


def _planet_files(path):
    sheet = PlanetSheet.read(path)
    rows = -(-sheet.frames // sheet.columns)
    files = {path.name, path.with_suffix('.tscn').name}
    data = json.loads(path.read_text('utf8'))
    for size in data['sizes']:
        files.add(size['image'])
        if size.get('normal_map') is not None:
            cell = size['cell']
            sheet_image(path.parent, size['normal_map'], cell * sheet.columns, cell * rows)
            files.add(size['normal_map'])
    return files


def stack_entries(index):
    """Read a game pack, never the internal voxel cache."""
    data = json.loads(destination(index.parent, Path(index.name)).read_text('utf-8-sig'))
    if (not isinstance(data, dict) or data.get('projection') != 'stack'
            or not isinstance(data.get('ships'), list)):
        raise ValueError(tr('Choose ships.json from the exported slice folder.'))
    mpp = data.get('metres_per_pixel')
    if type(mpp) not in (int, float) or not 0.01 <= mpp <= 10:
        raise ValueError(tr('Check the slice scale.'))
    entries = {}
    for row in data.get('ships', []):
        name = asset_name(row.get('name') if isinstance(row, dict) else None)
        if name in entries or row.get('scene') != name + '.tscn':
            raise ValueError(tr('Check the slice scene name.'))
        entries[name] = row
    if not entries:
        raise ValueError(tr('The slice list is empty.'))
    return entries, mpp


def stack_info(path):
    row, mpp, _ = _stack_record(path)
    return row, mpp


def _stack_record(path):
    entries, mpp = stack_entries(path.with_name('ships.json'))
    row = entries.get(path.stem)
    if not row or row['scene'] != path.name:
        raise ValueError(tr('This slice is missing from the list.'))
    scene = path.read_text('utf-8-sig')
    data = json.loads(next((s[13:] for s in scene.splitlines() if s.startswith('stack_data = ')), '{}'))
    if (not isinstance(data, dict) or not isinstance(data.get('source_id'), str)
            or not data['source_id'] or data['source_id'] != row.get('source_id')
            or data.get('metres_per_pixel') != mpp or type(row.get('cell')) not in (int, float)
            or not math.isfinite(row['cell']) or row['cell'] <= 0):
        raise ValueError(tr('The source or scale of the slice scene differs from the list.'))
    if 'ship_origin' in data and data['ship_origin'] != row.get('ship_origin'):
        raise ValueError(tr('The slice scene and list refer to different ships.'))
    return row, mpp, data


def _single_ship(path, cell, metadata, **settings):
    """Make a portable index without copying unrelated ships or private fields."""
    row = dict(name=path.stem, scene=path.stem + '.tscn', cell=cell)
    if metadata.get('source_id'):
        row['source_id'] = metadata['source_id']
    if metadata.get('ship_origin') in ('shipkit', 'unmarked', 'unknown'):
        row['ship_origin'] = metadata['ship_origin']
    return dict(ships=[row], **settings)


def _selection(kind, path):
    if kind == 'stack':
        row, mpp, data = _stack_record(path)
        files = {path.name, path.stem + '_slices.png', path.stem + '_surface.png',
                 'stack_sprite.gd', 'stack_lit.gdshader', 'ply2d-LICENSE.txt'}
        index = _single_ship(path, row['cell'], row, projection='stack', metres_per_pixel=mpp)
        if isinstance(data.get('quality'), str):
            index['quality'] = data['quality']
        return files, credits.parts(kind, [row.get('ship_origin')]), index
    if kind == 'ships':
        sheet, data = SpriteSheet.read_with_metadata(path)
        preset = PROJECTIONS[sheet.projection]
        scene = destination(path.parent, Path(path.stem + '.tscn'))
        scripts = [line for line in scene.read_text('utf-8-sig').splitlines()
                   if line.startswith('[ext_resource type="Script"')]
        if len(scripts) != 1 or f'path="{preset.script}"' not in scripts[0]:
            raise ValueError(tr('The ship scene and sheet use different projections. {0}', scene))
        files = {path.name, scene.name, 'ship_sprite.gd', 'ship_lit.gdshader', preset.script,
                 *(f.name for f in sheet.layers.values())}
        index = _single_ship(path, sheet.cell, data, metres_per_pixel=sheet.mpp, directions=sheet.directions)
        if sheet.projection != 'top':
            index.update(projection=sheet.projection, squash=data['squash'])
            if preset.azimuth:
                index.update(azimuth_deg=data['azimuth_deg'], elevation_deg=data['elevation_deg'])
        return files, credits.parts(kind, [data.get('ship_origin')]), index
    return _celestial_files(kind, path), credits.parts(kind), None


def _celestial_files(kind, path):
    folder = path.parent
    if kind == 'bundle':
        return _planet_files(path) | {'planet_sprite.gd'}
    if kind == 'backdrop':
        if 'path="planet_live.gd"' not in path.read_text('utf-8-sig'):
            raise ValueError(tr('Check the live planet scene.'))
        # Only the library's scene/script paths, never other files added to Planets/.
        files = {path.name, 'planet_live.gd'}
        files.update(p.relative_to(PROJECT) for p in (PROJECT / 'Planets').rglob('*')
                     if p.suffix in ('.gd', '.gdshader', '.tscn'))
        return files
    if kind == 'system':
        data = systems.load(folder)
        files = {'system.tscn', 'planet_sprite.gd', 'planet_lit.gdshader', 'orbit.gd'}
        for body in [data['centre'], *data['bodies']]:
            name = body['name']
            meta = destination(folder, Path(name) / (name + '.json'))
            files.update(Path(name) / file for file in _planet_files(meta) if not file.endswith('.json'))
        return files
    raise ValueError(tr('Unknown 2D task.'))


def copy_game_files(kind, path, stage, *, standalone=True):
    """The caller owns the empty stage. Check every path before starting the copy."""
    path = Path(path).absolute()
    folder = path.parent
    destination(folder, Path(path.name))
    if path.suffix != ('.tscn' if kind in ('backdrop', 'stack') else '.json'):
        raise ValueError(tr('Choose a valid result file.'))
    files, notices, index = _selection(kind, path)
    if kind != 'stack':
        files.add('PixelPlanets-LICENSE.txt')
    sources = []
    for rel in sorted(map(Path, files)):
        source = destination(folder, rel)
        if not source.is_file():
            raise FileNotFoundError(source)
        sources.append((source, stage / rel))
    for i, (source, target) in enumerate(sources, 1):
        report_stage(tr('Copying game files  {0}/{1}', i, len(sources)))
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    if index is not None:
        with (stage / 'ships.json').open('x', encoding='utf8') as stream:
            json.dump(index, stream, indent=2, ensure_ascii=False)
    if standalone:
        credits.write(stage, notices)
    return notices


def unique_folder(parent, name):
    name = asset_name(name)
    folder = parent / name
    n = 2
    while folder.exists() or folder.is_symlink():
        folder = parent / f'{name}-{n}'
        n += 1
    return folder
