"""After check_studio_workflow.py, pass its output and a --compare battle project."""
from dataclasses import replace
import json
from pathlib import Path
import shutil
import sys
import tempfile

from check_studio_workflow import PROJECT, ROOT, godot
from studio_game import prepare_game, play
from studio_publish import connections, install_example, next_example, plan_change
from studio_scene import Asset, Layout
from test_studio_scene import planet


def run(game, shots, *args, script='scene_check.gd', expected='OK'):
    path = PROJECT / 'tools/tests' / script
    play(godot(), game, extra=['--position', '-32000,-32000', '--quit-after', '150',
                               '-s', path, '--', *args], logs=shots)
    output = (shots / 'play.log').read_text('utf8')
    assert expected in output, output
    print(output[output.index(expected):].strip(), flush=True)


def mixed(tmp, cli, battle, shots):
    scene = Layout.empty()
    for file, x, y, options in [
        (battle / 'bd/Planet.tscn', 690, 270, dict(turn=120, diameter=280)),
        (battle / 'bd/Planet.tscn', 125, 80, dict(turn=-120, diameter=95)),
        (cli / 'system/system.json', 310, 270, {}),
        (cli / 'test_00/planet.json', 795, 100, {}),
        (battle / 'fleet/battleship_03.tscn', 230, 395, dict(angle=15)),
        (battle / 'sheets/fighter_02.json', 480, 270, dict(angle=45)),
        (next((cli / 'ships').glob('fighter_*.json')), 495, 230, dict(angle=45)),
    ]:
        scene = scene.add(Asset.open(file))
        p = replace(scene.items[-1], x=x, y=y, **options)
        scene = replace(scene, items=(*scene.items[:-1], p))
    scene.items[-2].exchange(Asset.open(battle / 'fleet/fighter_02.tscn'))
    path = tmp / '배치.json'
    scene.save(path)
    restored = Layout.parse(json.loads(path.read_text('utf8')), tmp)
    assert restored == scene
    game = next_example(tmp)
    prepare_game(restored, tmp / 'build')
    install_example(tmp / 'build', game)
    moved = tmp / '원본 없는 프로젝트'
    game.rename(moved)
    assert len(list(moved.rglob('*_slices.png'))) == 1
    assert not list(moved.rglob('*.glb'))
    run(moved, shots, 'layout', shots / 'layout.png', expected='LAYOUT OK')


def battle_test(tmp, source, shots):
    game, store = tmp / '기존 게임', tmp / 'studio'
    shutil.copytree(source, game, ignore=shutil.ignore_patterns('.godot', '*.uid', '*.import', 'previews'))
    prepared = {}
    for seed in (1234, 1235):
        dest = tmp / str(seed)
        prepare_game(planet(tmp, seed).path, dest)
        prepared[seed] = dest / 'content'
    battle = game / 'battle.tscn'
    main = battle.read_text('utf8')
    project = (game / 'project.godot').read_bytes()
    script = (game / 'battle.gd').read_bytes()
    for i, seed in enumerate((1234, 1235, 1235, 1234)):
        link = next(connections(store, game), None)
        change = plan_change(store, game, prepared[seed], str(seed), link=link, undo=i == 3)
        assert change.commit() == (i != 2)
        assert battle.read_text('utf8') == main and (game / 'project.godot').read_bytes() == project
        assert (game / 'battle.gd').read_bytes() == script
        if i == 0:
            # Simulate the one-time instance placement normally done in the Godot editor.
            scene = change.scene_path
            ref = f'[ext_resource type="PackedScene" path="{scene}" id="placed"]'
            node = '[node name="Added" parent="." instance=ExtResource("placed")]\nposition = Vector2(180, 140)'
            main = main.replace('load_steps=3', 'load_steps=4').replace('[node name="Battle"', ref + '\n\n[node name="Battle"')
            main = main.replace('[node name="Sun"', node + '\n\n[node name="Sun"')
            battle.write_text(main, encoding='utf8')
            (change.folder / 'readme.txt').write_text('keep')
        assert change.scene_path == scene and (change.folder / 'readme.txt').read_text() == 'keep'
        run(game, shots, str(seed), shots / f'battle_{i}.png', expected='BATTLE OK')
    run(game, shots, shots, 'Added', script='stack_game_check.gd', expected='STACK SCENES')
    assert 'COMPARE failures 0' in (shots / 'play.log').read_text('utf8')


if __name__ == '__main__':
    workflow = Path(sys.argv[1]).resolve()
    battle = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else ROOT / 'out/battle_compare'
    shots = Path(tempfile.mkdtemp(prefix='게임 장면 ', dir=workflow))
    print(shots, flush=True)
    with tempfile.TemporaryDirectory(prefix='Studio 검사 ') as folder:
        mixed(Path(folder), workflow / 'cli', battle, shots)
        battle_test(Path(folder), battle, shots)
