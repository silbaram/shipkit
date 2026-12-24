"""Standalone Godot stacks. All required textures are scene dependencies."""
import json
import math
from pathlib import Path
import shutil

import credits
from .engine import PROJECT, ROOT, asset_name, output_folder, report_stage
from .output import staged_output
from .stack import build_with_origin
from .sprite_sheet import SpriteSheet


def _scene(name, meta):
    # Embedded metadata also works when a game exports only referenced resources.
    fields = ('size', 'columns', 'bounds', 'squash', 'center_m', 'sockets_m',
              'metres_per_pixel', 'voxels_per_metre', 'quality', 'faction', 'source_id', 'ship_origin')
    data = {key: meta[key] for key in fields}
    if 'regions' in meta:
        data['regions'] = meta['regions']
    payload = json.dumps(data, ensure_ascii=False, allow_nan=False)
    return '\n'.join([
        '[gd_scene load_steps=4 format=3]', '',
        '[ext_resource type="Script" path="stack_sprite.gd" id="script"]',
        f'[ext_resource type="Texture2D" path="{name}_slices.png" id="color"]',
        f'[ext_resource type="Texture2D" path="{name}_surface.png" id="surface"]', '',
        f'[node name="{name}" type="CanvasGroup"]',
        'script = ExtResource("script")',
        'atlas = ExtResource("color")',
        'surface = ExtResource("surface")',
        f'stack_data = {payload}', ''])


def export_stacks(inputs, folder, mpp, cache=None, quality='standard', *, sheet=None):
    out = output_folder(folder)
    cache = output_folder(cache or ROOT / 'out/pixel/stack_cache')
    if out.is_relative_to(cache) or cache.is_relative_to(out):
        raise ValueError('게임용 폴더와 단면 캐시를 분리하세요.')
    if out.exists() and any(out.iterdir()):
        raise ValueError(f'슬라이스 묶음은 새 폴더에 저장하세요. {out}')
    files = []
    seen = set()
    for src in map(Path, inputs):
        for model in sorted(src.glob('*.glb')) if src.is_dir() else [src]:
            if not model.is_file() or model.suffix.lower() != '.glb':
                raise ValueError(f'GLB 파일이 필요합니다. {model}')
            key = asset_name(model.stem).casefold()
            if key in seen:
                raise ValueError(f'중복 함선 이름입니다. {model.stem}')
            seen.add(key)
            files.append(model)
    if not files:
        raise ValueError('변환할 GLB가 없습니다.')
    references = []
    if sheet:
        if len(files) != 1:
            raise ValueError('시트와 대조할 때는 함선 한 척을 선택하세요.')
        _, reference = SpriteSheet.read_with_metadata(sheet)
        references.append(reference)
    index = []
    with staged_output(out) as stage:
        for file in ('stack_sprite.gd', 'stack_lit.gdshader', 'ply2d-LICENSE.txt'):
            shutil.copyfile(PROJECT / 'tools/ships' / file, stage / file)
        for i, model in enumerate(files, 1):
            name = model.stem
            report_stage(f'슬라이스 내보내기 {i}/{len(files)} · {name}')
            manifest, origin = build_with_origin(model, cache, mpp, quality, references=references)
            meta = json.loads(manifest.read_text('utf8'))
            meta['ship_origin'] = origin
            for layer in ('slices', 'surface'):
                shutil.copyfile(manifest.with_name(layer + '.png'), stage / f'{name}_{layer}.png')
            (stage / (name + '.tscn')).write_text(_scene(name, meta), 'utf8')
            # Sort the example fleet by its on-screen extent, not its voxel count.
            extent = math.hypot(*meta['size']) / (mpp * meta['voxels_per_metre'])
            index.append(dict(name=name, scene=name + '.tscn', cell=math.ceil(extent),
                              source_id=meta['source_id'], ship_origin=origin))
        credits.write(stage, credits.parts('stack', (row['ship_origin'] for row in index)), existing=out)
        data = dict(projection='stack', metres_per_pixel=mpp, quality=quality, ships=index)
        (stage / 'ships.json').write_text(json.dumps(data, indent=2, ensure_ascii=False), 'utf8')
    print(f'{len(files)} stacks: {out}', flush=True)
    return 0
