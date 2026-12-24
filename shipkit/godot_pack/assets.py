"""Resolve and install the backdrop assets referenced by one system."""
import json
import os
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SKY = ROOT / 'godot' / 'benchmark' / 'backdrop'
SKY_FACES = ('front', 'back', 'left', 'right', 'top', 'bottom')
BODIES = ('star', 'gas', 'terran', 'moon')
# Godot import settings for the backdrop's images, written only where the project has none (Godot fills in the rest):
# sky faces VRAM-compressed as a game's sky would be, high quality (BPTC on PC, ASTC 4x4 on phones: 1 MB a face; the
# plain S3TC/ETC2 of 0.5 MB darkened the dark nebulae and tinted stars green), sprites lossless (pixel art)
IMPORT = ('[remap]\n\nimporter="texture"\ntype="CompressedTexture2D"\n\n[params]\n\n'
          'compress/mode={mode}\ncompress/high_quality={hq}\nmipmaps/generate={mips}\ndetect_3d/compress_to=0\n')


def _body_images(path):
    """A sheet can only refer to PNGs next to its own metadata."""
    meta = json.loads(path.read_text(encoding='utf-8-sig'))
    if not isinstance(meta, dict) or not isinstance(meta.get('sizes'), list) or not meta['sizes']:
        raise ValueError(f'backdrop: missing sizes in {path}')
    if meta.get('surface') == path.stem:
        yield f'{path.stem}_field.png'
    for size in meta['sizes']:
        if not isinstance(size, dict) or not size.get('image'):
            raise ValueError(f'backdrop: missing image in {path}')
        for name in (size['image'], size.get('normal_map')):
            if name is None:
                continue
            if (not isinstance(name, str) or any(c in name for c in ('/', '\\', ':', '\0'))
                    or Path(name).suffix.lower() != '.png'):
                raise ValueError(f'backdrop: invalid image name in {path}: {name!r}')
            yield name


def backdrop_files(src):
    """{'sky': {file: folder}, 'bodies': {...}} of the space backdrop in SRC: a folder with sky/ and bodies/
    (godot/benchmark/backdrop, the owner's pick) or a backdrop/bodies_test.py output (sky_nosun/, bodies/); or a
    message naming what is missing"""
    sky = os.path.join(src, 'sky') if os.path.isdir(os.path.join(src, 'sky')) else os.path.join(src, 'sky_nosun')
    bodies = os.path.join(src, 'bodies')
    want = {'sky': {f'{f}.png': sky for f in SKY_FACES}, 'bodies': {}}
    want['sky']['params.json'] = sky
    for n in BODIES:
        want['bodies'][f'{n}.json'] = bodies
        path = Path(bodies, f'{n}.json')
        if path.is_file():
            try:
                want['bodies'].update(dict.fromkeys(_body_images(path), bodies))
            except (ValueError, OSError) as exc:
                return f'backdrop: {path}: {exc}'
    missing = [os.path.join(d, f) for k in want for f, d in want[k].items() if not os.path.isfile(os.path.join(d, f))]
    if missing:
        return (f'backdrop: missing {missing[0]}' + (f' and {len(missing) - 1} more' if len(missing) > 1 else '') +
                ' (a folder with sky/ and bodies/, or a backdrop/bodies_test.py output)')
    return want


def bench_backdrop(want, out, generated=None, layout=None):
    """the space backdrop (backdrop_files) into OUT/backdrop: sky/ (six faces, params.json), bodies/ (NAME.json and the
    images it lists), sky_body.gd and the sky shader from backdrop/; files of an earlier backdrop go"""
    from backdrop.systems import fields, default_layout
    if layout is None:
        layout = default_layout()
    dst = os.path.join(out, 'backdrop')
    generated = generated or {}
    # The same inventory may be reused for several output projects. Include only
    # the terrain and crater maps that this layout references.
    bodies = dict(want['bodies'])
    for name in fields(layout):
        bodies[f'{name}_field.png'] = bodies['moon.json']
    want = {**want, 'bodies': bodies}
    for k, files in want.items():
        d = os.path.join(dst, k); os.makedirs(d, exist_ok=True)
        # Retire only files owned by the previous backdrop, not local game assets.
        if k == 'bodies':
            previous = {p.name for p in (DEFAULT_SKY / 'bodies').glob('*_field.png')}
            for n in BODIES:
                meta = Path(d, n + '.json')
                if meta.is_file():
                    try:
                        previous.update(set(_body_images(meta)))
                    except ValueError:
                        # A broken previous manifest cannot identify obsolete images.
                        continue
            for name in previous - files.keys():
                Path(d, name).unlink(missing_ok=True)
                Path(d, name + '.import').unlink(missing_ok=True)
        for f, sd in files.items():
            field = f.endswith('_field.png')
            if k == 'bodies' and f in generated:
                Path(d, f).write_bytes(generated[f])
            else:
                shutil.copyfile(os.path.join(sd, f), os.path.join(d, f))
            imp = os.path.join(d, f + '.import')
            if f.endswith('.png') and not os.path.exists(imp):
                settings = IMPORT.format(mode=2 if k == 'sky' else 0, hq='true' if k == 'sky' else 'false',
                                         mips='true' if field else 'false')
                Path(imp).write_text(settings, encoding='utf8')
    Path(dst, 'system.json').write_text(json.dumps(layout, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    for f in ('sky_body.gd', 'sky_system.gd', 'skybox_faces.gdshader', 'celestial.gdshader',
              'stellar.gdshaderinc', 'weather.gdshaderinc', 'prominence.gdshader', 'asteroid.gdshader',
              'belt.gdshaderinc', 'belt_dust.gdshader'):
        shutil.copyfile(ROOT / 'backdrop' / f, os.path.join(dst, f))


def prepare_backdrop(source, system_seed, body_seed):
    """Validate assets and optionally bake maps before touching the project."""
    from backdrop.systems import fields, generate
    inventory = backdrop_files(Path(source).resolve() if source else DEFAULT_SKY)
    if isinstance(inventory, str):
        raise ValueError(inventory)
    layout = generate(system_seed)
    extra = fields(layout)
    generated = None
    if body_seed is None:
        for name in extra:
            path = Path(inventory['bodies']['moon.json'], f'{name}_field.png')
            if not path.is_file():
                raise ValueError(f'backdrop: missing {path}')
    else:
        try:
            from backdrop.surfaces import bake
        except ModuleNotFoundError as exc:
            if exc.name != 'numpy':
                raise
            raise ValueError('--body-seed requires NumPy. Use the same Python as shipkit.py build.') from exc
        generated = bake(DEFAULT_SKY / 'bodies', body_seed, extra)
    return inventory, generated, layout
