"""Repeat real Studio conversions and Godot viewer sessions in an isolated workspace."""
import argparse
from contextlib import chdir
import gc
from pathlib import Path
import subprocess
import sys
import tempfile
import tracemalloc
from unittest.mock import patch
import weakref

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'shipkit'))


def viewer_worker():
    """Use the normal CLI and inject only the test driver's keyboard input and close."""
    from commands.cli import main
    call = subprocess.call

    def launch(args, **kwargs):
        pos = args.index('res://tools/ships/stack_view.gd')
        args[pos] = 'res://tools/tests/stack_cycle_check.gd'
        args[1:1] = ['--position', '-32000,-32000', '--disable-vsync']
        return call(args, **kwargs)

    sys.argv.pop(1)
    with patch('subprocess.call', launch):
        return main()


def exercise(model, work, cycles):
    from check_studio_workflow import session, run
    from pixels.jobs import PixelJob
    launch = PixelJob.launch
    workers = []
    logs = []

    def track(job, args, log, phase):
        if job.action == 'stack':
            args[0:1] = [Path(__file__).resolve(), '--viewer-worker']
            args[args.index('--out') + 1] = work / 'cache'
        launch(job, args, log, phase)
        workers.extend((weakref.ref(job), weakref.ref(job.process)))
        if job.action in ('stack', 'stack-pack'):
            logs.append(job.log)

    with chdir(work), session() as app, patch.object(PixelJob, 'launch', track):
        panel = app.switch('convert')
        with patch('tkinter.filedialog.askopenfilename', return_value=str(model)):
            panel.choose_btn.invoke()
        panel.folder = work / 'sheets'
        run(panel, panel.convert_btn)
        panel.projection.set('사선')
        panel.change_projection()
        run(panel, panel.convert_btn)
        original = panel.item
        folders = set(panel.folder.iterdir())
        tracemalloc.start()
        samples = []
        for cycle in range(cycles):
            panel.mpp.set(('0.30', '0.15', '0.45')[cycle % 3])
            panel.preview.play.invoke()
            run(panel, panel.stack_btn)
            assert panel.item is original and panel.preview.timer is None
            assert abs(panel.preview.angle_degrees - (cycle + 1) % 360) < .001
            if cycle % 5 == 0:
                with patch('tkinter.filedialog.askdirectory', return_value=str(work / 'game')):
                    run(panel, panel.pack_btn)
                assert (panel.display_folder / (model.stem + '.tscn')).is_file()
            panel.update()
            gc.collect()
            assert not any(ref() for ref in workers), 'Studio retained a completed worker'
            workers.clear()
            assert logs and not any(log.exists() for log in logs)
            logs.clear()
            assert set(panel.folder.iterdir()) == folders
            images = len(panel.tk.call('image', 'names'))
            timers = len(panel.tk.call('after', 'info'))
            samples.append((images, timers, tracemalloc.get_traced_memory()[0]))
        tracemalloc.stop()
        print('Cycles', cycles, 'Tk images, timers, Python bytes after warmup and at end', samples[2], samples[-1])
        assert max(s[0] for s in samples[2:]) <= samples[2][0] + 1
        assert max(s[1] for s in samples[2:]) <= samples[2][1]
        assert len(list((work / 'cache').glob('*/*/stack.json'))) == 3


if __name__ == '__main__':
    if sys.argv[1:2] == ['--viewer-worker']:
        sys.exit(viewer_worker())
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('model', type=Path)
    parser.add_argument('--cycles', type=int, default=20)
    args = parser.parse_args()
    if args.cycles < 3:
        parser.error('At least three cycles are needed for warmup')
    with tempfile.TemporaryDirectory(prefix='shipkit-stability-') as tmp:
        exercise(args.model.resolve(), Path(tmp), args.cycles)
