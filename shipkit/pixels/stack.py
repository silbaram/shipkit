"""Build and reuse lit ply2d slices. Node stays optional for both sheet projections."""
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

import credits
from .engine import ROOT, PROJECT, godot, output_folder, require_images, report_stage
from .output import staged_output
from .ships import OBLIQUE_SQUASH, validate_scale
from .spec import number
from .sprite_sheet import SpriteSheet, sheet_image
from .stack_geometry import draw_regions, region_penalty
from .stack_source import read_model, prepare, signature, validate_reference, faction_for

from studio_i18n import tr

VERSION = '0.1.1'
FORMAT = 3
# Longest axis (minimum, maximum), palette budget. Keep standard compatible with phase 26.
QUALITY = {'low': (96, 144, 48), 'standard': (144, 256, 96),
           'high': (192, 256, 160), 'showcase': (256, 256, 224)}
BRIDGE = Path(__file__).with_name('voxelize.mjs')
NPM = 'npm.cmd' if os.name == 'nt' else 'npm'
INSTALL = f'{NPM} install --prefix out/tools/ply2d --ignore-scripts --no-save ply2d@{VERSION}'


def node_runtime():
    node = shutil.which('node')
    if not node:
        raise ValueError(tr('Creating slices requires Node.js 20 or later.'))
    result = subprocess.run([node, '-v'], timeout=10, capture_output=True, encoding='utf8', errors='replace',
                            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    version = result.stdout.strip()
    major = version.removeprefix('v').split('.')[0]
    if result.returncode or not major.isdecimal() or int(major) < 20:
        raise ValueError(tr('Node.js 20 or later is required. {0}', version or node))
    return node, version


def ply2d_package():
    package = ROOT / 'out/tools/ply2d/node_modules/ply2d'
    manifest = package / 'package.json'
    try:
        data = json.loads(manifest.read_text('utf8')) if manifest.is_file() else None
    except ValueError as exc:
        raise ValueError(tr('Cannot read the ply2d configuration. {0}\n  {1}', manifest, INSTALL)) from exc
    files = ('dist/importers/glb.js', 'dist/importers/voxelize.js', 'LICENSE')
    if (not isinstance(data, dict) or data.get('version') != VERSION
            or not all((package / file).is_file() for file in files)):
        raise ValueError(tr('Install ply2d {0} to create slices.\n  {1}', VERSION, INSTALL))
    return package


def dependency():
    return node_runtime()[0], ply2d_package()


def layout(size):
    # At most 256 layers of 256 x 256. A 16 x 16 grid always fits in 4096.
    w, h, layers = size
    columns = min(layers, max(1, math.ceil(math.sqrt(layers * h / w))), 4096 // w)
    columns = max(columns, math.ceil(layers / (4096 // h)))
    return columns, math.ceil(layers / columns)


def atlas(folder, out, size):
    from PIL import Image
    w, h, layers = size
    cols, rows = layout(size)
    bounds = []
    hashes = {}
    for layer in ('slices', 'surface'):
        source = Image.frombytes('RGBA', (w, h * layers), (folder / (layer + '.rgba')).read_bytes())
        result = Image.new('RGBA', (cols * w, rows * h))
        for i in range(layers):
            tile = source.crop((0, i*h, w, (i+1)*h))
            if layer == 'slices':
                bounds.append(tile.getbbox() or [0, 0, 0, 0])
            result.paste(tile, ((i % cols)*w, (i // cols)*h))
        png = out / (layer + '.png')
        result.save(png)
        hashes[layer] = hashlib.sha256(png.read_bytes()).hexdigest()
    return dict(columns=cols, bounds=bounds, image_hash=hashes['slices'], surface_hash=hashes['surface'])


def _cache_key(mpp, quality, faction, source):
    settings = (FORMAT, VERSION, float(mpp), OBLIQUE_SQUASH, quality, QUALITY[quality], faction, source)
    return hashlib.sha256(json.dumps(settings).encode()).hexdigest()


def _manifest_digest(data):
    fields = {k: v for k, v in data.items() if k != 'manifest_hash'}
    return hashlib.sha256(json.dumps(fields, sort_keys=True, allow_nan=False).encode()).hexdigest()


def _valid_regions(data):
    """Each compact rectangle must stay inside its own nonempty layer."""
    if 'regions' not in data:
        return True  # A flat v3 cache predates compact geometry.
    layers = data['regions']
    if not isinstance(layers, list) or len(layers) != len(data['bounds']):
        return False
    top_visible = False
    for pieces, (left, top, right, bottom) in zip(layers, data['bounds']):
        if not isinstance(pieces, list):
            return False
        if left < right and top < bottom:
            top_visible = bool(pieces)
        for rect in pieces:
            if not isinstance(rect, list) or len(rect) != 4 or any(type(n) is not int for n in rect):
                return False
            x0, y0, x1, y1 = rect
            if not (left <= x0 < x1 <= right and top <= y0 < y1 <= bottom):
                return False
    return top_visible


def _same_resolution(data, mpp):
    minimum, maximum, _ = QUALITY[data['quality']]
    size = max(data['size'])
    if not minimum <= size <= maximum:
        return False
    legacy = 'extent' not in data and 'resolution' not in data
    if legacy:
        # Earlier v3 metadata stores the density only. Leave ambiguous
        # half-voxel rounding to the converter when inverting its formula.
        extent = (size - .001) / data['voxels_per_metre']
    else:
        extent = data.get('extent')
        if type(data.get('resolution')) is not int or data['resolution'] != size:
            return False
    if type(extent) not in (int, float) or not 0 < extent < math.inf:
        return False
    if not math.isclose(data['voxels_per_metre'] * extent, size - .001):
        return False
    # JavaScript Math.round rounds positive ties up.
    fraction, whole = math.modf(extent / mpp)
    if legacy and minimum <= whole < maximum and abs(fraction - .5) < 1e-9:
        # A rounding tie can still be a valid exact-key hit in an old cache.
        return mpp == data['metres_per_pixel'] and whole <= size <= whole + 1
    return min(maximum, max(minimum, whole + (fraction >= .5))) == size


def _cached(path, key, *, scale_for=None):
    if not path.is_file() or path.is_symlink():
        return False
    try:
        data = json.loads(path.read_text('utf8'))
        if scale_for:
            source, faction, quality, mpp = scale_for
            # Reject unrelated entries before reading either atlas.
            if (data['source_id'], data['faction'], data['quality']) != (source, faction, quality):
                return False
            if not _same_resolution(data, mpp):
                return False
        w, h, layers = data['size']
        if not all(type(v) is int and 1 <= v <= 256 for v in (w, h, layers)):
            return False
        cols, rows = layout((w, h, layers))
        if (data['key'] != key or data['format'] != FORMAT or data['columns'] != cols
                or data['manifest_hash'] != _manifest_digest(data)
                or data['ply2d'] != VERSION
                or _cache_key(data['metres_per_pixel'], data['quality'], data['faction'], data['source_id']) != key
                or data['quality'] not in QUALITY or data['faction'] not in ('neutral', 'vanguard', 'corsair', 'sovereign')
                or not isinstance(data['source_id'], str) or len(data['source_id']) != 64
                or data['squash'] != OBLIQUE_SQUASH or not number(data['voxels_per_metre'])
                or data['voxels_per_metre'] <= 0 or not number(data['metres_per_pixel'])
                or not 0.01 <= data['metres_per_pixel'] <= 10
                or len(data['bounds']) != layers or not (path.parent / 'ply2d-LICENSE.txt').is_file()):
            return False
        if any(not all(type(v) is int for v in (x0, y0, x1, y1))
               or not (0 <= x0 <= x1 <= w and 0 <= y0 <= y1 <= h)
               for x0, y0, x1, y1 in data['bounds']):
            return False
        if not _valid_regions(data) or not any(x1 > x0 and y1 > y0 for x0, y0, x1, y1 in data['bounds']):
            return False
        # A different requested scale can happen to fit a damaged old entry.
        # Always check its own scale as well, including density-only v3 files.
        if not _same_resolution(data, data['metres_per_pixel']):
            return False
        if not isinstance(data['sockets_m'], dict) or any(
                not isinstance(p, list) or len(p) != 3 or not all(map(number, p))
                for p in (data['center_m'], *data['sockets_m'].values())):
            return False
        for layer, field in [('slices.png', 'image_hash'), ('surface.png', 'surface_hash')]:
            image = sheet_image(path.parent, layer, cols*w, rows*h)
            if data[field] != hashlib.sha256(image.read_bytes()).hexdigest():
                return False
        return data
    except (ValueError, OSError, KeyError, TypeError, ArithmeticError, RecursionError):
        return False


def _linked(path):
    return path.is_symlink() or getattr(path, 'is_junction', lambda: False)()


def _save_info(stage, info):
    # Keep derived fields ahead of the digest on upgrades as on fresh builds.
    info.pop('manifest_hash', None)
    info['manifest_hash'] = _manifest_digest(info)
    (stage / 'stack.json').write_text(json.dumps(info, indent=2, allow_nan=False), 'utf8')


def _copy_scale(other, folder, info, mpp):
    with staged_output(folder) as stage:
        for name in ('slices.png', 'surface.png', 'ply2d-LICENSE.txt'):
            shutil.copyfile(other / name, stage / name)
        _save_info(stage, dict(info, key=folder.name, metres_per_pixel=mpp))


def _update_regions(path, info, mpp):
    penalty = region_penalty(info, mpp)
    if 'regions' in info and info.get('region_penalty') == penalty:
        return False
    info['regions'] = draw_regions(path, info, penalty)
    info['region_penalty'] = penalty
    return True


def _upgrade_cache(legacy, folder, info, mpp):
    """Keep older caches intact, even when the first operation changes scale."""
    try:
        _update_regions(legacy / 'slices.png', info, mpp)
    except ImportError:
        if info['metres_per_pixel'] == mpp:
            return legacy
    _copy_scale(legacy, folder, info, mpp)
    return folder


def _reuse_scale(folder, source, faction, quality, mpp):
    """Scale is a scene property once the voxel resolution has been chosen."""
    for directory in (folder.parent, folder.parent.parent):
        for other in directory.glob('*'):
            if len(other.name) != 64 or other == folder or _linked(other):
                continue
            info = _cached(other / 'stack.json', other.name, scale_for=(source, faction, quality, mpp))
            if info:
                _upgrade_cache(other, folder, info, mpp)
                return True
    return False


def build(model, parent, mpp, quality='standard', *, references=()):
    manifest, _ = build_with_origin(model, parent, mpp, quality, references=references)
    return manifest


def build_with_origin(model, parent, mpp, quality='standard', *, references=()):
    """Report the origin of the exact geometry used, including on a cache hit."""
    validate_scale(1, mpp)
    if quality not in QUALITY:
        raise ValueError(tr('Check slice quality.'))
    model = Path(model).resolve()
    try:
        report_stage(tr('Checking ship and textures'))
        snapshot = read_model(model)
        origin = credits.document_origin(snapshot[0])
        return _build(model, parent, float(mpp), quality, references, snapshot), origin
    except (KeyError, IndexError, TypeError, AttributeError, ArithmeticError, RecursionError) as exc:
        raise ValueError(tr('Check the GLB mesh, nodes or textures. {0}', model)) from exc


def _build(model, parent, mpp, quality, references, snapshot):
    data, binary, images = snapshot
    source = signature(data, binary, images)
    for sheet in references:
        validate_reference(data, source, sheet)
    faction = faction_for(model, data)
    key = _cache_key(mpp, quality, faction, source)
    root = output_folder(parent)
    # Search only scales of this model, paint and quality. Keep flat v3 caches readable.
    family = root / _cache_key(0, quality, faction, source)[:16]
    folder = family / key
    legacy = root / key
    if any(map(_linked, (family, folder, legacy))):
        raise ValueError(tr('Check the preview cache path. {0}', folder))
    if info := _cached(folder / 'stack.json', key):
        report_stage(tr('Using cached slices'))
        # Only refresh derived geometry in a verified, current-layout cache.
        # Older flat caches and the source images remain untouched.
        try:
            if _update_regions(folder / 'slices.png', info, mpp):
                with staged_output(folder) as stage:
                    _save_info(stage, info)
        except ImportError:
            pass  # Cached atlases remain usable without Pillow.
    elif (legacy / 'stack.json').is_file() and (info := _cached(legacy / 'stack.json', key)):
        report_stage(tr('Measuring cached slices'))
        folder = _upgrade_cache(legacy, folder, info, mpp)
    elif _reuse_scale(folder, source, faction, quality, mpp):
        report_stage(tr('Rescaling cached slices'))
    else:
        return _voxelize(data, binary, images, source, faction, quality, mpp, folder)
    print('cached', folder / 'stack.json', flush=True)
    return folder / 'stack.json'


def _voxelize(data, binary, images, source, faction, quality, mpp, folder):
    path = folder / 'stack.json'
    node, package = dependency()
    require_images()
    report_stage(tr('Creating slices with ply2d'))
    with TemporaryDirectory() as temp:
        work = Path(temp)
        sockets = prepare(data, binary, images, work / 'visible.glb')
        result = subprocess.run([node, BRIDGE, package, work, str(mpp), *map(str, QUALITY[quality])], capture_output=True,
                                encoding='utf8', errors='replace', timeout=180,
                                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        if result.returncode:
            raise ValueError(tr('ply2d conversion failed\n{0}', result.stderr[-1200:]))
        info = json.loads(result.stdout)
        with staged_output(folder) as stage:
            info.update(atlas(work, stage, info['size']))
            info.update(key=folder.name, format=FORMAT, ply2d=VERSION, squash=OBLIQUE_SQUASH,
                        metres_per_pixel=float(mpp), sockets_m=sockets,
                        source_id=source, quality=quality, faction=faction)
            _update_regions(stage / 'slices.png', info, mpp)
            _save_info(stage, info)
            shutil.copyfile(package / 'LICENSE', stage / 'ply2d-LICENSE.txt')
    print('built', path, flush=True)
    return path


def preview_angle(text):
    """Only a completed viewer session can supply a heading to Studio."""
    for line in reversed(text.splitlines()):
        if line.startswith('SHIPKIT_ANGLE '):
            try:
                angle = float(line.removeprefix('SHIPKIT_ANGLE '))
            except ValueError:
                break
            if math.isfinite(angle):
                return angle % 360
            break
    raise ValueError(tr('Cannot read the final rotation angle. Reopen the preview.'))


def stack(a):
    if not math.isfinite(a.angle):
        raise ValueError(tr('Check the rotation angle.'))
    sheets = {}
    references = []
    mpp = a.mpp
    for file in a.sheet or ():
        sheet, reference = SpriteSheet.read_with_metadata(file)
        if sheet.projection in sheets:
            raise ValueError(tr('Choose one top sheet and one oblique sheet.'))
        references.append(reference)
        sheets[sheet.projection] = Path(file).resolve()
        if mpp is None:
            mpp = sheet.mpp
    path = build(a.model, a.out, .3 if mpp is None else mpp, a.quality, references=references)
    if not a.view:
        return 0
    report_stage(tr('Free rotation · Close to return to the sheet'))
    args = [godot(), '--path', PROJECT, '--windowed', '--resolution', '920x620',
            '--rendering-method', 'gl_compatibility', '--audio-driver', 'Dummy',
            '-s', 'res://tools/ships/stack_view.gd', '--', path, str(a.angle % 360), Path(a.model).stem]
    args.extend(sheets.values())
    # On Windows the Godot GUI executable may not forward stdout to Studio.
    with TemporaryDirectory() as tmp:
        log = Path(tmp) / 'preview.log'
        code = subprocess.call([args[0], '--log-file', log, *args[1:]], stdout=subprocess.DEVNULL)
        text = log.read_text('utf8', errors='replace') if log.is_file() else ''
        if 'ERROR:' in text or code:
            raise ValueError(tr('Free rotation preview failed ({0})\n{1}', code, text[-1200:]))
        print('SHIPKIT_ANGLE', preview_angle(text))
    return code
