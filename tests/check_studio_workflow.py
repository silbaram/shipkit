"""Opt-in Studio / CLI regression run. Needs Tk, bpy, Godot, Pillow and NumPy."""
from contextlib import chdir, contextmanager
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import tkinter as tk
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'shipkit'))
from pixels import orbits, spec, systems
from pixels.engine import PROJECT, godot
from pixels.stack_source import check_source
from ship_projections import PROJECTIONS
from studio_i18n import tr
from studio_ui import Studio


@contextmanager
def session():
    root = tk.Tk()
    root.withdraw()
    errors = []
    root.report_callback_exception = lambda kind, exc, tb: errors.append(exc)
    try:
        with patch('tkinter.messagebox.showerror') as dialog, patch('tkinter.messagebox.askyesno', return_value=False):
            app = Studio(root)
            root.update()
            yield app
            root.update()
            if errors:
                raise errors[0]
            dialog.assert_not_called()
    finally:
        root.destroy()


def run(panel, button):
    button.invoke()
    deadline = time.monotonic() + 180
    while panel.job:
        if time.monotonic() > deadline:
            panel.job.cancel()
            raise TimeoutError(panel.job.log)
        button.update()
        time.sleep(.02)
    button.update()
    assert not panel.feedback.retry_action, (panel.feedback.reason, panel.feedback.log)


def pixel(*args):
    subprocess.run([sys.executable, ROOT / 'shipkit.py', 'pixel', *map(str, args)],
                   stdout=subprocess.DEVNULL, check=True, timeout=180)


def compare(cli, studio):
    def products(folder):
        return {p.relative_to(folder) for p in folder.rglob('*')
                if p.is_file() and p.name not in ('pixel.log', 'source.spec.json')}

    files = products(cli)
    assert files and files == products(studio), files ^ products(studio)
    for path in files:
        assert (cli / path).read_bytes() == (studio / path).read_bytes(), (cli, path)
    print('matched', cli.name, len(files), 'files', flush=True)


def export(panel, game):
    before = set(game.iterdir())
    with patch('tkinter.filedialog.askdirectory', return_value=str(game)):
        run(panel, panel.export_btn)
    folder, = set(game.iterdir()) - before
    assert (folder / panel.item.path.with_suffix('.tscn').name).is_file()
    assert not list(folder.rglob('*.log')) and not list(folder.rglob('*.spec.json'))


def choose_ship(app, work):
    app.set_parent(work / '3D 함선')
    run(app, app.make)
    first = app.last
    assert first.design.seed == 0
    app.pin_btn.invoke()
    run(app, app.steps[1])
    assert app.pinned == first and app.last.design.seed == 1
    assert first.model.read_bytes() != app.last.model.read_bytes()
    run(app, app.angles['top'])
    assert app.view == 'top' and app.photo and app.fixed_photo
    app.swap_btn.invoke()
    assert app.last == first
    settings = work / '선택.shipkit.json'
    with patch('tkinter.filedialog.asksaveasfilename', return_value=str(settings)):
        app.save_btn.invoke()
    return first.design, first.model, settings


