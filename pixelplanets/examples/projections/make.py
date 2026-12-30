"""Bake one Shipkit GLB in four views into a standalone Godot 4 grid comparison."""
import argparse
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / 'shipkit'))
from commands.cli import main as shipkit
from pixels.engine import output_folder
from pixels.output import staged_output
from ship_projections import PROJECTIONS


PROJECT = """config_version=5

[application]
config/name="Shipkit Projection Lab"
run/main_scene="res://compare.tscn"

[display]
window/size/viewport_width=1360
window/size/viewport_height=560
window/stretch/mode="viewport"

[rendering]
renderer/rendering_method="gl_compatibility"
textures/canvas_textures/default_texture_filter=0
"""

SCENE = """[gd_scene load_steps=2 format=3]

[ext_resource type="Script" path="res://compare.gd" id="1"]

[node name="Comparison" type="Node2D"]
script = ExtResource("1")

[node name="Sun" type="DirectionalLight2D" parent="."]
rotation = -0.65
height = 0.8
energy = 1.1
range_item_cull_mask = 2
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('model', type=Path)
    parser.add_argument('game', type=Path)
    parser.add_argument('--mpp', type=float, default=.1)
    a = parser.parse_args()
    if not a.model.is_file() or a.model.suffix.lower() != '.glb':
        parser.error('Choose one GLB file.')
    try:
        game = output_folder(a.game)
        if game.exists() and any(game.iterdir()):
            parser.error('Choose a new or empty folder for this example.')
        with staged_output(game) as stage:
            for view in PROJECTIONS:
                code = shipkit(['pixel', 'ships', str(a.model), '--projection', view, '--mpp', str(a.mpp),
                                '--supersample', '4', '--out', str(stage / view)])
                if code:
                    raise SystemExit(code)
            shutil.copyfile(HERE / 'compare.gd', stage / 'compare.gd')
            (stage / 'project.godot').write_text(PROJECT, 'utf8')
            (stage / 'compare.tscn').write_text(SCENE, 'utf8')
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f'Open {game} in Godot 4 and press F5. Left/right rotate, S toggles sockets.')


if __name__ == '__main__':
    main()
