"""Assemble portable 2D scenes and run them in a separate preview host."""
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import credits
from pixels.delivery import copy_game_files
from pixels.engine import PROJECT, report_stage
from studio_scene import Asset, Layout, SHIPS
from studio_publish import inventory
from studio_jobs import Worker


PROJECT_CONFIG = """config_version=5

[application]
config/name="Shipkit Studio"
run/main_scene="res://preview.tscn"

[display]
window/size/viewport_width=960
window/size/viewport_height=540

[rendering]
renderer/rendering_method="gl_compatibility"
environment/defaults/default_clear_color=Color(0.025, 0.046, 0.086, 1)
"""


def build_scene(layout, folder):
    """The reusable scene has no camera, lighting rig, background or project paths."""
    if not layout.items:
        raise ValueError('장면에 에셋을 먼저 추가하세요.')
    resources, refs = {}, []
    notices = set()
    nodes = ['[node name="Shipkit" type="Node2D"]']
    for p in layout.items:
        a = p.asset
        if a not in resources:
            a.verify()
            tag = f'a{len(resources)}'
            resources[a] = tag
            notices.update(copy_game_files(a.kind, a.path, folder / tag, standalone=False))
            path = a.path.with_suffix('.tscn')
            if a.kind == 'system':
                # Standalone orbit exports and the battle both use mask 2. Separate
                # their light channels in the copy or nearby ships get lit twice.
                orbit = folder / tag / path.name
                masks = {'range_item_cull_mask = 2': 'range_item_cull_mask = 4',
                         'light_mask = 2': 'light_mask = 4'}
                lines = orbit.read_text('utf8').splitlines()
                orbit.write_text('\n'.join(masks.get(line, line) for line in lines) + '\n', 'utf8')
            refs.append(f'[ext_resource type="PackedScene" path="{tag}/{path.name}" id="{tag}"]')
        nodes += ['', f'[node name="Item_{p.id}" parent="." instance=ExtResource("{resources[a]}")]',
                  f'position = Vector2({p.x}, {p.y})']
        if a.kind in SHIPS:
            nodes += [f'heading = {math.radians(p.angle)}', 'light_mask = 2']
        elif a.kind == 'backdrop':
            if p.diameter is not None:
                nodes.append(f'pixels = {p.diameter}')
            if p.turn is not None:
                nodes.append(f'turn_seconds = {float(p.turn)}')
    header = f'[gd_scene load_steps={len(refs)+1} format=3]'
    (folder / 'main.tscn').write_text('\n'.join([header, '', *refs, '', *nodes, '']), 'utf8')
    credits.write(folder, notices)
    return notices


def prepare_game(scene, game):
    layout = scene if isinstance(scene, Layout) else Layout.one(Asset.open(scene))
    notices = build_scene(layout, game / 'content')
    credits.write(game, notices)
    inventory(game / 'content')
    report_stage('미리보기 장면 준비 중')
    live = layout.single and layout.items[0].asset.kind == 'backdrop'
    script = 'preview_planet.gd' if live else 'preview_scene.gd'
    shutil.copyfile(PROJECT / 'tools/godot' / script, game / 'preview.gd')
    (game / 'project.godot').write_text(PROJECT_CONFIG, encoding='utf8')
    size = '' if live else f'canvas_size = Vector2({layout.width}, {layout.height})'
    if layout.single and not live:
        size += '\ncentered = true'
    (game / 'preview.tscn').write_text(f"""[gd_scene load_steps=3 format=3]

[ext_resource type="Script" path="res://preview.gd" id="1"]
[ext_resource type="PackedScene" path="res://content/main.tscn" id="2"]

[node name="Preview" type="Node2D"]
script = ExtResource("1")
{size}

[node name="Layout" parent="." instance=ExtResource("2")]

[node name="Sun" type="DirectionalLight2D" parent="."]
rotation = -0.785398
height = 0.6
range_item_cull_mask = 2
""", encoding='utf8')


def play(engine, game, *, extra=(), logs=None):
    for phase, args, timeout, filename in (
            ('Godot 가져오기 중', ['--headless', '--import'], 120, 'import.log'),
            ('게임에서 보는 중', ['--audio-driver', 'Dummy', *extra], None, 'play.log')):
        report_stage(phase)
        log = (logs or game.parent) / filename
        code = subprocess.call([engine, '--path', game, '--log-file', log, *args], timeout=timeout,
                               creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        output = log.read_text('utf8', errors='replace') if log.is_file() else ''
        if code or not log.is_file() or 'ERROR:' in output:
            print(output, flush=True)
            raise RuntimeError(f'Godot 실행 오류 ({code})')


class GamePreview(Worker):
    def __init__(self, scene, engine, logs, *, installed=False, build_only=False):
        logs.mkdir(parents=True, exist_ok=True)
        # The parent owns the folder so cancelling the worker also releases its files.
        self.temp = tempfile.TemporaryDirectory(prefix='shipkit-preview-', ignore_cleanup_errors=True)
        self.build_only = build_only
        self.prepared = Path(self.temp.name) / 'game'
        try:
            if isinstance(scene, Layout):
                path = Path(self.temp.name) / 'input.json'
                scene.save(path)
                scene = path
            self.launch([Path(__file__).resolve(), scene, engine, self.temp.name,
                         'build' if build_only else 'installed' if installed else 'preview'],
                        logs / 'preview.log', '미리보기 준비 중')
        except BaseException:
            self.temp.cleanup()
            raise

    def poll(self):
        code = super().poll()
        if code is not None and (not self.build_only or self.cancelled or code):
            self.temp.cleanup()
        return code

    def result(self):
        super().result()
        try:
            self.log.unlink(missing_ok=True)
        except OSError:
            pass  # An open diagnostic file must not invalidate a completed preview.


if __name__ == '__main__':
    source, engine, work = map(Path, sys.argv[1:4])
    project = source
    if sys.argv[4] != 'installed':
        project = work / 'game'
        if source.suffix == '.json':
            source = Layout.parse(json.loads(source.read_text('utf8')), source.parent)
        prepare_game(source, project)
    if sys.argv[4] != 'build':
        play(engine, project, logs=work)