def ships(app, work, choice):
    design, model, settings = choice
    app.set_parent(design.parent)
    app.seed_text.set('9')
    with patch('tkinter.filedialog.askopenfilename', return_value=str(settings)):
        app.load_btn.invoke()
    assert app.settings() == design
    run(app, app.make)
    first = app.last
    assert first.model != model and first.model.read_bytes() == model.read_bytes()
    print('seeds 0 and 1, restart and rebuild OK', flush=True)

    panel = app.switch('convert')
    panel.folder = work / '2D 함선'
    assert panel.model == first.model
    run(panel, panel.preview.top_btn)
    run(panel, panel.convert_btn)
    view = panel.preview
    assert view.top and view.sheet.directions == 16 and panel.item.source == first.model
    for index in range(16):
        assert view.index == index
        view.step(1)
    assert view.index == 0
    out = work / 'cli/ships'
    pixel('ships', first.model, '--out', out, '--directions', 16, '--mpp', .3)
    compare(out, panel.result)
    export(panel, work / 'game')
    panel.projection.set(tr('Oblique'))
    panel.change_projection()
    assert panel.directions.get() == '32'
    panel.mpp.set('0.25')
    run(panel, panel.convert_btn)
    view.step(-1)
    assert view.index == 31 and view.sheet.projection == 'oblique'
    assert view.sheet.turned_sockets(-1) == view.sheet.turned_sockets(31)
    out = work / 'cli/oblique'
    pixel('ships', first.model, '--out', out, '--projection', 'oblique', '--mpp', .25)
    compare(out, panel.result)
    export(panel, work / 'game')
    for name in ('isometric', 'dimetric'):
        panel.projection_box.set(PROJECTIONS[name].label)
        panel.change_projection()
        assert panel.directions.get() == '32'
        run(panel, panel.convert_btn)
        assert view.sheet.projection == name and view.index == 31
        check_source(first.model, json.loads(panel.item.path.read_text('utf8')))
        out = work / 'cli' / name
        pixel('ships', first.model, '--out', out, '--projection', name, '--mpp', .25)
        compare(out, panel.result)
        export(panel, work / 'game')
    assert not list((work / 'game').rglob('slices.png'))
    return panel.item


def system(app, work):
    panel = app.switch('system')
    folder = work / '항성계'
    with patch('tkinter.filedialog.askdirectory', return_value=str(folder)):
        run(panel, panel.save_btn)
    assert panel.selected == 'sun'
    examples = PROJECT / 'examples/system'
    out = work / 'cli/system'
    pixel('system', 'new', out, examples / 'sun.json')
    for name, parent, radius, period, phase in [('earth', 'sun', 200, 10, 0), ('moon', 'earth', 45, -2.5, 90)]:
        panel.add_btn.invoke()
        assert panel.around.get() == parent
        panel.period.set(period)
        panel.phase.set(phase)
        run(panel, panel.save_btn)
        assert panel.selected == name
        pixel('system', 'add', out, examples / (name + '.json'), name, '--around', parent,
              '--orbit', radius, '--period', period, '--phase', phase)
    compare(out, folder)
    export(panel, work / 'game')
    return panel.item


def planets(app, work):
    panel = app.switch('planet')
    panel.folder = work / '천체'
    assert len(spec.CATALOG) == 12
    assert panel.settings()['extended_seed'] is True
    for i, kind in enumerate(sorted(spec.CATALOG)):
        data = dict(type=kind, seed=1021, extended_seed=True, pixels=64,
                    export=dict(frames=4, columns=2, margin=0))
        path = work / f'test_{i:02}.spec.json'
        path.write_text(json.dumps(data), 'utf8')
        with patch('tkinter.filedialog.askopenfilename', return_value=str(path)):
            panel.load()
        run(panel, panel.create)
        assert panel.item.name == kind and panel.player.sheet.frames == 4
        out = work / 'cli' / path.name.split('.')[0]
        pixel('bundle', path, out, 'planet')
        compare(out, panel.result)
    sheet = panel.item
    path = work / 'live.spec.json'
    path.write_text(json.dumps(dict(type='Terran Wet', seed=1021, extended_seed=True,
                                    pixels=512, turn_seconds=0)), 'utf8')
    with patch('tkinter.filedialog.askopenfilename', return_value=str(path)):
        panel.load()
    run(panel, panel.create)
    assert panel.item.kind == 'backdrop'
    out = work / 'cli/live'
    pixel('backdrop', path, out, 'planet')
    compare(out, panel.result)
    return sheet, panel.item


def check_terrain(work):
    """Compare the engine's rendered pixels for both saved and new seed modes."""
    def moon(seed, extended):
        src = work / f'moon-{seed}-{extended}.spec.json'
        out = work / f'moon-{seed}-{extended}.png'
        data = dict(type='No atmosphere', seed=seed, pixels=96)
        if extended:
            data['extended_seed'] = True
        src.write_text(json.dumps(data), 'utf8')
        pixel('render', src, out)
        return out.read_bytes()

    original = moon(21, False)
    assert original == moon(1021, False) == moon(21, True)
    changed = moon(1021, True)
    assert changed == moon(1021, True)
    assert len({original, changed, moon(2021, True), moon(0, True), moon(-1021, True)}) == 5
    print('Legacy and extended terrain OK', flush=True)


