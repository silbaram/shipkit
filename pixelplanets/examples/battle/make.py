"""Build a standalone Godot battle from Shipkit GLBs on Windows or Unix."""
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
config/name="battle"
run/main_scene="res://battle.tscn"

[display]
window/size/viewport_width=960
window/size/viewport_height=540
window/stretch/mode="viewport"

[rendering]
renderer/rendering_method="gl_compatibility"
textures/canvas_textures/default_texture_filter=0
"""


def pixel(*args):
    result = shipkit(['pixel', *map(str, args)])
    if result:
        raise SystemExit(result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('ships', type=Path, help='GLB or folder of GLBs')
    parser.add_argument('game', nargs='?', default='battle_game')
    parser.add_argument('mode', nargs='?', default='top', choices=[*PROJECTIONS, 'stack', 'compare'])
    a = parser.parse_args()
    try:
        game = output_folder(a.game)
        if game.exists() and any(game.iterdir()):
            parser.error(f'Choose a new or empty folder for the example. {game}')
        with staged_output(game) as stage:
            pixel('backdrop', HERE / 'planet.json', stage / 'bd', 'Planet', '--turn', 90)
            if a.mode in ('stack', 'compare'):
                pixel('stack-pack', a.ships, '--out', stage / 'fleet')
                if a.mode == 'compare':
                    pixel('ships', a.ships, '--projection', 'oblique', '--out', stage / 'sheets')
            else:
                pixel('ships', a.ships, '--projection', a.mode, '--out', stage / 'fleet')
            for name in ('battle.gd', 'battle.tscn'):
                shutil.copyfile(HERE / name, stage / name)
            (stage / 'project.godot').write_text(PROJECT, encoding='utf8')
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f'Open {game} in Godot 4 and run it.')


if __name__ == '__main__':
    main()
