"""Optional real-asset checks. Bake top and oblique fleets before running this script."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import os
import tempfile

from check_pixel_pack import geometry, verify, check_rotary
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'shipkit'))
from pixels.delivery import copy_game_files
from pixels.engine import PROJECT, godot, run_script
from pixels.stack import build
from pixels.stack_source import check_source
from pixels.sprite_sheet import SpriteSheet

NAMES = ('fighter_02', 'fighter_01', 'fighter_03', 'cruiser_02', 'battleship_02')
ANGLES = (0, 9, 22.5, 45, 90)


def sample(pack, row, top, oblique, work):
    model = pack / row['file']
    name = model.stem
    center, sockets, textures = geometry(model)
    record = {k: row[k] for k in ('file', 'seed', 'faction')}
    record.update(center_m=center.tolist(), sockets_m={k: v.tolist() for k, v in sockets.items()},
                  inputs={f: hashlib.sha256((pack / f).read_bytes()).hexdigest()
                          for f in [row['file'], *textures]})
    for mode, folder in [('top', top), ('oblique', oblique)]:
        verify(pack, folder, row)
        sheet, meta = SpriteSheet.read_with_metadata(folder / (name + '.json'))
        check_source(model, meta)
        assert sheet.projection == mode
        record[mode] = dict(mpp=sheet.mpp, cell=sheet.cell, directions=sheet.directions,
                            displayed=[int(a*sheet.directions/360 + .5)*360/sheet.directions for a in ANGLES])
    manifest = build(model, work / 'cache', sheet.mpp)
    assert build(model, work / 'cache', sheet.mpp) == manifest
    data = json.loads(manifest.read_text('utf8'))
    assert data['sockets_m'].keys() == sockets.keys()
    for key in sockets:
        np.testing.assert_allclose(data['sockets_m'][key], sockets[key], atol=1e-5)
    assert np.linalg.norm(center - data['center_m']) < .01, (name, center, data['center_m'])
    w, h, count = data['size']
    cols = data['columns']
    record['stack'] = dict(size=data['size'], columns=cols, angles=ANGLES)
    with Image.open(manifest.with_name('slices.png')) as atlas:
        assert max(atlas.size) <= 4096
        alpha = np.array(atlas)[..., 3].reshape(-1, h, cols, w).transpose(0, 2, 1, 3).reshape(-1, h, w)
        assert np.count_nonzero(alpha[:count]) == data['occupied']
        assert not alpha[count:].any()
        with Image.open(manifest.with_name('surface.png')) as surface:
            assert atlas.size == surface.size
            material = np.asarray(surface)[..., 3]
            assert np.array_equal(np.asarray(atlas)[..., 3] > 0, material > 0)
            assert np.count_nonzero(material == 255) == data['lamps'] > 0
        for i in (0, cols - 1, cols, count - 1):
            if i < count:
                y, x = np.nonzero(alpha[i])
                if len(x):
                    assert data['bounds'][i] == [x.min(), y.min(), x.max()+1, y.max()+1]
        if name == 'fighter_02':
            point = (sockets['socket_rotary_0'] - center)[[0, 2]] * data['voxels_per_metre']
            mask = alpha[:count].any(axis=0)
            check_rotary(mask, point)
            try:
                check_rotary(mask[::-1], point)
            except AssertionError:
                pass
            else:
                raise AssertionError('mirrored rotary barrel was accepted')
    assert data['faction'] == row['faction'] and data['quality'] == 'standard'
    run_script('tools/tests/stack_check.gd', manifest, 0, name, oblique / (name + '.json'),
               top / (name + '.json'), timeout=40)
    return record, manifest


def profile(top, oblique, paths, work):
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        project = Path(tmp)
        (project / 'project.godot').write_text('config_version=5\n', 'utf8')
        tools = project / 'tools/ships'
        tools.mkdir(parents=True)
        for file in ('stack_sprite.gd', 'stack_lit.gdshader'):
            shutil.copyfile(PROJECT / 'tools/ships' / file, tools / file)
        for name, path in paths.items():
            for folder, mode in [(top, 'top'), (oblique, 'oblique')]:
                target = project / mode / name
                target.mkdir(parents=True)
                copy_game_files('ships', folder / (name + '.json'), target)
            dst = project / 'stack' / name
            dst.mkdir(parents=True)
            for filename in ('stack.json', 'slices.png', 'surface.png'):
                shutil.copyfile(path.with_name(filename), dst / filename)
        for mode in ('top', 'oblique', 'stack'):
            print(mode, 'PNG bytes', sum(p.stat().st_size for p in (project / mode).rglob('*.png')))
        for task, args in [('import', ['--headless', '--import']),
                           ('profile', ['--windowed', '--disable-vsync', '--position', '-32000,-32000',
                                        '--audio-driver', 'Dummy', '--rendering-method', 'gl_compatibility',
                                        '--rendering-driver', 'opengl3', '-s', PROJECT / 'tools/tests/ship_profile.gd'])]:
            log = work / (task + '.log')
            subprocess.run([godot(), '--path', project, '--log-file', log, *args],
                           creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
                           stdout=subprocess.DEVNULL, timeout=180, check=True)
            result = log.read_text('utf8')
            assert 'ERROR:' not in result, log
        assert result.count('PROFILE ') == 18, log
        print(result)


def studio(model, work):
    """Use the real Studio worker. A stack export must leave the open sheet intact."""
    from contextlib import chdir
    from unittest.mock import patch
    from check_studio_workflow import session, run, pixel, compare
    with tempfile.TemporaryDirectory(dir=work, prefix='단면 비교 ') as tmp, chdir(tmp), session() as app:
        panel = app.switch('convert')
        with patch('tkinter.filedialog.askopenfilename', return_value=str(model)):
            panel.choose_btn.invoke()
        panel.folder = Path(tmp) / '시트'
        run(panel, panel.convert_btn)
        top = panel.item
        panel.projection.set('사선')
        panel.change_projection()
        run(panel, panel.convert_btn)
        panel.preview.step(1)
        first = panel.item
        assert panel.comparison_sheet(panel.preview.sheet) == top.path
        panel.quality.set('고품질')
        panel.mpp.set('0.15')
        game = Path(tmp) / '게임 폴더'
        game.mkdir()
        with patch('tkinter.filedialog.askdirectory', return_value=str(game)):
            run(panel, panel.pack_btn)
        folder, = game.iterdir()
        with patch.object(panel, 'open_path') as opened:
            panel.folder_buttons[1].invoke()
            opened.assert_called_once_with(folder)
        assert first is panel.item and panel.preview.index == 1
        assert not list(folder.rglob('*.log')) and not (folder / 'stack.json').exists()
        other = Path(tmp) / 'CLI'
        pixel('stack-pack', model, '--out', other, '--quality', 'high', '--mpp', '0.15')
        compare(other, folder)
        print('Studio stack export OK')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--studio', action='store_true', help='also exercise the Tk stack export')
    for arg in ('pack', 'top', 'oblique', 'work'):
        parser.add_argument(arg, type=Path)
    a = parser.parse_args()
    pack, top, oblique, work = (s.resolve() for s in (a.pack, a.top, a.oblique, a.work))
    work.mkdir(parents=True, exist_ok=True)
    os.environ['STACK_SHOTS'] = str(work)
    rows = {Path(r['file']).stem: r for r in json.loads((pack / 'fleet.json').read_text('utf8'))}
    records, paths = [], {}
    for name in NAMES:
        record, paths[name] = sample(pack, rows[name], top, oblique, work)
        records.append(record)
    (work / 'samples.json').write_text(json.dumps(records, indent=2), 'utf8')
    profile(top, oblique, paths, work)
    if a.studio:
        studio(pack / 'fighter_02.glb', work)


if __name__ == '__main__':
    main()