def check(work):
    (work / 'game').mkdir()
    with session() as app:
        choice = choose_ship(app, work)
    with session() as app:
        ship = ships(app, work, choice)
        sol = system(app, work)
        planet, live = planets(app, work)
    with session() as app, patch('subprocess.Popen') as render:
        for item in (live, planet, ship, sol):
            saved = next(r for r in app.library.entries if r.path == item.path)
            opened = app.restore_result(saved.path, saved)
            assert opened
            assert app.pages[app.task].item == item
        assert app.pages['convert'].model == ship.source
        panel = app.pages['convert']
        assert (panel.projection.get(), panel.directions.get(), panel.mpp.get()) == (PROJECTIONS['dimetric'].label, '32', '0.25')
        assert app.pages['system'].tree.parent('moon') == 'earth'
        render.assert_not_called()
    print('restart and reopen OK', flush=True)
    check_game(work / 'game', systems.load(sol.folder))
    check_preview(work)
    check_terrain(work)


def check_preview(work):
    """Render a quarter turn in either direction and check that zero stays motionless."""
    from studio_game import prepare_game, play
    from studio_publish import install_example, next_example
    script = PROJECT / 'tools/tests/preview_planet_check.gd'
    projects = []
    with session() as app:
        panel = app.switch('planet')
        panel.folder = work / '천체'
        for turn in (120, 0, -120):
            panel.set_spec(dict(type='Terran Wet', seed=1234, extended_seed=True, pixels=256, turn_seconds=turn))
            run(panel, panel.create)
            assert panel.play_btn['state'] == 'normal'
            image = work / f'preview_{turn}.png'
            with tempfile.TemporaryDirectory(dir=work) as tmp:
                game = Path(tmp) / 'preview'
                prepare_game(panel.item.path, game)
                target = next_example(work)
                install_example(game, target)
                projects.append((target, turn, image))
                play(godot(), game, extra=['--position', '-32000,-32000', '--quit-after', '120',
                                           '-s', script, '--', str(turn), image])
                log = (game.parent / 'play.log').read_text('utf8')
                assert 'PREVIEW OK' in log and image.is_file(), log
                print(log.strip().splitlines()[-1], flush=True)
    for project, turn, image in projects:
        # The Studio session and its temporary preview are gone. Move only runtime files.
        moved = work / f'독립 실행 {turn}'
        project.rename(moved)
        for file in moved.rglob('*'):
            if file.is_file():
                assert file.suffix not in ('.json', '.log', '.uid', '.import')
                assert str(work).encode() not in file.read_bytes()
        shot = work / f'example_{turn}.png'
        play(godot(), moved, extra=['--position', '-32000,-32000', '--quit-after', '120',
                                   '-s', script, '--', str(turn), shot])
        assert image.read_bytes() == shot.read_bytes(), turn
        print(f'Standalone {turn}s matches preview', flush=True)


def check_game(game, data):
    """Only exported bundles go into the new project. Pass expected positions from outside."""
    (game / 'project.godot').write_text('config_version=5\n', 'utf8')
    expected = game.parent / 'orbits.json'
    samples = [orbits.positions(data, i / 6) for i in range(61)]
    expected.write_text(json.dumps(samples), 'utf8')
    script = PROJECT / 'tools/tests/studio_check.gd'
    for name, args in [('import', ['--import']), ('game', ['-s', script, '--', expected])]:
        log = game.parent / (name + '.log')
        subprocess.run([godot(), '--headless', '--path', game, '--log-file', log, *args],
                       check=True, timeout=90, stdout=subprocess.DEVNULL,
                       creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        output = log.read_text('utf8')
        assert 'ERROR:' not in output, log
    assert 'STUDIO OK' in output, log
    print(output.strip())


if __name__ == '__main__':
    parent = ROOT / 'out'
    parent.mkdir(exist_ok=True)
    work = Path(tempfile.mkdtemp(dir=parent, prefix='Studio 검증 '))
    print(work, flush=True)
    with chdir(work):
        check(work)
